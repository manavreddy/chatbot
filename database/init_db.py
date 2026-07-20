from sqlalchemy import inspect, text

from database.connection import Base, engine
from database.models import ChatMessage, InferenceLog


def _ensure_inference_log_columns() -> None:
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("inference_logs")}

    if "session_id" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE inference_logs ADD COLUMN session_id VARCHAR")
            )


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_inference_log_columns()
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_db()
