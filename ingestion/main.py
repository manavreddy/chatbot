from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi import HTTPException

from database import SessionLocal
from database.models import ChatMessage, InferenceLog as InferenceLogModel
from ingestion.schemas import InferenceLog


app = FastAPI()


@app.post("/logs")
def receive_log(log: InferenceLog) -> dict[str, str]:
    db = SessionLocal()

    try:
        db_log = InferenceLogModel(
            **log.model_dump(exclude={"user_message", "assistant_message"})
        )
        db.add(db_log)

        created_at = datetime.now(timezone.utc)

        if log.user_message is not None:
            db.add(
                ChatMessage(
                    provider=log.provider,
                    model=log.model,
                    session_id=log.session_id,
                    role="user",
                    message=log.user_message,
                    created_at=created_at,
                )
            )

        if log.assistant_message is not None:
            db.add(
                ChatMessage(
                    provider=log.provider,
                    model=log.model,
                    session_id=log.session_id,
                    role="assistant",
                    message=log.assistant_message,
                    created_at=created_at,
                )
            )

        db.commit()
        return {"status": "received"}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to store log.") from exc
    finally:
        db.close()
