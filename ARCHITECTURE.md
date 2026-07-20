# Architecture Overview

This project implements a simple end-to-end chatbot system with explicit separation between user interaction, model access, ingestion, and storage. The primary goal is to support a Streamlit chat interface backed by an Ollama model by default while capturing inference metrics and persisting both operational and conversational data in PostgreSQL.

The system is composed of four logical layers:

- Streamlit frontend
- SDK
- FastAPI ingestion service
- PostgreSQL database

Each layer has a distinct responsibility:

- The Streamlit frontend manages chat interaction and per-session state.
- The SDK is responsible for model communication and inference metrics generation.
- The FastAPI ingestion service validates and persists logs.
- PostgreSQL stores both inference-level metadata and chat messages for later analysis.

---

# System Architecture

The frontend sends user messages through a thin frontend LLM wrapper into the SDK. The SDK calls the selected LLM provider and, after each inference, posts inference metrics to the ingestion service. The ingestion service then writes the records into PostgreSQL.

```text
User
  |
  v
Streamlit UI
(frontend/app.py)
  |
  v
frontend/llm.py
  |
  v
SDK: LLMClient
  | \
  |  \ POST inference metrics
  |   \
  v    v
Provider FastAPI ingestion
        (POST /logs)
             |
             v
        PostgreSQL
```

---

# Request Lifecycle

For a single user message, the system executes the following flow:

1. The user submits a message in the Streamlit UI.
2. The frontend app appends the message to `st.session_state`, along with a UUID-based `session_id` that is generated once per Streamlit session.
3. The frontend forwards the recent conversation window to `frontend/llm.py`.
4. `frontend/llm.py` prepends the system prompt and delegates the model call to the SDK via `LLMClient`.
5. The SDK calls the selected provider using the prepared message list.
6. The SDK measures inference metrics such as timestamp, latency, token usage when available, and request status.
7. The SDK creates an inference log containing:
   - provider and model
   - `session_id`
   - timestamp and latency
   - token counts when available
   - lightweight `input_preview` and `output_preview`
   - the current user message and assistant response for downstream persistence
8. The SDK sends the log to the FastAPI ingestion endpoint with an HTTP POST request.
9. FastAPI validates the payload using a Pydantic schema.
10. The ingestion service opens a database session and writes:
    - one row to `inference_logs`
    - one `chat_messages` row for the user message
    - one `chat_messages` row for the assistant response
11. These writes occur within a single database transaction.
12. If persistence succeeds, the transaction is committed and the ingestion API returns success.
13. The assistant response is returned to the Streamlit frontend and rendered in the chat UI.

---

# Component Responsibilities

The architecture separates responsibilities so each layer remains focused and easier to change independently.

## Frontend

The frontend is responsible for:

- rendering the Streamlit UI
- maintaining in-memory chat history in `st.session_state`
- generating and reusing a `session_id` for the lifetime of the Streamlit session
- collecting user input and displaying assistant output

It does not directly handle model instrumentation, HTTP ingestion, or database writes.

## SDK

The SDK is responsible for:

- communicating with the selected LLM provider
- measuring inference metrics
- building the inference log payload
- extracting lightweight previews for observability
- posting logs to the ingestion service

Putting instrumentation here ensures that logging remains coupled to actual model execution instead of UI behavior.

## FastAPI

The FastAPI ingestion service is responsible for:

- validating incoming log payloads
- translating validated payloads into ORM objects
- managing database transactions
- committing or rolling back writes as needed

This isolates persistence concerns from both the frontend and SDK.

## Database

The PostgreSQL layer is responsible for:

- long-term storage of inference metadata
- long-term storage of chat content
- preserving the link between the two via `session_id`

The schema separates operational data from conversational data so each can evolve independently.

---

# Database Design

## `inference_logs`

`inference_logs` stores lightweight operational metadata for each model call, including:

- provider
- model
- `session_id`
- timestamp
- latency
- token counts when available
- request status
- lightweight input and output previews
- error details when applicable

This table is intended for observability and operational analysis rather than full transcript storage.

## `chat_messages`

`chat_messages` stores the complete conversational content for each turn. For each successful inference, the system stores:

- one row for the user message
- one row for the assistant response

Each row contains only:

- `session_id`
- `role`
- `message`
- `created_at`

## Why separate tables?

The two tables have different purposes:

- `inference_logs` represents one model invocation and its operational metadata.
- `chat_messages` represents user and assistant messages as conversational records.

Keeping them separate avoids duplicating full chat content inside inference records while still allowing complete chat reconstruction from `chat_messages`. The `session_id` field links related rows across both tables.

---

# Design Decisions

- Separation of concerns between UI, SDK, ingestion, and persistence keeps each layer narrow in scope and easier to reason about.
- The SDK is responsible for instrumentation rather than the frontend because inference metrics should be generated where the actual model call occurs.
- FastAPI owns persistence so database logic remains isolated from both the user interface and model client.
- Provider-specific SDK code is limited to client initialization, API calls, assistant response extraction, and token usage extraction.
- `session_id` is sufficient for the current system because the application supports a single conversation per Streamlit session.
- Lightweight previews are stored in `inference_logs` while the complete conversation is stored in `chat_messages`, reducing redundancy while preserving observability.

---

# Tradeoffs

- The ingestion path is synchronous. This keeps the design simple, but it also means log delivery is handled inline rather than through a queue or worker system.
- SQLAlchemy ORM was chosen instead of raw SQL to improve maintainability and keep persistence code straightforward.
- The system models a single conversation per session. This avoids introducing `conversation_id` and multi-threaded chat state before it is needed.
- Simplicity was prioritized over production-scale infrastructure. The current design is intentionally small and direct for the scope of the assignment.

---

# Future Improvements

- Add `conversation_id` support for multiple chats within a single Streamlit session
- Introduce request IDs and distributed tracing across frontend, SDK, ingestion, and persistence
- Move ingestion to an asynchronous path
- Add a message queue between the SDK and ingestion service
- Add streaming response support and streaming-aware persistence
- Add Docker Compose for reproducible local development
- Introduce Alembic migrations for schema evolution
- Add automated tests for the SDK, ingestion service, and database flows
