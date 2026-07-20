# OChatBot

OChatBot is a small end-to-end chatbot system built for a take-home assignment. It provides a Streamlit chat interface, runtime LLM provider/model selection, SDK-level inference logging, FastAPI log ingestion, and PostgreSQL persistence for both inference metadata and conversation history.

Ollama is the default provider, so the app continues to work with the original local setup while also supporting Groq through the same SDK abstraction.

## Key Features

- Multi-provider support for Ollama and Groq
- Runtime provider selection from the Streamlit sidebar
- Runtime model selection based on the selected provider
- Streamlit chat interface with multi-turn history
- FastAPI ingestion service for validated inference logs
- PostgreSQL persistence for inference logs and chat messages
- Inference metrics logging, including latency, status, token counts when available, provider, and model
- Conversation history persistence with provider/model metadata for each stored message

## Tech Stack

- Python
- Streamlit
- FastAPI
- Pydantic
- SQLAlchemy
- PostgreSQL
- Ollama Python client
- Groq Python SDK

## Supported Providers

| Provider | Models |
| --- | --- |
| Ollama | `gpt-oss:120b`, `gemma 4` |
| Groq | `llama-3.3-70b-versatile`, `openai/gpt-oss-20b` |

## Project Structure

```text
OChatBot/
|-- frontend/
|   |-- app.py
|   `-- llm.py
|-- sdk/
|   |-- client.py
|   `-- providers/
|       |-- base.py
|       |-- ollama_provider.py
|       `-- groq_provider.py
|-- ingestion/
|   |-- main.py
|   `-- schemas.py
|-- database/
|   |-- connection.py
|   |-- init_db.py
|   `-- models.py
|-- ARCHITECTURE.md
|-- requirements.txt
`-- README.md
```

## Architecture

At a high level, the Streamlit frontend collects chat input and selected LLM settings, the SDK calls the selected provider and builds inference metadata, the FastAPI ingestion service validates the log payload, and PostgreSQL stores inference records plus user/assistant chat messages in a single transaction.

```text
Streamlit UI -> SDK LLMClient -> Ollama/Groq
                    |
                    v
              FastAPI ingestion -> PostgreSQL
```

For a detailed walkthrough of the architecture, request lifecycle, design decisions, and tradeoffs, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Setup

### 1. Clone Repository

```bash
git clone <repo-url>
cd OChatBot
```

### 2. Install Dependencies

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment

Create a `.env` file in the project root:

```env
DATABASE_URL="postgresql://postgres:password@localhost:5432/ollive"
OLLAMA_API_KEY="your_ollama_api_key"
GROQ_API_KEY="your_groq_api_key"
```

`OLLAMA_API_KEY` is required for Ollama requests. `GROQ_API_KEY` is required only when using Groq.

### 4. Start PostgreSQL

Create the application database:

```sql
CREATE DATABASE ollive;
```

### 5. Initialize Database

```bash
python -m database.init_db
```

The project uses SQLAlchemy `create_all()`. Existing tables may need manual migration or recreation when columns change, because `create_all()` does not alter existing schemas beyond the small compatibility checks in `database/init_db.py`.

### 6. Run FastAPI

```bash
uvicorn ingestion.main:app --reload
```

By default, the SDK posts logs to `http://127.0.0.1:8000/logs`. Override this with `INGESTION_URL` if needed.

### 7. Run Streamlit

```bash
streamlit run frontend/app.py
```

## Usage

1. Open the Streamlit app.
2. In the sidebar under **LLM Settings**, choose a provider.
3. Choose a model from the provider-specific model list.
4. Send messages in the chat input.

The selected provider and model persist across Streamlit reruns. Each inference log and stored chat message records the provider and model used for that interaction.

## SDK Usage

The frontend uses the SDK internally, but it can also be used directly:

```python
from sdk import LLMClient

client = LLMClient(provider="groq", model="llama-3.3-70b-versatile")
response = client.chat([
    {"role": "user", "content": "Hello!"}
])
```

Ollama remains the default:

```python
client = LLMClient()
```

## Design Decisions

- The SDK owns provider calls and inference instrumentation so logs are tied to actual model execution.
- Provider implementations stay small and only handle client initialization, API calls, response extraction, and token usage extraction.
- FastAPI owns persistence so database writes stay separate from UI and model code.
- `inference_logs` stores operational metadata, while `chat_messages` stores the conversation transcript.
- A Streamlit `session_id` groups messages for the current single-chat session.

## Tradeoffs

- Inference logging is synchronous, prioritizing implementation simplicity over maximum throughput.
- SQLAlchemy `create_all()` is used instead of a migration framework such as Alembic to keep local setup lightweight.
- Inference logging is best-effort; failures to persist logs do not interrupt successful model responses.

## Future Improvements
- Add streaming responses and streaming-aware metrics
- Add search and filtering over stored logs/messages
- Add Docker Compose for local development
- Add conversation IDs for multiple chat threads per session
