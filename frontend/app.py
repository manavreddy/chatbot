import streamlit as st
from uuid import uuid4

from llm import get_llm_response


MAX_CONTEXT_MESSAGES = 10


st.set_page_config(page_title="Ollama Chatbot")
st.title("Ollama Chatbot")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid4())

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
            assistant_text = get_llm_response(context_messages)
        st.markdown(assistant_text)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": assistant_text,
            "session_id": st.session_state.session_id,
        }
    )
