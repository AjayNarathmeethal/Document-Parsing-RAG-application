# Knowledge Base Assistant

A Streamlit-based Retrieval-Augmented Generation (RAG) application that lets users ask questions about reference documents uploaded to a Qdrant knowledge base.

The application has two main areas:

-   **Knowledge Assistant:** A chat interface where users ask questions and receive answers grounded in retrieved document content.
-   **Admin Console:** An authenticated management page where an`administrator uploads reference documents and processes them into the vector database.

## Features

-   Streamlit multi-page interface with a chat page and an admin console.
-   PDF text extraction and chunking using PyMuPDF's `to_chunks()` functionality.
-   Chunking configured to preserve tables and exclude page headers and footers.
-   Dense embeddings generated with Google's Gemini embedding model.
-   Qdrant Cloud vector storage.
-   Hybrid retrieval combining dense vector search and Qdrant full-text BM25 search.
-   Reciprocal Rank Fusion (RRF) to combine dense and lexical search results.
-   Gemini-powered answer generation using retrieved document context.
-   Conversation history included in the answer-generation prompt.
-   Retrieved document chunks and source metadata can be expanded in the chat interface.

## Application Screens

The application is organized into two pages:

1.  **Knowledge Assistant** --- users submit questions and view answers, with an expandable section showing retrieved document chunks and their metadata.
2.  **Admin Console** --- an administrator logs in and uploads reference documents for processing.


### Knowledge Assistant
![Knowledge Assistant](screenshots/Chat Screen.png)

### Admin Console
![Admin Console](screenshots/Ingestion -Management Console.png)


## Technology Stack

  Component                     Technology
  ----------------------------- -------------------------------------------------
  User interface                Streamlit
  PDF extraction and chunking   PyMuPDF
  Embeddings                    Google Gemini Embeddings (`gemini-embedding-2`)
  Answer generation             Google Gemini (`gemini-3.5-flash-lite`)
  Vector database               Qdrant Cloud
  Retrieval orchestration       LangChain
  Hybrid retrieval fusion       Qdrant Reciprocal Rank Fusion (RRF)
  Configuration                 `python-dotenv`

## How It Works

### 1. Document ingestion

An administrator uploads documents from the Admin Console and selects **Process & Vectorize Docs**.

For PDF files, the ingestion pipeline:

1.  Reads the uploaded file into memory.
2.  Opens the PDF with PyMuPDF.
3.  Extracts chunks using `pdf.to_chunks()` with the following settings:
    -   `max_tokens=2200`
    -   `min_tokens=400`
    -   `merge_small_chunks=True`
    -   `respect_section_starts=True`
    -   `table_mode="preserve"`
    -   `header_footer_mode="exclude"`
4.  Stores the chunk text and metadata, including the file name, page range, section ID, section path, token count, and chunk type.
5.  Generates dense embeddings for each batch of chunks.
6.  Upserts the vectors and payloads into Qdrant.

### 2. Hybrid retrieval

When a user submits a question, the application:

1.  Generates a dense embedding for the question using the Gemini embedding model.
2.  Runs dense vector search against the Qdrant collection.
3.  Runs a full-text BM25 query against the indexed `text` payload field.
4.  Combines the two result lists using Qdrant's Reciprocal Rank Fusion (RRF).
5.  Returns the top five results as LangChain `Document` objects.

The current retrieval configuration requests up to 20 candidates from
each prefetch search and returns five fused results.

### 3. Answer generation

The retrieved chunks are formatted as knowledge-base context and passed to the Gemini chat model through a LangChain expression-language (LCEL) chain.

The prompt instructs the model to:

-   Use the knowledge-base context as the primary source of factual information.
-   Use conversation history to understand follow-up questions and references.
-   State when the knowledge base does not contain enough information to answer.

The chat page also provides an expandable **Retrieved Documents** section so users can inspect the retrieved content and available source metadata.

## Project Structure

``` text
.
├── app.py          # Streamlit entry point and page navigation
├── admin.py        # Admin login and document upload interface
├── chat.py         # Chat UI and RAG response chain
├── ingestion.py    # PDF chunking, embedding, and Qdrant upsert
├── services.py     # Qdrant, embedding, retriever, and chat model setup
├── .env            # Local environment variables (do not commit)
└── README.md
```

## Prerequisites

Before running the application, you need:

-   Python 3.10 or later (use a Python version compatible with the packages you install).
-   A Qdrant Cloud cluster and its URL and API key.
-   A Google AI API key with access to the Gemini embedding and chat models.



The Qdrant collection uses a named dense vector and a full-text index on the `text` payload field. The collection and index configuration must match the settings used by the retrieval code.

## Current Limitations and Notes

-   **PDF processing:** The PDF ingestion path is implemented. The TXT and DOCX branches in `ingestion.py` are placeholders and do not yet implement text extraction and indexing. Although the upload control currently lists PDF, TXT, and DOCX, PDF is the supported ingestion format in the current implementation.
-   **Admin authentication:** The username and password are currently hardcoded as `admin` and `admin` in `admin.py`. This is for local development only. Replace this with secure authentication and store credentials outside source code before deploying the application.
-   **Collection management:** The ingestion code creates the collection and full-text index when the collection does not already exist. If the collection already exists, it skips creation; it does not currently validate or repair an existing collection's schema.
-   **Evaluation:** A RAGAS evaluation workflow and benchmark dataset are not included in the current application code.

## Security Recommendations

Before making the application available beyond local development:

-   Replace the hardcoded admin credentials with a secure authentication mechanism.
-   Keep Google and Qdrant credentials in environment variables or a secrets manager.
-   Do not commit `.env` files, API keys, or other secrets.
-   Use access controls for the Streamlit application and Qdrant collection.
-   Review logging and error handling to ensure credentials and sensitive document content are not exposed.

## Future Improvements

Potential next steps for the project include:

-   Implement TXT and DOCX ingestion.
-   Add document management features, such as listing and removing indexed documents.
-   Add metadata filtering to narrow retrieval by file, page, or section.
-   Add a RAGAS evaluation pipeline with a curated question-and-ground-truth dataset.
-   Add automated tests for ingestion, retrieval, and answer generation.
-   Improve authentication and deployment configuration.

## License

Add the license you intend to use for this repository. Until a license is added, do not assume that others have permission to reuse, modify, or distribute the project.
