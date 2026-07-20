# Architecture Overview

OChatBot is an end-to-end chatbot system that separates chat interaction, model access, log ingestion, and persistence into clear layers. The Streamlit Frontend owns the user experience and session state, the SDK owns provider communication and inference instrumentation, the FastAPI Ingestion Service owns validation and persistence coordination, and PostgreSQL stores durable records. This separation keeps provider logic, UI behavior, and storage concerns independently understandable and easier to evolve.

---

# System Architecture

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
SDK (LLMClient)
  |
  v
Provider abstraction
  |-- OllamaProvider
  `-- GroqProvider
  |
  v
FastAPI Ingestion Service
(ingestion/main.py)
  |
  v
PostgreSQL
```

The frontend selects the provider and model at runtime, then delegates model execution to the SDK. The SDK routes the request through the provider abstraction and sends inference metadata to the ingestion service. FastAPI validates the payload and persists inference logs plus chat messages in PostgreSQL.

---

# Request Flow

1. The user submits a prompt in the Streamlit UI.
2. The frontend forwards the recent conversation context, selected provider, and selected model to `frontend/llm.py`.
3. `frontend/llm.py` delegates to `LLMClient`, which routes the request to the selected provider through the provider abstraction.
4. The SDK captures inference metrics, including provider, model, latency, status, token counts when available, and message previews.
5. The SDK sends the inference log to the FastAPI ingestion service.
6. FastAPI validates the payload, persists the inference log and related chat messages in PostgreSQL, and the assistant response is returned to the frontend.

---

# Component Responsibilities

## Frontend

- Render the Streamlit chat interface.
- Persist chat history, selected provider, selected model, and `session_id` in Streamlit session state.
- Provide runtime provider and model selectors.
- Forward chat context and selected LLM settings to the SDK wrapper.

## SDK

- Instantiate the selected LLM provider.
- Route chat requests through the provider abstraction.
- Measure latency and extract token counts when available.
- Build and send inference logs to the ingestion service.
- Keep instrumentation provider-independent.

## FastAPI Ingestion Service

- Accept inference log payloads from the SDK.
- Validate request data with Pydantic schemas.
- Persist inference metadata and chat messages using SQLAlchemy.
- Keep all writes for one inference inside the existing database transaction.

## PostgreSQL

- Store operational inference metadata in `inference_logs`.
- Store user and assistant conversation records in `chat_messages`.
- Preserve provider, model, and `session_id` for analytics and filtering.
- Provide durable storage independent of the Streamlit session lifecycle.

---

# Key Design Decisions

- The SDK owns provider communication and inference instrumentation so metrics are captured around the actual model call.
- Provider implementations stay behind a small abstraction, allowing Ollama and Groq to share the same client-facing interface.
- FastAPI isolates validation and persistence from both the frontend and SDK.
- Operational metadata and conversation history are stored separately to support different query patterns.
- A UUID-based `session_id` groups interactions for a single Streamlit chat session.
