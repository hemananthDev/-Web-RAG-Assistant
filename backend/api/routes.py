"""API route definitions for the Web RAG Assistant."""

import json
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from backend.models.schemas import (
    AnswerResponse,
    AskQuestionRequest,
    ChatMessage,
    ConfigResponse,
    CreateSessionRequest,
    HealthResponse,
    SessionDetail,
    SessionInfo,
    SessionStatus,
    SourceInfo,
    SystemStatusResponse,
)
from backend.services.session_manager import SessionManager
from backend.utils.logging import get_logger
from config import get_settings

router = APIRouter()
logger = get_logger("app")


def _get_session_manager() -> SessionManager:
    """Get session manager instance."""
    return SessionManager()


# --- Health & Status ---


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check application health status."""
    settings = get_settings()
    ollama_connected = False

    try:
        import httpx

        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            ollama_connected = response.status_code == 200
    except Exception as exc:
        logger.debug("Ollama health check failed: %s", exc)

    return HealthResponse(
        status="healthy",
        ollama_connected=ollama_connected,
        vectordb_available=settings.vectordb_dir.exists(),
    )


@router.get("/status", response_model=SystemStatusResponse)
async def system_status() -> SystemStatusResponse:
    """Get detailed system status."""
    settings = get_settings()
    manager = _get_session_manager()
    sessions = manager.list_sessions()

    ollama_info: dict[str, object] = {"connected": False, "models": []}
    try:
        import httpx

        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                ollama_info = {
                    "connected": True,
                    "models": [m["name"] for m in data.get("models", [])],
                }
    except Exception as exc:
        logger.debug("Ollama status check failed: %s", exc)

    active_count = sum(
        1 for s in sessions if s.status == SessionStatus.ACTIVE
    )

    return SystemStatusResponse(
        status="healthy" if ollama_info["connected"] else "degraded",
        ollama=ollama_info,
        vectordb={
            "path": str(settings.vectordb_dir),
            "exists": settings.vectordb_dir.exists(),
        },
        sessions={"total": len(sessions), "active": active_count},
        config={
            "llm_model": settings.llm_model,
            "embedding_model": settings.embedding_model,
        },
    )


@router.get("/config", response_model=ConfigResponse)
async def get_config() -> ConfigResponse:
    """Get current application configuration."""
    settings = get_settings()
    return ConfigResponse(
        ollama_base_url=settings.ollama_base_url,
        llm_model=settings.llm_model,
        embedding_model=settings.embedding_model,
        max_search_results=settings.max_search_results,
        max_crawl_depth=settings.max_crawl_depth,
        max_recursive_pages=settings.max_recursive_pages,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        retrieval_top_k=settings.retrieval_top_k,
        similarity_threshold=settings.similarity_threshold,
        knowledge_gap_threshold=settings.knowledge_gap_threshold,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        streaming=settings.streaming,
        pdf_support=settings.pdf_support,
        duplicate_detection=settings.duplicate_detection,
    )


# --- Session Management ---


@router.post("/sessions", response_model=SessionInfo, status_code=201)
async def create_session(request: CreateSessionRequest) -> SessionInfo:
    """Create a new knowledge session."""
    manager = _get_session_manager()
    session = manager.create_session(request.topic)
    logger.info("Session created: %s", session.session_id)
    return session


@router.get("/sessions", response_model=list[SessionInfo])
async def list_sessions() -> list[SessionInfo]:
    """List all knowledge sessions."""
    manager = _get_session_manager()
    return manager.list_sessions()


@router.get("/sessions/{session_id}", response_model=SessionDetail)
async def get_session(session_id: str) -> SessionDetail:
    """Get detailed information about a session."""
    manager = _get_session_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(session_id: str) -> None:
    """Delete a session and all its data."""
    manager = _get_session_manager()
    if not manager.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    logger.info("Session deleted: %s", session_id)


@router.post("/sessions/{session_id}/clear", status_code=204)
async def clear_chat(session_id: str) -> None:
    """Clear chat history for a session (keeps vector DB)."""
    manager = _get_session_manager()
    if not manager.clear_chat(session_id):
        raise HTTPException(status_code=404, detail="Session not found")


@router.get("/sessions/{session_id}/history", response_model=list[ChatMessage])
async def get_chat_history(session_id: str) -> list[ChatMessage]:
    """Get chat history for a session."""
    manager = _get_session_manager()
    if not manager.get_session_path(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return manager.get_chat_history(session_id)


# --- Question Answering ---


@router.post("/sessions/{session_id}/ask", response_model=AnswerResponse)
async def ask_question(
    session_id: str, request: AskQuestionRequest
) -> AnswerResponse:
    """Ask a question in a session using RAG pipeline (non-streaming)."""
    manager = _get_session_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    from backend.rag.graph import run_rag_pipeline

    user_msg = ChatMessage(
        role="user",
        content=request.question,
        timestamp=datetime.now(UTC),
    )
    manager.add_message(session_id, user_msg)

    try:
        result = await run_rag_pipeline(session_id, request.question)

        assistant_msg = ChatMessage(
            role="assistant",
            content=result.answer,
            timestamp=datetime.now(UTC),
            sources=result.sources,
            metadata={"knowledge_gap_detected": result.knowledge_gap_detected},
        )
        manager.add_message(session_id, assistant_msg)

        return result
    except Exception as e:
        logger.error("RAG pipeline error for session %s: %s", session_id, e)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate answer: {e!s}",
        ) from e


@router.post("/sessions/{session_id}/ask/stream")
async def ask_question_stream(
    session_id: str, request: AskQuestionRequest
) -> EventSourceResponse:
    """Ask a question with streaming response via SSE."""
    manager = _get_session_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    from backend.rag.graph import run_rag_pipeline_stream

    user_msg = ChatMessage(
        role="user",
        content=request.question,
        timestamp=datetime.now(UTC),
    )
    manager.add_message(session_id, user_msg)

    async def event_generator():  # type: ignore[no-untyped-def]
        """Generate SSE events from the RAG pipeline."""
        full_answer = ""
        sources: list[SourceInfo] = []
        knowledge_gap = False

        try:
            async for event in run_rag_pipeline_stream(
                session_id, request.question
            ):
                if event["type"] == "status":
                    yield {
                        "event": "status",
                        "data": json.dumps({"status": event["status"]}),
                    }
                elif event["type"] == "token":
                    full_answer += event["token"]
                    yield {
                        "event": "token",
                        "data": json.dumps({"token": event["token"]}),
                    }
                elif event["type"] == "sources":
                    sources = event["sources"]
                    source_data = [
                        s.model_dump(mode="json") for s in sources
                    ]
                    yield {
                        "event": "sources",
                        "data": json.dumps({"sources": source_data}),
                    }
                elif event["type"] == "knowledge_gap":
                    knowledge_gap = True
                    yield {
                        "event": "knowledge_gap",
                        "data": json.dumps({"detected": True}),
                    }
                elif event["type"] == "new_sources":
                    new_data = [
                        s.model_dump(mode="json")
                        for s in event["sources"]
                    ]
                    yield {
                        "event": "new_sources",
                        "data": json.dumps({"sources": new_data}),
                    }
                elif event["type"] == "done":
                    yield {
                        "event": "done",
                        "data": json.dumps({"complete": True}),
                    }

            assistant_msg = ChatMessage(
                role="assistant",
                content=full_answer,
                timestamp=datetime.now(UTC),
                sources=sources,
                metadata={"knowledge_gap_detected": knowledge_gap},
            )
            manager.add_message(session_id, assistant_msg)

        except Exception as e:
            logger.error("Streaming error for session %s: %s", session_id, e)
            yield {
                "event": "error",
                "data": json.dumps({"error": str(e)}),
            }

    return EventSourceResponse(event_generator())
