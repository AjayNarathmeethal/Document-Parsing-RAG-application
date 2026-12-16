import numpy as np
import pymupdf4llm
import pymupdf 
import streamlit as st
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.models import (Distance, VectorParams, PointStruct, TextIndexParams,
                                  TextIndexType, Filter, FieldCondition, MatchValue)
import uuid
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import os
import time
from docx import Document
from io import BytesIO

from dotenv import load_dotenv
load_dotenv()

from services import get_qdrant_client, get_embeddings, COLLECTION_NAME, EMBEDDING_DIMENSION

# Fetch cached instances
qdrant_client = get_qdrant_client()
embeddings = get_embeddings()


def pagewise_markdown_header_chunker(uploaded_file):

    file_bytes = uploaded_file.getvalue()
    file_extension = uploaded_file.name.split(".")[-1].lower()
    file_name = uploaded_file.name.split(".")[0]



    if file_extension == "pdf":
        pdf = pymupdf.open(stream=file_bytes, filetype="pdf" )
        try:
            
            chunks = pdf.to_chunks(
                max_tokens=2200,
                min_tokens=400,
                merge_small_chunks=True,
                respect_section_starts=True,
                table_mode="preserve",
                header_footer_mode="exclude"
            )

            for chunk in chunks:
                md = chunk.metadata
                yield{
                        "text":chunk.text.replace("<br>", " "),
                        "metadata": {
                            "file_name": file_name,
                            "page_start": md.page_start,
                            "page_end": md.page_end,
                            "section_id": md.section_id,
                            "section_path": " > ".join(md.section_path),
                            "token_count": md.token_count,
                            "chunk_type":md.types
                        }
                }
 
        finally:
            pdf.close()
    
    
    elif file_extension == "txt":
        # code for handling txt
        True
    
    
    elif file_extension == "docx":
        # code for handling docx
        True
                


def creating_qdrant_store(name:str ='pdf_markdown_chunks'):
     
    if not qdrant_client.collection_exists(collection_name=name):
        # This block ONLY runs if the collection is missing
        qdrant_client.create_collection(
            collection_name=name,
            vectors_config={
                                "dense": VectorParams(
                                            size=EMBEDDING_DIMENSION,
                                            distance=Distance.COSINE
                                        )
                            }
        )
        qdrant_client.create_payload_index(
                        collection_name=name,
                        field_name="text",
                        field_schema=TextIndexParams(
                            type=TextIndexType.TEXT,
                            scoring=True,
                        ),
                    )
        
        print(f"Collection '{name}' created successfully with full text BM25 index.")
    else:
        # If it already exists, do nothing and proceed
        print(f"Collection '{name}' already exists. Skipping creation.")

    


# ═════════════════ Adding data to Qdrant ════════════════════


def upload_files_to_qdrant(uploaded_files, collection_name: str = COLLECTION_NAME, batch_size: int = 15, delay_seconds: float = 15.0) -> bool:
    creating_qdrant_store(collection_name)
    
    chunk_batch = []

    def process_and_upsert(batch):
        texts = [item["text"] for item in batch]
        
        # 1. Embed the entire batch in ONE API call instead of one-by-one
        vectors = embeddings.embed_documents(texts)
        
        # 2. Build PointStructs
        points = [
            PointStruct(
                id=str(uuid.uuid4()),
                vector={"dense": vector},
                payload={
                    "text": item["text"],
                    **item["metadata"]
                }
            )
            for item, vector in zip(batch, vectors)
        ]
        
        # 3. Batch upload to Qdrant Cloud (no buffer needed here)
        qdrant_client.upsert(collection_name=collection_name, points=points)
        
        # 4. Buffer to respect Gemini Free Tier RPM/TPM limits
        time.sleep(delay_seconds)

    for file in uploaded_files:
        for chunk_data in pagewise_markdown_header_chunker(file):
            chunk_batch.append(chunk_data)
            
            if len(chunk_batch) >= batch_size:
                process_and_upsert(chunk_batch)
                chunk_batch = []

    # Upload any remaining chunks after the loop finishes
    if chunk_batch:
        process_and_upsert(chunk_batch)

    return True

