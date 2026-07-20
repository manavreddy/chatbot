import os
from datetime import datetime, timezone
from time import perf_counter

import requests
from dotenv import load_dotenv

from sdk.providers import BaseProvider, GroqProvider, OllamaProvider

load_dotenv()


DEFAULT_MODEL = "gpt-oss:120b"
DEFAULT_PROVIDER = "ollama"
DEFAULT_INGESTION_URL = "http://127.0.0.1:8000/logs"


class LLMClient:
    def __init__(
        self, model: str = DEFAULT_MODEL, provider: str = DEFAULT_PROVIDER
    ) -> None:
        self.provider_name = provider.lower()
        self.model = model
        self.provider = self._create_provider(self.provider_name)

    def _create_provider(self, provider: str) -> BaseProvider:
        if provider == "ollama":
            return OllamaProvider()
        if provider == "groq":
            return GroqProvider()

        raise ValueError(
            f"Unsupported LLM provider '{provider}'. Supported providers: ollama, groq."
        )

    def _get_ingestion_url(self) -> str:
        return os.getenv("INGESTION_URL", DEFAULT_INGESTION_URL)

    def _build_preview(self, value: str | None, limit: int = 100) -> str:
        if not value:
            return ""
        return value[:limit]

    def _get_session_id(self, messages: list[dict]) -> str | None:
        for message in messages:
            session_id = message.get("session_id")
            if isinstance(session_id, str) and session_id:
                return session_id
        return None

    def _prepare_model_messages(self, messages: list[dict]) -> list[dict]:
        model_messages = []
        for message in messages:
            role = message.get("role")
            content = message.get("content")
            if role is None or content is None:
                continue
            model_messages.append({"role": role, "content": content})
        return model_messages

    def _extract_input_preview(self, messages: list[dict]) -> str:
        latest_user_message = self._get_latest_message_by_role(messages, "user")
        return self._build_preview(latest_user_message)

    def _get_latest_message_by_role(
        self, messages: list[dict], target_role: str
    ) -> str | None:
        for message in reversed(messages):
            role = str(message.get("role", "")).lower()
            content = message.get("content")
            if role == target_role and isinstance(content, str):
                return content
        return None

    def _get_response_value(self, response: object, key: str) -> object | None:
        if response is None:
            return None
        if isinstance(response, dict):
            return response.get(key)
        return getattr(response, key, None)

    def _as_int(self, value: object | None) -> int | None:
        if isinstance(value, int):
            return value
        return None

    def _get_message_content(self, response: object | None) -> str:
        message = self._get_response_value(response, "message")
        if message is None:
            return ""
        if isinstance(message, dict):
            return str(message.get("content", ""))
        return str(getattr(message, "content", ""))

    def _extract_token_counts(
        self, response: object | None
    ) -> tuple[int | None, int | None, int | None]:
        if not response:
            return None, None, None

        prompt_tokens = self._as_int(
            self._get_response_value(response, "prompt_eval_count")
        )
        completion_tokens = self._as_int(
            self._get_response_value(response, "eval_count")
        )

        if prompt_tokens is None:
            prompt_tokens = self._as_int(
                self._get_response_value(response, "prompt_tokens")
            )
        if completion_tokens is None:
            completion_tokens = self._as_int(
                self._get_response_value(response, "completion_tokens")
            )

        total_tokens = self._as_int(self._get_response_value(response, "total_tokens"))
        if total_tokens is None and (
            prompt_tokens is not None or completion_tokens is not None
        ):
            total_tokens = (prompt_tokens or 0) + (completion_tokens or 0)

        return prompt_tokens, completion_tokens, total_tokens

    def _create_log(
        self,
        messages: list[dict],
        latency_ms: float,
        status: str,
        response: object | None = None,
        error: Exception | None = None,
    ) -> dict:
        output_text = self._get_message_content(response) if response else None
        prompt_tokens, completion_tokens, total_tokens = (
            self._extract_token_counts(response)
            if response
            else (None, None, None)
        )

        return {
            "provider": self.provider_name,
            "model": self.model,
            "session_id": self._get_session_id(messages),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "latency_ms": round(latency_ms, 2),
            "status": status,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "input_preview": self._extract_input_preview(messages),
            "output_preview": self._build_preview(output_text) if output_text else None,
            "user_message": self._get_latest_message_by_role(messages, "user"),
            "assistant_message": output_text,
            "error": str(error) if error is not None else None,
        }

    def _send_log(self, log_data: dict) -> None:
        try:
            response = requests.post(
                self._get_ingestion_url(),
                json=log_data,
                timeout=5,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            print(f"Warning: failed to send inference log: {exc}")

    def chat(self, messages: list[dict]) -> str:
        start_time = perf_counter()

        try:
            response = self.provider.chat(
                messages=self._prepare_model_messages(messages),
                model=self.model,
            )
        except Exception as exc:
            latency_ms = (perf_counter() - start_time) * 1000
            self._send_log(
                self._create_log(
                    messages=messages,
                    latency_ms=latency_ms,
                    status="error",
                    error=exc,
                )
            )
            raise RuntimeError(
                f"{self.provider_name} API request failed: {exc}"
            ) from exc

        latency_ms = (perf_counter() - start_time) * 1000
        self._send_log(
            self._create_log(
                messages=messages,
                latency_ms=latency_ms,
                status="success",
                response=response,
            )
        )

        return self._get_message_content(response)
