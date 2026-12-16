import os
import streamlit as st
from dotenv import load_dotenv
from qdrant_client import QdrantClient, models
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda
import re

load_dotenv()

COLLECTION_NAME = "pdf_markdown_chunks2"
EMBEDDING_DIMENSION = 3072

@st.cache_resource
def get_qdrant_client() -> QdrantClient:
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_api = os.getenv("QDRANT_API")
    if not qdrant_url or not qdrant_api:
        st.error("Missing QDRANT_URL or QDRANT_API in environment variables.")
        st.stop()
    return QdrantClient(url=qdrant_url, api_key=qdrant_api)

@st.cache_resource
def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    if not os.getenv("GOOGLE_API_KEY"):
        st.error("Missing GOOGLE_API_KEY in environment variables.")
        st.stop()
    return GoogleGenerativeAIEmbeddings(model="gemini-embedding-2")

@st.cache_resource
def get_rag_components():
    qdrant_client = get_qdrant_client()
    embeddings = get_embeddings()

    def hybrid_retriever(query: str):

        # 1. Generate dense embedding using Gemini
        dense_query = embeddings.embed_query(query)

        # 2. Execute hybrid search in Qdrant
        results = qdrant_client.query_points(
            collection_name=COLLECTION_NAME,

            prefetch=[
                # Dense vector search
                models.Prefetch(
                    query=dense_query,
                    using="dense",
                    limit=20
                ),

                # Full-text BM25 search
                models.Prefetch(
                    query=models.TextQuery(text=query),
                    using="text",
                    limit=20
                )
            ],

            # Combine results using RRF
            query=models.FusionQuery(
                fusion=models.Fusion.RRF
            ),

            limit=5,
            with_payload=True
        )

        # 3. Convert Qdrant results into LangChain Documents
        documents = []

        for point in results.points:
            payload = point.payload or {}

            documents.append(
                Document(
                    page_content=payload.get("text", ""),
                    metadata={
                        key: value
                        for key, value in payload.items()
                        if key != "text"
                    }
                )
            )

        return documents
    
    # Wrap the function as an LCEL-compatible retriever
    retriever = RunnableLambda(hybrid_retriever)

    chat_model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        max_retries=2
    )

    return retriever, chat_model


@st.cache_resource
def render_lower_headings(md_text: str, shift: int = 2):
    adjusted = re.sub(
        r"^(#{1,6})\s",
        lambda m: "#" * min(6, len(m.group(1)) + shift) + " ",
        md_text,
        flags=re.MULTILINE,
    )
    st.markdown(adjusted)