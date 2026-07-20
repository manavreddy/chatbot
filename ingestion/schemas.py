from datetime import datetime

from pydantic import BaseModel, Field


class InferenceLog(BaseModel):
    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    session_id: str
    timestamp: datetime
    latency_ms: float
    status: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    input_preview: str = Field(default="")
    output_preview: str | None = None
    user_message: str | None = None
    assistant_message: str | None = None
    error: str | None = None
