import streamlit as st
from uuid import uuid4

from llm import get_llm_response


MAX_CONTEXT_MESSAGES = 10
PROVIDER_MODELS = {
    "ollama": ["gpt-oss:120b", "gemma 4"],
    "groq": ["llama-3.3-70b-versatile", "openai/gpt-oss-20b"],
}
PROVIDER_LABELS = {
    "ollama": "Ollama",
    "groq": "Groq",
}
DEFAULT_PROVIDER = "ollama"
DEFAULT_MODEL = PROVIDER_MODELS[DEFAULT_PROVIDER][0]


st.set_page_config(page_title="OChatbot")
st.title("OChatbot")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid4())
if "provider" not in st.session_state:
    st.session_state.provider = DEFAULT_PROVIDER
if "model" not in st.session_state:
    st.session_state.model = DEFAULT_MODEL
if st.session_state.provider not in PROVIDER_MODELS:
    st.session_state.provider = DEFAULT_PROVIDER
if st.session_state.model not in PROVIDER_MODELS[st.session_state.provider]:
    st.session_state.model = PROVIDER_MODELS[st.session_state.provider][0]

with st.sidebar:
    st.header("LLM Settings")
    selected_provider = st.selectbox(
        "Provider",
        options=list(PROVIDER_MODELS.keys()),
        format_func=lambda provider: PROVIDER_LABELS[provider],
        key="provider",
    )
    if st.session_state.model not in PROVIDER_MODELS[selected_provider]:
        st.session_state.model = PROVIDER_MODELS[selected_provider][0]

    selected_model = st.selectbox(
        "Model",
        options=PROVIDER_MODELS[selected_provider],
        key="model",
    )

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_input = st.chat_input("Ask something...")

if user_input:
    user_message = {
        "role": "user",
        "content": user_input,
        "session_id": st.session_state.session_id,
    }
    st.session_state.messages.append(user_message)

    with st.chat_message("user"):
        st.markdown(user_input)

    context_messages = st.session_state.messages[-MAX_CONTEXT_MESSAGES:]

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            assistant_text = get_llm_response(
                context_messages,
                provider=selected_provider,
                model=selected_model,
            )
        st.markdown(assistant_text)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": assistant_text,
            "session_id": st.session_state.session_id,
        }
    )
