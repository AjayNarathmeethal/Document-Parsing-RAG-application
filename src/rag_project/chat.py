import streamlit as st
from qdrant_client import QdrantClient
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough

import getpass
import os
from dotenv import load_dotenv
load_dotenv()

from services import get_rag_components, render_lower_headings

retriever, chat_model = get_rag_components()


# function for RAG retrieval response
def rag_response(user_query: str) -> str:
    prompt = ChatPromptTemplate.from_template("""
    You are a precision answering engine. Answer the user question using the
    provided knowledge base context and the conversation history.

    Use the knowledge base context as the primary source of factual information.
    Use conversation history to understand references and follow-up questions.

    If the answer is not available in the knowledge base context, say that you
    don't have enough information from the knowledge base.

    Conversation History:
    {history}

    Knowledge Base Context:
    {context}

    Current Question:
    {question}

    Answer:
    """)

    def format_docs(docs):
        return "\n\n".join(doc.page_content for doc in docs)

    def format_history(messages):
        return "\n".join(
            f"{message['role'].capitalize()}: {message['content']}"
            for message in messages
        )

    # Get conversation history BEFORE adding the current question
    history = format_history(st.session_state.messages)

    # Retrieve documents first
    retrieved_docs = retriever.invoke(user_query)

    # Format them for the prompt
    context = format_docs(retrieved_docs)

    rag_chain = (
        {
            "context": lambda _:context,
            "question": RunnablePassthrough(),
            "history": lambda _: history
        }
        | prompt
        | chat_model
        | StrOutputParser()
    )

    response = rag_chain.invoke(user_query)

    return response, retrieved_docs


st.title("🤖 Knowledge Base Assistant")
st.write("Ask any questions below. The assistant will retrieve context from the administrator's knowledge base.")

# Render historical messages from session state
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Capture user query input
if user_prompt := st.chat_input("Type your question here..."):

    # 1. Render user message in chat
    with st.chat_message("user"):
        st.markdown(user_prompt)


    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response_content, retrieved_docs = rag_response(user_prompt)

    st.markdown(response_content)
    # Collapsed by default
    with st.expander("🔍 Retrieved Documents", expanded=False):

        if retrieved_docs:
            for i, doc in enumerate(retrieved_docs, 1):

                st.markdown(f"### Document {i}")

                render_lower_headings(doc.page_content,3)

                # Optional: show metadata
                if doc.metadata:
                    st.caption(
                        f"File Name: {doc.metadata['file_name']}  \n"
                        f"Page Start: {doc.metadata['page_start']}  \n"
                        f"Page End: {doc.metadata['page_end']}"
                    )

                if i < len(retrieved_docs):
                    st.divider()

    # Now save both messages
    st.session_state.messages.append({
        "role": "user",
        "content": user_prompt
    })

    st.session_state.messages.append({"role": "assistant", "content": response_content})
