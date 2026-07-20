# OChatBot

OChatBot is a small end-to-end chatbot system built for a take-home assignment. It provides a Streamlit chat UI backed by an Ollama-hosted model by default, captures inference metrics in an SDK layer, and persists both operational logs and chat messages in PostgreSQL through a FastAPI ingestion service.

The project is intentionally split into clear layers so that model interaction, inference metadata ingestion, and persistence remain separate concerns. The current implementation focuses on a single-session chat flow with inference logging and structured storage.

## Features

- Streamlit chatbot UI with multi-turn chat history
- UUID-based `session_id` generated once per Streamlit session
- Ollama and Groq model integration through an SDK abstraction
- Automatic inference metrics collection in the SDK
- FastAPI ingestion endpoint for validated log intake
- PostgreSQL persistence for inference logs and chat messages
- Transactional write path for inference logs plus user/assistant messages

## Tech Stack

- Python
- Streamlit
- FastAPI
- Pydantic
- SQLAlchemy
- PostgreSQL
- Ollama Python client
- Groq Python SDK

## Project Structure

- `frontend/`: Streamlit UI and frontend-facing LLM wrapper
- `sdk/`: LLM provider abstraction and inference instrumentation
- `ingestion/`: FastAPI service for receiving validated inference logs
- `database/`: SQLAlchemy connection layer, ORM models, and database initialization

## Architecture Overview

The Streamlit frontend maintains the in-memory chat state and a per-session UUID. On each user message, the frontend sends the recent conversation window to the SDK, which calls the selected LLM provider and constructs an inference log containing inference metadata and lightweight request/response previews.

That log is posted to the FastAPI ingestion service. The ingestion layer validates the payload with Pydantic, then persists one row in `inference_logs` and two rows in `chat_messages` within the same database transaction.

```text
+------------------+
| Streamlit UI     |
| frontend/app.py  |
+---------+--------+
          |
          v
+------------------+
| frontend/llm.py  |
| system prompt    |
+---------+--------+
          |
          v
+------------------+
| sdk/LLMClient    |
| provider call    |
| inference metrics|

+----+--------+----+
     |        |
     |        v
     |   POST /logs
     |        |
     v        v
+---------+  +------------------+
| Ollama  |  | FastAPI ingestion |
| Cloud   |  | ingestion/main.py |
+---------+  +---------+--------+
                       |
                       v
              +------------------+
              | PostgreSQL       |
              | inference_logs   |
              | chat_messages    |
              +------------------+
```

## Database Schema

### `inference_logs`

Stores operational metadata about each model call, including provider, model, latency, token counts when available, status, `session_id`, and lightweight `input_preview` / `output_preview` fields.

### `chat_messages`

Stores the complete conversational content for each turn:

- one row for the user message
- one row for the assistant response

Each row is linked by `session_id` and includes only `session_id`, `role`, `message`, and `created_at`.

### Why separate tables?

The tables serve different purposes:

- `inference_logs` is optimized for observability and operational analysis.
- `chat_messages` is optimized for conversational history.

Keeping them separate avoids duplicating full chat content inside inference metadata records while still allowing complete chat reconstruction from the message table.

## Setup Instructions

1. Clone the repository

```bash
git clone <repo-url>
cd OChatBot
```

2. Install dependencies

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

3. Configure `.env`

Create a `.env` file in the project root:

```env
DATABASE_URL="postgresql://postgres:password@localhost:5432/ollive"
OLLAMA_API_KEY="your_ollama_api_key"
GROQ_API_KEY="your_groq_api_key"
```

Ollama remains the default provider. Groq can be selected programmatically with:

```python
from sdk import LLMClient

client = LLMClient(provider="groq", model="llama-3.3-70b-versatile")
```

4. Create the PostgreSQL database

```sql
CREATE DATABASE ollive;
```

5. Initialize the database

```bash
python -m database.init_db
```

6. Start the FastAPI ingestion service

```bash
uvicorn ingestion.main:app --reload
```

7. Start the Streamlit frontend

```bash
streamlit run frontend/app.py
```

## Schema Design Decisions

- Separate operational inference metadata from conversational data. Inference timing, token counts, and status have a different lifecycle and query pattern than chat content.
- Store complete conversation history in `chat_messages`. This keeps the canonical user/assistant transcript in a purpose-built table.
- Store lightweight request/response previews in `inference_logs`. This provides observability without duplicating full conversations in every inference record.
- Use a UUID-based `session_id` to group interactions from a single Streamlit session. This is sufficient for the current single-conversation-per-session model.
- Keep the SDK responsible for instrumentation and the ingestion service responsible for persistence. This preserves a clean boundary between model execution and storage concerns.

## Tradeoffs Made

- Chose `session_id` instead of introducing both `session_id` and `conversation_id` because the current application supports only a single conversation per Streamlit session.
- Used SQLAlchemy ORM instead of raw SQL to keep the data layer maintainable and easier to evolve.
- Used synchronous ingestion for simplicity. A queue or asynchronous pipeline would add operational complexity that is unnecessary for the current scope.

## Error Handling

- SDK logging failures do not interrupt chat responses. If posting to the ingestion service fails, the warning is emitted and the chatbot response still returns.
- Database transactions roll back on failure in the ingestion service.
- SQLAlchemy sessions are always closed in a `finally` block.
- FastAPI request bodies are validated with Pydantic before persistence logic runs.

## Future Improvements

- Conversation IDs and support for multiple concurrent chats per session
- Streaming response support and streaming-aware inference metrics
- Database migrations with Alembic
- Search and filtering over stored messages and logs
- Docker / Docker Compose for local setup
- Automated tests for SDK, ingestion, and persistence paths

## Notes

- The current application assumes a single chat thread per Streamlit session.
- The SDK posts inference logs to the ingestion API synchronously after each inference.
- The README documents `OLLAMA_HOST` and `OLLAMA_MODEL` for completeness, but the current SDK implementation still uses the model host/default configured in code rather than consuming both variables directly.
