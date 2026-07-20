from abc import ABC, abstractmethod


class BaseProvider(ABC):
    @abstractmethod
    def chat(self, messages: list[dict], model: str) -> object:
        raise NotImplementedError
