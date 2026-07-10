# Documentation: `backend/rag/retriever.py`

## File Purpose Summary

This file handles **vector store construction and retrieval** using ChromaDB and LangChain. It provides functions to create/access session-specific ChromaDB instances, build LangChain retrievers, compute similarity scores, and add documents to the store. Each session gets its own isolated ChromaDB collection stored on disk.

---

## Line-by-Line Explanation

### Imports

```python
"""Vector store retriever construction using LangChain and ChromaDB."""

from pathlib import Path
from langchain_chroma import Chroma
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_ollama import OllamaEmbeddings
from backend.utils.logging import get_logger
from config import get_settings

logger = get_logger("retrieval")
```

- `Path`: Object-oriented filesystem paths.
- `Chroma`: LangChain wrapper around ChromaDB for vector storage.
- `VectorStoreRetriever`: LangChain retriever interface returned by `as_retriever()`.
- `OllamaEmbeddings`: Generates embeddings via Ollama's embedding API.
- Structured logger for retrieval operations.

---

### `_get_embeddings()` Private Helper

```python
def _get_embeddings() -> OllamaEmbeddings:
    settings = get_settings()
    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )
```

Creates embedding function configured from settings (model: `nomic-embed-text:latest`). Used by all functions that interact with the vector store to ensure consistent embeddings.

---

### `_get_chroma_path()` Private Helper

```python
def _get_chroma_path(session_id: str) -> Path:
    settings = get_settings()
    return settings.vectordb_dir / session_id / "chroma"
```

Constructs the filesystem path for a session's ChromaDB: `VectorDB/{session_id}/chroma`. Each session is isolated in its own directory.

---

### `get_vector_store()`

```python
def get_vector_store(session_id: str) -> Chroma | None:
    settings = get_settings()
    session_path = settings.vectordb_dir / session_id
    if not session_path.exists():
        return None
```

Returns `None` if the session directory doesn't exist yet (no data ingested).

```python
    chroma_path = _get_chroma_path(session_id)
    chroma_path.mkdir(parents=True, exist_ok=True)

    embeddings = _get_embeddings()
    return Chroma(
        persist_directory=str(chroma_path),
        embedding_function=embeddings,
        collection_name="session_documents",
    )
```

Creates/opens a persistent ChromaDB instance:
- `persist_directory`: On-disk storage location.
- `embedding_function`: Used for query embedding during searches.
- `collection_name`: Fixed name `"session_documents"` — one collection per session.

---

### `get_retriever()`

```python
def get_retriever(session_id: str) -> VectorStoreRetriever | None:
    settings = get_settings()
    vector_store = get_vector_store(session_id)
    if vector_store is None:
        return None
```

Gets the vector store; returns `None` if it doesn't exist.

```python
    try:
        collection = vector_store._collection
        if collection.count() == 0:
            return None
    except Exception:
        return None
```

**Empty collection check**: Accesses the underlying ChromaDB collection to verify it has documents. Returns `None` for empty stores to trigger the knowledge gap flow. Uses `_collection` (private attribute) — a pragmatic choice since LangChain's Chroma wrapper doesn't expose a count method.

```python
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.retrieval_top_k},
    )
```

Creates a LangChain retriever with:
- `search_type="similarity"`: Standard cosine similarity search.
- `k`: Number of top results to return (configurable via settings).

---

### `get_similarity_scores()`

```python
def get_similarity_scores(session_id: str, query: str) -> list[float]:
    settings = get_settings()
    vector_store = get_vector_store(session_id)
    if vector_store is None:
        return []
```

Returns empty list if no vector store exists.

```python
    try:
        results = vector_store.similarity_search_with_relevance_scores(
            query, k=settings.retrieval_top_k
        )
        return [score for _, score in results]
    except Exception as e:
        logger.warning("Similarity score retrieval failed: %s", e)
        return []
```

Uses `similarity_search_with_relevance_scores` which returns `(Document, float)` tuples. Extracts just the scores for threshold comparison in gap detection. Higher scores = more relevant. Graceful failure returns empty list.

---

### `add_documents_to_store()`

```python
def add_documents_to_store(session_id: str, documents: list) -> int:
    settings = get_settings()
    session_path = settings.vectordb_dir / session_id
    session_path.mkdir(parents=True, exist_ok=True)

    chroma_path = _get_chroma_path(session_id)
    chroma_path.mkdir(parents=True, exist_ok=True)
```

Ensures directories exist before writing. Creates them if this is the first ingestion for a session.

```python
    embeddings = _get_embeddings()
    vector_store = Chroma(
        persist_directory=str(chroma_path),
        embedding_function=embeddings,
        collection_name="session_documents",
    )

    if documents:
        vector_store.add_documents(documents)
        logger.info("Added %d documents to session %s", len(documents), session_id)

    return len(documents)
```

Creates/opens the vector store and bulk-adds documents. `add_documents` handles embedding generation and ChromaDB insertion. Returns the count for logging/reporting. Skips the add call if documents list is empty.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **Session Isolation** | Each session gets its own ChromaDB directory and collection, preventing cross-contamination. |
| **Null Object Return** | Functions return `None` or `[]` instead of raising exceptions, enabling graceful pipeline flow. |
| **Persistent Vector Storage** | ChromaDB uses `persist_directory` for on-disk storage that survives restarts. |
| **Configuration-Driven** | Embedding model, base URL, top-k, and storage paths all come from centralized settings. |
| **Lazy Directory Creation** | Directories are created on-demand via `mkdir(parents=True, exist_ok=True)`. |
| **LangChain Retriever Interface** | `as_retriever()` produces a standard `VectorStoreRetriever` compatible with all LangChain operations. |
