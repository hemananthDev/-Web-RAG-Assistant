# Documentation: `backend/services/session_manager.py`

## File Purpose Summary

This file implements the `SessionManager` class, which is the core business logic layer for managing knowledge sessions in the Web RAG Assistant. It handles the full lifecycle of sessions: creation, listing, retrieval, deletion, and mutation of session state (chat history, sources, metadata). All session data is persisted as JSON files within a filesystem-based storage structure under the `VectorDB/` directory.

**Key responsibilities:**
- Creating session directories with structured metadata files
- CRUD operations on sessions
- Managing chat history (add messages, retrieve history, clear)
- Tracking ingested sources per session
- Updating session status and timestamps

---

## Line-by-Line Explanation

### Module Docstring & Imports

```python
"""Session management service for creating, deleting, and managing knowledge sessions."""
```
Module-level docstring describing the file's purpose.

```python
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
```
- `json`: For reading/writing JSON session files.
- `shutil`: For recursively deleting session directories (`rmtree`).
- `datetime` / `UTC`: For timezone-aware timestamps on session events.
- `Path`: Object-oriented filesystem path manipulation.
- `Any`: Type hint for JSON data which can be any structure.

```python
from backend.models.schemas import (
    ChatMessage,
    SessionDetail,
    SessionInfo,
    SessionStatus,
    SourceInfo,
)
```
Imports Pydantic models that define the data contracts for sessions, messages, and sources. These enforce schema validation and provide serialization.

```python
from backend.utils.helpers import format_session_dirname
```
Utility function that converts a topic string into a filesystem-safe directory name (likely slugifying and adding a timestamp or unique ID).

```python
from backend.utils.logging import get_logger
```
Structured logging utility for consistent log formatting across the application.

```python
from config import get_settings
```
Retrieves application settings (a Pydantic Settings instance) including paths, chunk sizes, thresholds, etc.

```python
logger = get_logger("sessions")
```
Creates a logger instance namespaced to "sessions" for filtering and identifying logs from this module.

---

### Class Definition

```python
class SessionManager:
    """Manages lifecycle of knowledge sessions including storage and metadata."""
```
The main class — a stateful service that encapsulates all session operations. It follows the **Service Pattern**, centralizing business logic in a single class.

---

### `__init__`

```python
def __init__(self) -> None:
    """Initialize session manager with vector DB path from settings."""
    self._settings = get_settings()
    self._base_path = self._settings.vectordb_dir
    self._base_path.mkdir(parents=True, exist_ok=True)
```

| Line | Explanation |
|------|-------------|
| `self._settings = get_settings()` | Loads centralized application configuration (Pydantic Settings singleton). |
| `self._base_path = self._settings.vectordb_dir` | Sets the root directory where all sessions are stored (e.g., `VectorDB/`). |
| `self._base_path.mkdir(parents=True, exist_ok=True)` | Ensures the base directory exists on initialization, creating parent directories if needed. `exist_ok=True` prevents errors if it already exists. |

---

### `create_session`

```python
def create_session(self, topic: str) -> SessionInfo:
    """Create a new knowledge session with directory structure."""
    dirname = format_session_dirname(topic)
    session_path = self._base_path / dirname
    session_path.mkdir(parents=True, exist_ok=True)
```
- Generates a filesystem-safe directory name from the topic.
- Creates the session directory under the base VectorDB path.

```python
    now = datetime.now(UTC)
    metadata = {
        "session_id": dirname,
        "topic": topic,
        "created_at": now.isoformat(),
        "last_updated": now.isoformat(),
        "status": SessionStatus.ACTIVE.value,
    }
```
- Captures the current UTC time for audit timestamps.
- Builds a metadata dictionary with session identity, timestamps, and initial status.

```python
    self._write_json(session_path / "metadata.json", metadata)
    self._write_json(session_path / "chat_history.json", [])
    self._write_json(session_path / "sources.json", [])
    self._write_json(session_path / "session_config.json", {
        "chunk_size": self._settings.chunk_size,
        "chunk_overlap": self._settings.chunk_overlap,
        "retrieval_top_k": self._settings.retrieval_top_k,
        "similarity_threshold": self._settings.similarity_threshold,
    })
```
Creates four JSON files forming the session's data structure:
1. `metadata.json` — Session identity and state.
2. `chat_history.json` — Empty array for future messages.
3. `sources.json` — Empty array for future ingested sources.
4. `session_config.json` — Snapshot of RAG configuration at creation time (allows per-session tuning).

```python
    logger.info("Created session: %s", dirname)
    return SessionInfo(
        session_id=dirname,
        topic=topic,
        created_at=now,
        last_updated=now,
        status=SessionStatus.ACTIVE,
        source_count=0,
        message_count=0,
    )
```
Logs the creation event and returns a validated Pydantic `SessionInfo` model to the caller.

---

### `list_sessions`

