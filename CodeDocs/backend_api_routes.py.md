# backend/api/routes.py — Line-by-Line Documentation

## Purpose
Defines all HTTP API endpoints for the Web RAG Assistant. Includes health checks, session management CRUD, and question answering (both synchronous and streaming via Server-Sent Events).

---

## Imports (Lines 1-24)

```python
"""API route definitions for the Web RAG Assistant."""

import json
from datetime import UTC, datetime
```
- `json` — Serializes Python dicts to JSON strings for SSE events.
- `UTC` — Timezone constant for UTC timestamps.
- `datetime` — Creates timestamp objects.

```python
from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse
```
- `APIRouter` — Groups related routes together (like a blueprint).
- `HTTPException` — Raises HTTP errors with status codes and messages.
- `EventSourceResponse` — Enables Server-Sent Events (SSE) for real-time streaming to the client.

```python
from backend.models.schemas import (
    AnswerResponse, AskQuestionRequest, ChatMessage, ConfigResponse,
    CreateSessionRequest, HealthResponse, SessionDetail, SessionInfo,
    SessionStatus, SourceInfo, SystemStatusResponse,
)
from backend.services.session_manager import SessionManager
from backend.utils.logging import get_logger
from config import get_settings
```
- Imports all Pydantic models for request/response validation.
- `SessionManager` — Service class for session CRUD operations.
- `get_logger` — Gets a named logger instance.
- `get_settings` — Gets the application configuration.

---

## Router Setup (Lines 26-31)

```python
router = APIRouter()
logger = get_logger("app")
```
- Creates the router instance that all endpoints are registered on.
- Creates a logger named "app" for route-level logging.

```python
def _get_session_manager() -> SessionManager:
    """Get session manager instance."""
    return SessionManager()
```
- Factory function that creates a new `SessionManager` per request. This ensures it reads fresh file data.

---

## Health & Status Endpoints (Lines 36-97)

### GET /health

```python
@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
```
- Registers a GET endpoint at `/health` (becomes `/api/health` with the prefix).
- `response_model=HealthResponse` — FastAPI validates the response matches this Pydantic model.

**Logic:**
1. Tries to connect to Ollama at the configured URL with a 5-second timeout.
2. If the connection succeeds (HTTP 200), sets `ollama_connected=True`.
3. Checks if the VectorDB directory exists.
4. Returns health status with component availability.

### GET /status

- More detailed than `/health` — includes model list from Ollama, session counts, and config info.
- Queries `GET /api/tags` from Ollama to get available models.
- Counts active sessions from the session manager.

### GET /config

- Returns all current configuration values as a `ConfigResponse`.
- Useful for the frontend to display settings without needing `.env` access.

---

## Session Management Endpoints (Lines 100-170)

### POST /sessions (status_code=201)
- Creates a new knowledge session.
- Request body: `{"topic": "Machine Learning"}`.
- Returns `SessionInfo` with the generated `session_id`.
- Returns 201 Created (not default 200).

### GET /sessions
- Lists all sessions sorted by creation date (newest first).
- Returns array of `SessionInfo` objects.

### GET /sessions/{session_id}
- Returns detailed info about a specific session including sources.
- Returns 404 if session doesn't exist.

### DELETE /sessions/{session_id} (status_code=204)
- Deletes session and all its data (ChromaDB, metadata, history).
- Returns 204 No Content on success, 404 if not found.

### POST /sessions/{session_id}/clear (status_code=204)
- Clears chat history only, preserving the vector database.
- Returns 204 on success, 404 if session not found.

### GET /sessions/{session_id}/history
- Returns the full chat message history for a session.
- Each message includes role, content, timestamp, sources, and metadata.

---

## Question Answering Endpoints (Lines 173-309)

### POST /sessions/{session_id}/ask (Non-Streaming)

```python
@router.post("/sessions/{session_id}/ask", response_model=AnswerResponse)
async def ask_question(session_id: str, request: AskQuestionRequest) -> AnswerResponse:
```

**Flow:**
1. Validates session exists.
2. Imports `run_rag_pipeline` (lazy import avoids circular dependencies at startup).
3. Saves the user's question as a `ChatMessage`.
4. Runs the full RAG pipeline (retrieve → evaluate → possibly enrich → generate).
5. Saves the assistant's response as a `ChatMessage`.
6. Returns `AnswerResponse` with answer, sources, and gap detection info.
7. On failure, logs the error and returns HTTP 500 with error message.

### POST /sessions/{session_id}/ask/stream (SSE Streaming)

```python
@router.post("/sessions/{session_id}/ask/stream")
async def ask_question_stream(session_id: str, request: AskQuestionRequest) -> EventSourceResponse:
```

**Flow:**
1. Validates session exists.
2. Saves user message.
3. Defines `event_generator()` — an async generator that yields SSE events.
4. Returns `EventSourceResponse` wrapping the generator.

**Inside `event_generator()`:**
- Iterates over events from `run_rag_pipeline_stream()`.
- Each event has a `type` field determining what to send to the client:
  - `"status"` → Pipeline stage update (searching, embedding, etc.)
  - `"token"` → Single character/token of the answer (accumulated into `full_answer`)
  - `"sources"` → Source citations for the answer
  - `"knowledge_gap"` → Signals that a knowledge gap was detected
  - `"new_sources"` → New sources added during enrichment
  - `"done"` → Stream complete
- After streaming completes, saves the full assembled answer as a chat message.
- On error, yields an error event to the client.

---

## Key Design Patterns

1. **Lazy imports**: `from backend.rag.graph import run_rag_pipeline` is inside the function body to avoid circular import issues at module load time.
2. **Error propagation**: Uses `raise ... from e` to maintain the exception chain for debugging.
3. **SSE format**: Each yielded dict has `"event"` (event name) and `"data"` (JSON string) matching the SSE spec.
4. **Session validation**: Every endpoint that takes `session_id` checks existence first and returns 404 if missing.
