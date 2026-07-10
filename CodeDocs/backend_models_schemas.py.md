# backend/models/schemas.py — Line-by-Line Documentation

## Purpose
Defines all Pydantic data models used across the application for request validation, response serialization, and domain objects. Acts as the single source of truth for data shapes.

---

## Imports (Lines 1-7)

```python
"""Shared Pydantic models for requests, responses, and domain objects."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field
```
- `datetime` — For timestamp fields.
- `StrEnum` — Python 3.11+ string enumeration (values are strings, serializable to JSON directly).
- `Any` — Type hint for flexible dict values.
- `BaseModel` — Pydantic base class providing validation, serialization, and schema generation.
- `Field` — Adds constraints (min_length, max_length, default_factory, pattern) and metadata to fields.

---

## Enums (Lines 10-32)

### SessionStatus
```python
class SessionStatus(StrEnum):
    ACTIVE = "active"
    INDEXING = "indexing"
    ERROR = "error"
```
- Represents the lifecycle state of a knowledge session.
- `ACTIVE` — Session is ready for queries.
- `INDEXING` — Currently ingesting new content.
- `ERROR` — An error occurred during processing.

### SearchStatus
```python
class SearchStatus(StrEnum):
    SEARCHING = "searching"
    EXTRACTING = "extracting"
    PARSING_PDF = "parsing_pdf"
    EMBEDDING = "embedding"
    UPDATING_KNOWLEDGE = "updating_knowledge"
    RETRIEVING = "retrieving"
    GENERATING = "generating"
    COMPLETE = "complete"
    ERROR = "error"
```
- Status updates sent to the frontend during the RAG pipeline.
- Each value maps to a user-visible status message (e.g., "🔍 Searching the web...").

---

## Request Models (Lines 35-60)

### CreateSessionRequest
```python
class CreateSessionRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=200, description="Session topic")
```
- Request body for `POST /api/sessions`.
- `...` (Ellipsis) means the field is **required** (no default).
- `min_length=1` — Prevents empty strings.
- `max_length=200` — Limits topic name length.
- FastAPI returns 422 Validation Error if constraints are violated.

### AskQuestionRequest
```python
class AskQuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="User question")
```
- Request body for `POST /api/sessions/{id}/ask` and `/ask/stream`.
- Same pattern — required, non-empty, max 2000 characters.

### ConfigUpdateRequest
```python
class ConfigUpdateRequest(BaseModel):
    chunk_size: int | None = None
    chunk_overlap: int | None = None
    # ... more optional fields
```
- All fields are `Optional` (defaulting to `None`).
- `int | None` — Union type syntax (Python 3.10+). Field can be an int or None.
- Used for partial updates where only specified fields change.

---

## Response Models (Lines 63-173)

### SessionInfo
```python
class SessionInfo(BaseModel):
    session_id: str
    topic: str
    created_at: datetime
    last_updated: datetime
    status: SessionStatus
    source_count: int = 0
    message_count: int = 0
```
- Summary view of a session (used in list endpoints).
- `source_count` and `message_count` default to 0 for newly created sessions.
- `datetime` fields are automatically serialized to ISO 8601 format in JSON.

### SessionDetail
```python
class SessionDetail(BaseModel):
    session_id: str
    topic: str
    created_at: datetime
    last_updated: datetime
    status: SessionStatus
    sources: list["SourceInfo"]
    message_count: int = 0
    config: dict[str, Any] = Field(default_factory=dict)
```
- Full session view (used for single session endpoint).
- `sources: list["SourceInfo"]` — Forward reference (string) because `SourceInfo` is defined later in the file.
- `Field(default_factory=dict)` — Creates a new empty dict for each instance (avoids mutable default sharing).

### SourceInfo
```python
class SourceInfo(BaseModel):
    url: str
    title: str
    content_type: str
    timestamp: datetime
    chunk_count: int = 0
```
- Represents a single ingested document source.
- `content_type`: "html", "pdf", "markdown", etc.
- `chunk_count`: How many text chunks were created from this source.

### ChatMessage
```python
class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now())
    sources: list["SourceInfo"] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
```
- A single message in chat history.
- `pattern="^(user|assistant|system)$"` — Regex constraint; role must be exactly one of these three values.
- `default_factory=lambda: datetime.now()` — Generates current timestamp if not provided.
- `sources` — Attached source citations (only on assistant messages).
- `metadata` — Flexible key-value store (e.g., `{"knowledge_gap_detected": true}`).

### AnswerResponse
```python
class AnswerResponse(BaseModel):
    answer: str
    sources: list[SourceInfo] = Field(default_factory=list)
    knowledge_gap_detected: bool = False
    new_sources_added: list[SourceInfo] = Field(default_factory=list)
```
- Return value from `POST /api/sessions/{id}/ask`.
- `answer` — The generated text response.
- `sources` — Citations used to generate the answer.
- `knowledge_gap_detected` — Whether the pipeline had to search for more information.
- `new_sources_added` — Sources added during knowledge enrichment.

### StreamEvent
```python
class StreamEvent(BaseModel):
    event: str
    data: str
```
- Represents a single SSE event structure.
- `event` — Event name (status, token, sources, done, error).
- `data` — JSON-encoded payload string.

### HealthResponse
```python
class HealthResponse(BaseModel):
    status: str = "healthy"
    ollama_connected: bool = False
    vectordb_available: bool = True
    version: str = "1.0.0"
```
- Response from `GET /api/health`.
- All fields have defaults so the endpoint always returns a valid response.

### SystemStatusResponse
```python
class SystemStatusResponse(BaseModel):
    status: str
    ollama: dict[str, Any]
    vectordb: dict[str, Any]
    sessions: dict[str, Any]
    config: dict[str, Any]
```
- Detailed system info from `GET /api/status`.
- Uses flexible `dict[str, Any]` for nested objects that don't need strict typing.

### ConfigResponse
```python
class ConfigResponse(BaseModel):
    ollama_base_url: str
    llm_model: str
    embedding_model: str
    # ... all 16 config fields
```
- Mirrors the settings from `config.py` for frontend display.
- All fields are required (no defaults) — ensures the backend always provides complete config.

### ErrorResponse
```python
class ErrorResponse(BaseModel):
    detail: str
    error_code: str | None = None
```
- Standard error shape.
- `detail` — Human-readable error message.
- `error_code` — Optional machine-readable code for programmatic handling.

---

## Key Concepts

- **Pydantic Validation**: FastAPI automatically validates request bodies against these models and returns 422 errors with field-level details if validation fails.
- **JSON Serialization**: Models auto-serialize to JSON with proper date formatting, enum values, and nested objects.
- **Forward References**: Using `"SourceInfo"` (string) before the class is defined allows circular/late references.
- **`default_factory`**: Prevents the Python mutable default argument bug (all instances sharing the same list/dict).
