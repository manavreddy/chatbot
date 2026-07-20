from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from database.connection import Base


class InferenceLog(Base):
    __tablename__ = "inference_logs"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String, nullable=False)
    model = Column(String, nullable=False)
    session_id = Column(String, nullable=True)
    timestamp = Column(DateTime, nullable=False)
    latency_ms = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    input_preview = Column(Text, nullable=False)
    output_preview = Column(Text, nullable=True)
    error = Column(Text, nullable=True)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String, nullable=False)
    model = Column(String, nullable=False)
    session_id = Column(String, nullable=False, index=True)
    role = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False)
