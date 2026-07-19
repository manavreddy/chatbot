import os
from ollama import Client


DEFAULT_MODEL = "gpt-oss:120b"


class LLMClient:
    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.model = model
        self.client = Client(
            host="https://ollama.com",
            headers={"Authorization": f"Bearer {self._get_api_key()}"},
        )

    def _get_api_key(self) -> str:
        api_key = os.getenv("OLLAMA_API_KEY")
        if api_key:
            return api_key

        raise RuntimeError("Missing OLLAMA_API_KEY in the environment.")

    def chat(self, messages: list[dict]) -> str:
        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
            )
        except Exception as exc:
            raise RuntimeError(f"Ollama API request failed: {exc}") from exc

        return response["message"]["content"]
