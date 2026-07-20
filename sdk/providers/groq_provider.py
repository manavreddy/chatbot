import os
from typing import cast

from dotenv import load_dotenv
from groq import Groq
from groq.types.chat import ChatCompletionMessageParam

from .base import BaseProvider

load_dotenv()


class GroqProvider(BaseProvider):
    def __init__(self) -> None:
        self.client = Groq(api_key=self._get_api_key())

    def _get_api_key(self) -> str:
        api_key = os.getenv("GROQ_API_KEY")
        if api_key:
            return api_key

        raise RuntimeError("Missing GROQ_API_KEY in the environment.")

    def chat(self, messages: list[dict], model: str) -> object:
        response = self.client.chat.completions.create(
            model=model,
            messages=cast(list[ChatCompletionMessageParam], messages),
        )

        choices = getattr(response, "choices", None) or []
        message = choices[0].message if choices else None
        content = getattr(message, "content", "") if message is not None else ""
        usage = getattr(response, "usage", None)

        return {
            "message": {
                "role": "assistant",
                "content": content or "",
            },
            "prompt_tokens": self._get_usage_value(usage, "prompt_tokens"),
            "completion_tokens": self._get_usage_value(usage, "completion_tokens"),
            "total_tokens": self._get_usage_value(usage, "total_tokens"),
        }

    def _get_usage_value(self, usage: object | None, key: str) -> int | None:
        if usage is None:
            return None

        value = getattr(usage, key, None)
        return value if isinstance(value, int) else None
