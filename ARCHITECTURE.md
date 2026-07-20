# Architecture Overview

OChatBot is an end-to-end chatbot system that separates chat interaction, model communication, log ingestion, and persistence into independent layers. The Streamlit frontend manages the user interface and session state, the SDK handles provider communication and inference instrumentation, the FastAPI ingestion service validates and persists logs, and PostgreSQL provides durable storage. This separation keeps each component focused on a single responsibility while making the system easier to maintain and extend.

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
Provider Abstraction
  |-- OllamaProvider
  `-- GroqProvider
  |
  v
FastAPI Ingestion Service
(POST /logs)
  |
  v
PostgreSQL
```

The frontend allows users to select a provider and model at runtime before delegating requests to the SDK. The SDK routes requests through the appropriate provider implementation, captures inference metrics, and forwards them to the FastAPI ingestion service for persistence.

---

# Ingestion Flow

For each user prompt:

1. The Streamlit frontend sends the conversation context, selected provider, and selected model to the SDK.
2. The SDK routes the request through the selected provider and performs model inference.
3. After receiving the response, the SDK captures inference metrics and constructs an inference log.
4. The SDK sends the inference log to the FastAPI ingestion service using a `POST /logs` request.
5. FastAPI validates the payload using Pydantic and persists one inference log together with the corresponding user and assistant messages in PostgreSQL within a single database transaction.

---

# Logging Strategy

Inference logging is performed inside the SDK because it has direct visibility into model execution. Each inference records operational metadata, including:

- Provider and model
- Timestamp
- Latency
- Request status
- Token usage (when available)
- input and output previews

Operational metadata is stored in the `inference_logs` table, while complete conversation history is stored separately in `chat_messages`. This separation supports operational analysis without duplicating full chat transcripts.

---

# Scaling Considerations

The current implementation uses synchronous ingestion, which keeps the architecture simple and appropriate for the scope of the assignment.

The provider abstraction allows additional LLM providers to be integrated without modifying the frontend or ingestion service. Similarly, separating the frontend, SDK, ingestion service, and database enables each layer to evolve independently. If higher throughput is required, the ingestion service could be extended with asynchronous processing or queue-based log persistence while preserving the existing architecture.

---

# Failure Handling Assumptions

The system treats inference logging as a best-effort operation. Failures while sending logs to the ingestion service do not interrupt successful chatbot responses.

Incoming payloads are validated using Pydantic before persistence. Database writes for an inference log and its associated chat messages occur within a single transaction, ensuring partial writes are avoided. On failure, the transaction is rolled back and the database session is closed cleanly.