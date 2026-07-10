# Documentation: `tests/unit/test_session_manager.py`

## File Purpose Summary

This file contains **unit tests for the `SessionManager` service** in `backend/services/session_manager.py`. It verifies all session CRUD operations (create, read, update, delete), chat history management, source tracking, and status updates. The `SessionManager` is the core service managing independent topic knowledge bases on the filesystem.

---

## Imports

| Line | Code | Explanation |
|------|------|-------------|
| 3 | `from datetime import UTC, datetime` | UTC timezone and datetime for creating timestamps. |
| 4 | `from unittest.mock import patch` | Mocking utility to patch settings. |
| 6 | `import pytest` | Test framework. |
| 8 | `from backend.models.schemas import ChatMessage, SessionStatus, SourceInfo` | Pydantic models for messages, session status enum, and source metadata. |
| 9 | `from backend.services.session_manager import SessionManager` | The class under test. |
| 10 | `from config import Settings` | Configuration class. |

---

## Fixtures

### `session_manager`

```python
@pytest.fixture
def session_manager(tmp_path):
    settings = Settings(
        vectordb_path=str(tmp_path / "VectorDB"),
        logs_path=str(tmp_path / "logs"),
        tavily_api_key="test",
    )
    with patch("backend.services.session_manager.get_settings", return_value=settings):
        mgr = SessionManager()
        yield mgr
```

- Creates a `Settings` instance with temporary paths.
- Patches `get_settings` within the session_manager module so the `SessionManager` uses temp storage.
- Yields the manager instance; patch is reverted after the test.

**Purpose:** Provides an isolated `SessionManager` that writes to a temporary directory.

---

## Test Class: `TestCreateSession`

**Purpose:** Tests session creation functionality.

### `test_creates_session`

- Calls `create_session("Test Topic")`.
- Asserts returned object has correct topic, `ACTIVE` status, and 0 sources.

**What is tested:** Basic session creation returns correct initial state.

### `test_creates_directory_structure`

- Creates a session, retrieves its filesystem path.
- Asserts `metadata.json`, `chat_history.json`, `sources.json`, and `session_config.json` all exist.

**What is tested:** Filesystem scaffolding — all required metadata files are created.

### `test_unique_session_ids`

- Creates two sessions, asserts their IDs differ.

**What is tested:** Session ID uniqueness.

---

## Test Class: `TestListSessions`

### `test_empty_list`

- No sessions created → `list_sessions()` returns `[]`.

### `test_lists_created_sessions`

- Creates 2 sessions → list returns 2 items.

---

## Test Class: `TestGetSession`

### `test_returns_detail`

- Creates session, retrieves it by ID.
- Asserts topic matches and sources list is empty.

### `test_not_found`

- Queries non-existent ID → returns `None`.

---

## Test Class: `TestDeleteSession`

### `test_deletes_session`

- Creates then deletes a session.
- Asserts `delete_session` returns `True` and `get_session` returns `None` afterwards.

**What is tested:** Full deletion — data is removed.

### `test_delete_nonexistent`

- Deleting non-existent ID returns `False`.

---

## Test Class: `TestClearChat`

### `test_clears_messages`

- Creates session, adds a message, clears chat.
- Asserts history is empty after clear (session itself persists).

**What is tested:** Chat clearing removes messages but preserves the session.

### `test_clear_nonexistent`

- Clearing non-existent session returns `False`.

---

## Test Class: `TestChatHistory`

### `test_add_and_get_messages`

- Creates session, adds user message then assistant message.
- Retrieves history, asserts 2 messages in order with correct roles.

**What is tested:** Message persistence and ordering.

---

## Test Class: `TestSources`

### `test_add_source`

- Creates session, adds a `SourceInfo` object with URL, title, content type, timestamp, chunk count.
- Retrieves session detail, asserts source was stored with correct URL.

**What is tested:** Source metadata tracking per session.

---

## Test Class: `TestUpdateStatus`

### `test_update_status`

- Creates session (starts as `ACTIVE`), updates to `INDEXING`.
- Retrieves session, asserts status changed.

**What is tested:** Session status transitions.

---

## Design Notes

- **Isolation:** Each test gets a fresh `SessionManager` with its own temp directory via the fixture.
- **Real filesystem:** Tests exercise actual file I/O (not mocked), making them reliable integration-style unit tests.
- **Comprehensive CRUD:** All operations (create, read, update, delete) are covered with both happy path and error cases.
