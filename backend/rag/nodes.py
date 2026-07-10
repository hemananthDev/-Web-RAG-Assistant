"""LangGraph node implementations for the RAG pipeline."""

from typing import Any, TypedDict

from langchain_core.documents import Document

from backend.models.schemas import SourceInfo
from backend.rag.chains import build_generation_chain
from backend.rag.retriever import get_retriever
from backend.utils.logging import get_logger
from config import get_settings

logger = get_logger("retrieval")


class RagState(TypedDict, total=False):
    """State for the RAG pipeline graph."""

    session_id: str
    question: str
    context_documents: list[Document]
    knowledge_gap_detected: bool
    enrichment_attempted: bool
    answer: str
    sources: list[SourceInfo]
    new_sources: list[SourceInfo]


async def retrieve_node(state: RagState) -> dict[str, Any]:
    """Retrieve relevant documents from the vector store.

    Args:
        state: Current graph state.

    Returns:
        Updated state with context_documents.
    """
    session_id = state["session_id"]
    question = state["question"]
    get_settings()

    logger.info("Retrieving documents for session %s", session_id)

    retriever = get_retriever(session_id)
    if retriever is None:
        logger.warning("No vector store found for session %s", session_id)
        return {"context_documents": []}

    try:
        documents = await retriever.ainvoke(question)
        logger.info("Retrieved %d documents", len(documents))
        return {"context_documents": documents}
    except Exception as e:
        logger.error("Retrieval failed: %s", e)
        return {"context_documents": []}


async def evaluate_context_node(state: RagState) -> dict[str, Any]:
    """Evaluate whether retrieved context is sufficient to answer the question.

    Uses the KnowledgeGapDetector which implements both:
    1. Similarity threshold check
    2. LLM-based gap detection

    Args:
        state: Current graph state.

    Returns:
        Updated state with knowledge_gap_detected flag.
    """
    from backend.rag.gap_detector import KnowledgeGapDetector

    documents = state.get("context_documents", [])
    question = state["question"]
    session_id = state["session_id"]

    # If already attempted enrichment, don't try again
    if state.get("enrichment_attempted"):
        return {"knowledge_gap_detected": False}

    detector = KnowledgeGapDetector(session_id)
    result = await detector.detect_gap(question, documents)

    if result.gap_detected:
        logger.info("Knowledge gap detected: %s", result.reason)

    return {"knowledge_gap_detected": result.gap_detected}


async def generate_answer_node(state: RagState) -> dict[str, Any]:
    """Generate an answer using the retrieved context.

    Args:
        state: Current graph state.

    Returns:
        Updated state with answer and sources.
    """
    documents = state.get("context_documents", [])
    question = state["question"]

    if not documents:
        return {
            "answer": (
                "I don't have enough information to answer this question. "
                "The knowledge base may need to be populated first by asking "
                "about the session topic."
            ),
            "sources": [],
        }

    # Build context from documents
    context_text = "\n\n".join(doc.page_content for doc in documents)

    # Generate answer using LangChain
    generation_chain = build_generation_chain()
    try:
        answer = await generation_chain.ainvoke({
            "question": question,
            "context": context_text,
        })
    except Exception as e:
        logger.error("Generation failed: %s", e)
        answer = f"I encountered an error generating the answer: {e!s}"

    # Extract source info from document metadata
    sources = _extract_sources(documents)

    return {"answer": answer, "sources": sources}


async def enrich_knowledge_node(state: RagState) -> dict[str, Any]:
    """Enrich the knowledge base by searching and ingesting new content.

    Args:
        state: Current graph state.

    Returns:
        Updated state with enrichment_attempted flag and new_sources.
    """
    from backend.services.search_service import search_and_ingest

    session_id = state["session_id"]
    question = state["question"]

    logger.info("Enriching knowledge for session %s with query: %s", session_id, question)

    try:
        new_sources = await search_and_ingest(session_id, question)
        logger.info("Added %d new sources", len(new_sources))
        return {
            "enrichment_attempted": True,
            "knowledge_gap_detected": False,
            "new_sources": new_sources,
        }
    except Exception as e:
        logger.error("Knowledge enrichment failed: %s", e)
        return {
            "enrichment_attempted": True,
            "knowledge_gap_detected": False,
            "new_sources": [],
        }


def _extract_sources(documents: list[Document]) -> list[SourceInfo]:
    """Extract unique source information from retrieved documents.

    Args:
        documents: List of LangChain documents.

    Returns:
        Deduplicated list of SourceInfo.
    """
    from datetime import UTC, datetime

    seen_urls: set[str] = set()
    sources: list[SourceInfo] = []

    for doc in documents:
        url = doc.metadata.get("url", "")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        sources.append(SourceInfo(
            url=url,
            title=doc.metadata.get("title", ""),
            content_type=doc.metadata.get("content_type", "html"),
            timestamp=datetime.fromisoformat(
                doc.metadata.get("timestamp", datetime.now(UTC).isoformat())
            ),
            chunk_count=doc.metadata.get("chunk_count", 1),
        ))

    return sources
