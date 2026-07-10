"""Vector store retriever construction using LangChain and ChromaDB."""

from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_ollama import OllamaEmbeddings

from backend.utils.logging import get_logger
from config import get_settings

logger = get_logger("retrieval")


def _get_embeddings() -> OllamaEmbeddings:
    """Create the Ollama embeddings instance.

    Returns:
        Configured OllamaEmbeddings instance.
    """
    settings = get_settings()
    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )


def _get_chroma_path(session_id: str) -> Path:
    """Get the ChromaDB path for a session.

    Args:
        session_id: Session identifier.

    Returns:
        Path to the session's ChromaDB directory.
    """
    settings = get_settings()
    return settings.vectordb_dir / session_id / "chroma"


def get_vector_store(session_id: str) -> Chroma | None:
    """Get or create a ChromaDB vector store for a session.

    Args:
        session_id: Session identifier.

    Returns:
        Chroma vector store or None if the session directory doesn't exist.
    """
    settings = get_settings()
    session_path = settings.vectordb_dir / session_id
    if not session_path.exists():
        return None

    chroma_path = _get_chroma_path(session_id)
    chroma_path.mkdir(parents=True, exist_ok=True)

    embeddings = _get_embeddings()
    return Chroma(
        persist_directory=str(chroma_path),
        embedding_function=embeddings,
        collection_name="session_documents",
    )


def get_retriever(session_id: str) -> VectorStoreRetriever | None:
    """Get a LangChain retriever for a session's vector store.

    Args:
        session_id: Session identifier.

    Returns:
        VectorStoreRetriever or None if no vector store exists.
    """
    settings = get_settings()
    vector_store = get_vector_store(session_id)
    if vector_store is None:
        return None

    try:
        # Check if collection has any documents
        collection = vector_store._collection
        if collection.count() == 0:
            return None
    except Exception:
        return None

    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.retrieval_top_k},
    )


def get_similarity_scores(session_id: str, query: str) -> list[float]:
    """Get similarity scores for a query against the vector store.

    Args:
        session_id: Session identifier.
        query: Query text.

    Returns:
        List of similarity scores (higher is more similar).
    """
    settings = get_settings()
    vector_store = get_vector_store(session_id)
    if vector_store is None:
        return []

    try:
        results = vector_store.similarity_search_with_relevance_scores(
            query, k=settings.retrieval_top_k
        )
        return [score for _, score in results]
    except Exception as e:
        logger.warning("Similarity score retrieval failed: %s", e)
        return []


def add_documents_to_store(
    session_id: str,
    documents: list,
) -> int:
    """Add documents to the session's vector store.

    Args:
        session_id: Session identifier.
        documents: List of LangChain Document objects to add.

    Returns:
        Number of documents added.
    """
    settings = get_settings()
    session_path = settings.vectordb_dir / session_id
    session_path.mkdir(parents=True, exist_ok=True)

    chroma_path = _get_chroma_path(session_id)
    chroma_path.mkdir(parents=True, exist_ok=True)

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
