import os
from ollama import Client
from .base import BaseProvider
from dotenv import load_dotenv
load_dotenv()

class OllamaProvider(BaseProvider):
    def __init__(self) -> None:
        self.client = Client(
            host="https://ollama.com",
            headers={"Authorization": f"Bearer {self._get_api_key()}"},
        )

    def _get_api_key(self) -> str:
        api_key = os.getenv("OLLAMA_API_KEY")
        if api_key:
            return api_key

        raise RuntimeError("Missing OLLAMA_API_KEY in the environment.")

    def chat(self, messages: list[dict], model: str) -> object:
        return self.client.chat(
            model=model,
            messages=messages,
        )
