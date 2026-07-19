import sys
from pathlib import Path

# Ensure the project root is on the Python path so top-level packages
# such as `sdk` can be imported when Streamlit runs frontend/app.py.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sdk import LLMClient


SYSTEM_PROMPT = (
    "You are a helpful AI assistant. Give accurate, concise, and helpful responses."
)
client = LLMClient()

def get_llm_response(messages: list[dict], model: str | None = None) -> str:
    final_messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *messages,
    ]

    if model is not None and model != client.model:
        return LLMClient(model=model).chat(final_messages)

    return client.chat(final_messages)