```python
def list_sessions(self) -> list[SessionInfo]:
    """List all available sessions."""
    sessions: list[SessionInfo] = []
    if not self._base_path.exists():
        return sessions
```
Returns early with an empty list if the base directory doesn't exist.

```python
    for path in sorted(self._base_path.iterdir(), reverse=True):
        if path.is_dir() and (path / "metadata.json").exists():
            try:
                info = self._load_session_info(path)
                sessions.append(info)
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                logger.error("Failed to load session %s: %s", path.name, e)

    return sessions
```
- Iterates over all directories in the base path, sorted in **reverse order** (newest first, assuming directory names encode timestamps).
- Only considers directories that have a `metadata.json` file (validates it's a session, not stray files).
- Wraps loading in try/except to **gracefully handle corrupted session data** without crashing the entire listing.
- Uses **defensive programming** — a corrupted session doesn't block access to other sessions.

---

### `get_session`

```python
def get_session(self, session_id: str) -> SessionDetail | None:
    """Get detailed information about a specific session."""
    session_path = self._base_path / session_id
    if not session_path.exists():
        return None
```
Returns `None` for non-existent sessions (caller handles 404 logic).

```python
    metadata = self._read_json(session_path / "metadata.json")
    sources_data = self._read_json(session_path / "sources.json")
    chat_history = self._read_json(session_path / "chat_history.json")
    session_config = self._read_json(session_path / "session_config.json")
```
Loads all four JSON files to build a complete session detail view.

```python
    sources = [
        SourceInfo(
            url=s["url"],
            title=s.get("title", ""),
            content_type=s.get("content_type", "html"),
            timestamp=datetime.fromisoformat(s["timestamp"]),
            chunk_count=s.get("chunk_count", 0),
        )
        for s in sources_data
    ]
```
Transforms raw JSON source entries into validated `SourceInfo` Pydantic models using a list comprehension. Uses `.get()` with defaults for backward compatibility with older session formats.

```python
    return SessionDetail(
        session_id=session_id,
        topic=metadata["topic"],
        created_at=datetime.fromisoformat(metadata["created_at"]),
        last_updated=datetime.fromisoformat(metadata["last_updated"]),
        status=SessionStatus(metadata.get("status", "active")),
        sources=sources,
        message_count=len(chat_history),
        config=session_config,
    )
```
Constructs and returns the full `SessionDetail` model combining metadata, sources, message count, and config.

---

### `delete_session`

```python
def delete_session(self, session_id: str) -> bool:
    """Delete a session and all its data."""
    session_path = self._base_path / session_id
    if not session_path.exists():
        return False

    shutil.rmtree(session_path)
    logger.info("Deleted session: %s", session_id)
    return True
```
- Returns `False` if the session doesn't exist (signals to the API layer to return 404).
- Uses `shutil.rmtree` to recursively delete the entire session directory including all JSON files and vector DB data.
- Returns `True` on successful deletion.

---

### `clear_chat`

```python
def clear_chat(self, session_id: str) -> bool:
    """Clear chat history for a session, keeping vector DB intact."""
    session_path = self._base_path / session_id
    if not session_path.exists():
        return False

    self._write_json(session_path / "chat_history.json", [])
    self._update_timestamp(session_path)
    logger.info("Cleared chat for session: %s", session_id)
    return True
```
- Resets chat history to an empty array without affecting the vector store or sources.
- Updates the `last_updated` timestamp to reflect the modification.
- This is a **non-destructive** operation for the knowledge base — only conversation history is cleared.

---

### `add_message`

```python
def add_message(self, session_id: str, message: ChatMessage) -> None:
    """Add a message to the session chat history."""
    session_path = self._base_path / session_id
    history_path = session_path / "chat_history.json"
    history = self._read_json(history_path)
    history.append({
        "role": message.role,
        "content": message.content,
        "timestamp": message.timestamp.isoformat(),
        "sources": [s.model_dump(mode="json") for s in message.sources],
        "metadata": message.metadata,
    })
    self._write_json(history_path, history)
    self._update_timestamp(session_path)
```
- Reads the existing history, appends the new message as a dictionary, and writes back.
- Uses `model_dump(mode="json")` to serialize nested Pydantic `SourceInfo` objects to JSON-compatible dicts.
- This is a **read-modify-write** pattern (not atomic, but acceptable for single-user sessions).

---

### `get_chat_history`

```python
def get_chat_history(self, session_id: str) -> list[ChatMessage]:
    """Get chat history for a session."""
    session_path = self._base_path / session_id
    history_path = session_path / "chat_history.json"
    if not history_path.exists():
        return []

    history = self._read_json(history_path)
    return [
        ChatMessage(
            role=msg["role"],
            content=msg["content"],
            timestamp=datetime.fromisoformat(msg["timestamp"]),
            sources=[SourceInfo(**s) for s in msg.get("sources", [])],
            metadata=msg.get("metadata", {}),
        )
        for msg in history
    ]
```
- Returns an empty list if the history file doesn't exist (handles edge cases).
- Deserializes JSON entries back into `ChatMessage` Pydantic models, including nested `SourceInfo` objects.
- Uses `.get()` with defaults for backward compatibility.

---

### `add_source`

```python
def add_source(self, session_id: str, source: SourceInfo) -> None:
    """Add a source to the session's source list."""
    session_path = self._base_path / session_id
    sources_path = session_path / "sources.json"
    sources = self._read_json(sources_path)
    sources.append({
        "url": source.url,
        "title": source.title,
        "content_type": source.content_type,
        "timestamp": source.timestamp.isoformat(),
        "chunk_count": source.chunk_count,
    })
    self._write_json(sources_path, sources)
    self._update_timestamp(session_path)
```
Appends a new source record to the session's sources file. Follows the same read-modify-write pattern as `add_message`.

---

### `get_session_path`

```python
def get_session_path(self, session_id: str) -> Path | None:
    """Get the filesystem path for a session."""
    path = self._base_path / session_id
    return path if path.exists() else None
```
Simple utility method returning the resolved path or `None`. Used by other services (like the RAG retriever) that need the physical directory.

---

### `update_status`

```python
def update_status(self, session_id: str, status: SessionStatus) -> None:
    """Update the session status."""
    session_path = self._base_path / session_id
    metadata_path = session_path / "metadata.json"
    if metadata_path.exists():
        metadata = self._read_json(metadata_path)
        metadata["status"] = status.value
        self._write_json(metadata_path, metadata)
```
Updates the status field in metadata (e.g., transitioning from `ACTIVE` to `BUILDING` during ingestion). Uses `.value` to store the enum as a string.

---

### Private Helper: `_load_session_info`

```python
def _load_session_info(self, path: Path) -> SessionInfo:
    """Load session info from a session directory."""
    metadata = self._read_json(path / "metadata.json")
    sources = self._read_json(path / "sources.json")
    chat_history = self._read_json(path / "chat_history.json")

    return SessionInfo(
        session_id=metadata["session_id"],
        topic=metadata["topic"],
        created_at=datetime.fromisoformat(metadata["created_at"]),
        last_updated=datetime.fromisoformat(metadata["last_updated"]),
        status=SessionStatus(metadata.get("status", "active")),
        source_count=len(sources),
        message_count=len(chat_history),
    )
```
Internal method used by `list_sessions`. Loads all session files and constructs a lightweight `SessionInfo` summary (includes counts but not full data).

---

### Private Helper: `_update_timestamp`

```python
def _update_timestamp(self, session_path: Path) -> None:
    """Update the last_updated timestamp in session metadata."""
    metadata_path = session_path / "metadata.json"
    if metadata_path.exists():
        metadata = self._read_json(metadata_path)
        metadata["last_updated"] = datetime.now(UTC).isoformat()
        self._write_json(metadata_path, metadata)
```
Updates `last_updated` in metadata whenever session state changes. Guards against missing metadata file.

---

### Static Helpers: `_read_json` and `_write_json`

```python
@staticmethod
def _read_json(path: Path) -> Any:
    """Read and parse a JSON file."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)

@staticmethod
def _write_json(path: Path, data: Any) -> None:
    """Write data to a JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
```
- `_read_json`: Opens and deserializes a JSON file with explicit UTF-8 encoding.
- `_write_json`: Serializes data to JSON with:
  - `indent=2` for human-readable formatting.
  - `default=str` as a fallback serializer (handles `datetime`, `Path`, and other non-standard types by converting to string).
- Both are `@staticmethod` since they don't depend on instance state.

---

## Key Concepts and Design Patterns

| Pattern | Application |
|---------|-------------|
| **Service Pattern** | `SessionManager` encapsulates all session business logic, keeping API routes thin. |
| **Filesystem as Database** | Sessions are stored as directories with JSON files — simple, portable, no external DB dependency. |
| **Convention over Configuration** | Fixed file names (`metadata.json`, `chat_history.json`, etc.) form a predictable schema. |
| **Defensive Programming** | `list_sessions` gracefully handles corrupted sessions; methods return `None`/`False` for missing sessions. |
| **Configuration Snapshotting** | `session_config.json` captures settings at creation time, enabling per-session parameter tuning. |
| **Read-Modify-Write** | JSON files are read, modified in memory, and written back — acceptable for single-user access patterns. |
| **Pydantic Validation** | All public methods return validated Pydantic models, ensuring type safety at API boundaries. |
| **Separation of Concerns** | Session management is isolated from RAG pipeline, search, and API routing. |
| **UTC Timestamps** | All timestamps use `datetime.now(UTC)` for consistency across time zones. |
| **Optional Return Types** | Methods like `get_session` return `T | None` (Python 3.10+ union syntax) to signal "not found" without exceptions. |
