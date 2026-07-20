from sqlalchemy import inspect, text

from database.connection import Base, engine
from database.models import ChatMessage, InferenceLog


def _ensure_inference_log_columns() -> None:
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("inference_logs")}

    with engine.begin() as connection:
        if "provider" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE inference_logs "
                    "ADD COLUMN provider VARCHAR NOT NULL DEFAULT 'ollama'"
                )
            )
        if "model" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE inference_logs "
                    "ADD COLUMN model VARCHAR NOT NULL DEFAULT 'gpt-oss:120b'"
                )
            )
        if "session_id" not in columns:
            connection.execute(
                text("ALTER TABLE inference_logs ADD COLUMN session_id VARCHAR")
            )


def _ensure_chat_message_columns() -> None:
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("chat_messages")}

    with engine.begin() as connection:
        if "provider" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE chat_messages "
                    "ADD COLUMN provider VARCHAR NOT NULL DEFAULT 'ollama'"
                )
            )
        if "model" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE chat_messages "
                    "ADD COLUMN model VARCHAR NOT NULL DEFAULT 'gpt-oss:120b'"
                )
            )


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_inference_log_columns()
    _ensure_chat_message_columns()
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_db()
