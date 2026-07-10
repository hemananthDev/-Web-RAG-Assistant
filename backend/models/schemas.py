"""Shared Pydantic models for requests, responses, and domain objects."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

# --- Enums ---


class SessionStatus(StrEnum):
    """Status of a knowledge session."""

    ACTIVE = "active"
    INDEXING = "indexing"
    ERROR = "error"


class SearchStatus(StrEnum):
    """Status updates during search/RAG operations."""

    SEARCHING = "searching"
    EXTRACTING = "extracting"
    PARSING_PDF = "parsing_pdf"
    EMBEDDING = "embedding"
    UPDATING_KNOWLEDGE = "updating_knowledge"
    RETRIEVING = "retrieving"
    GENERATING = "generating"
    COMPLETE = "complete"
    ERROR = "error"


# --- Request Models ---


class CreateSessionRequest(BaseModel):
    """Request to create a new knowledge session."""

    topic: str = Field(..., min_length=1, max_length=200, description="Session topic")


class AskQuestionRequest(BaseModel):
    """Request to ask a question in a session."""

    question: str = Field(..., min_length=1, max_length=2000, description="User question")


class ConfigUpdateRequest(BaseModel):
    """Request to update configuration values."""

    chunk_size: int | None = None
    chunk_overlap: int | None = None
    retrieval_top_k: int | None = None
    similarity_threshold: float | None = None
    knowledge_gap_threshold: float | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    max_search_results: int | None = None
    max_crawl_depth: int | None = None
    max_recursive_pages: int | None = None


# --- Response Models ---


class SessionInfo(BaseModel):
    """Summary information about a session."""

    session_id: str
    topic: str
    created_at: datetime
    last_updated: datetime
    status: SessionStatus
    source_count: int = 0
    message_count: int = 0


class SessionDetail(BaseModel):
    """Detailed session information including sources."""

    session_id: str
    topic: str
    created_at: datetime
    last_updated: datetime
    status: SessionStatus
    sources: list["SourceInfo"]
    message_count: int = 0
    config: dict[str, Any] = Field(default_factory=dict)


class SourceInfo(BaseModel):
    """Information about an ingested source."""

    url: str
    title: str
    content_type: str
    timestamp: datetime
    chunk_count: int = 0


class ChatMessage(BaseModel):
    """A single chat message."""

    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now())
    sources: list["SourceInfo"] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AnswerResponse(BaseModel):
    """Response containing the RAG-generated answer."""

    answer: str
    sources: list[SourceInfo] = Field(default_factory=list)
    knowledge_gap_detected: bool = False
    new_sources_added: list[SourceInfo] = Field(default_factory=list)


class StreamEvent(BaseModel):
    """Server-sent event for streaming responses."""

    event: str
    data: str


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    ollama_connected: bool = False
    vectordb_available: bool = True
    version: str = "1.0.0"


class SystemStatusResponse(BaseModel):
    """System status response with detailed component info."""

    status: str
    ollama: dict[str, Any]
    vectordb: dict[str, Any]
    sessions: dict[str, Any]
    config: dict[str, Any]


class ConfigResponse(BaseModel):
    """Current configuration response."""

    ollama_base_url: str
    llm_model: str
    embedding_model: str
    max_search_results: int
    max_crawl_depth: int
    max_recursive_pages: int
    chunk_size: int
    chunk_overlap: int
    retrieval_top_k: int
    similarity_threshold: float
    knowledge_gap_threshold: float
    temperature: float
    max_tokens: int
    streaming: bool
    pdf_support: bool
    duplicate_detection: bool


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str
    error_code: str | None = None
