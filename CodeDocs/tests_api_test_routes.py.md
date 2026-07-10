# Documentation: `tests/api/test_routes.py`

## File Purpose Summary

This file contains **API integration tests for the FastAPI endpoints** defined in `backend/api/routes.py`. It tests all REST API endpoints including health checks, configuration retrieval, and full session CRUD operations (create, list, get, delete, clear chat, get history). Tests use FastAPI's `TestClient` to make real HTTP requests against the application without a running server.

---

## Imports

| Line | Code | Explanation |
|------|------|-------------|
| 3 | `from unittest.mock import patch` | For mocking settings. |
| 5 | `import pytest` | Test framework. |
| 6 | `from fastapi.testclient import TestClient` | Synchronous HTTP test client. |
| 8 | `from backend.api.app import app` | The FastAPI application instance. |
| 9 | `from config import Settings` | Configuration class. |

---

## Fixtures

### `api_client`

```python
@pytest.fixture
def api_client(tmp_path):
    settings = Settings(
        vectordb_path=str(tmp_path / "VectorDB"),
        logs_path=str(tmp_path / "logs"),
        tavily_api_key="test-key",
    )
    with patch("config.get_settings", return_value=settings):
        yield TestClient(app)
```

- Creates test settings pointing to a temporary directory.
- Patches `get_settings` globally so all application code uses test config.
- Yields a `TestClient` — HTTP requests go through the full FastAPI stack.

**Purpose:** Provides an isolated API client where each test has its own storage.

---

## Test Class: `TestHealthEndpoint`

**Purpose:** Tests the `/api/health` endpoint which reports system health.

### `test_health_check`

- `GET /api/health` → asserts status 200.
- Response contains `"status": "healthy"`, plus `ollama_connected` and `vectordb_available` fields.

**What is tested:** Health endpoint returns correct structure and status.

### `test_health_version`

- Asserts response includes `"version": "1.0.0"`.

**What is tested:** Version reporting in health check.

---

## Test Class: `TestConfigEndpoint`

**Purpose:** Tests the `/api/config` endpoint which exposes current configuration.

### `test_get_config`

- `GET /api/config` → asserts status 200.
- Response contains `llm_model`, `chunk_size`, `similarity_threshold` fields.

**What is tested:** Configuration endpoint exposes expected settings.

---

## Test Class: `TestSessionEndpoints`

**Purpose:** Tests all session CRUD endpoints.

### `test_create_session`

- `POST /api/sessions` with `{"topic": "Test Topic"}` → status 201.
- Response has `topic`, `status == "active"`, and `session_id`.

**What is tested:** Session creation via API.

### `test_create_session_empty_topic`

- `POST /api/sessions` with `{"topic": ""}` → status 422 (validation error).

**What is tested:** Input validation rejects empty topics.

### `test_list_sessions`

- Creates 2 sessions, then `GET /api/sessions` → status 200.
- Response list has ≥ 2 items.

**What is tested:** Session listing returns all created sessions.

### `test_get_session_detail`

- Creates session, then `GET /api/sessions/{id}` → status 200.
- Response has correct topic and includes `sources` field.

**What is tested:** Single session retrieval by ID.

### `test_get_session_not_found`

- `GET /api/sessions/nonexistent` → status 404.

**What is tested:** Proper 404 for missing sessions.

### `test_delete_session`

- Creates session, then `DELETE /api/sessions/{id}` → status 204.
- Subsequent GET returns 404 (confirms deletion).

**What is tested:** Session deletion and verification it's gone.

### `test_delete_session_not_found`

- `DELETE /api/sessions/nonexistent` → status 404.

**What is tested:** Proper 404 when deleting non-existent session.

### `test_clear_chat`

- Creates session, then `POST /api/sessions/{id}/clear` → status 204.

**What is tested:** Chat clearing endpoint returns success.

### `test_clear_chat_not_found`

- `POST /api/sessions/nonexistent/clear` → status 404.

**What is tested:** Proper 404 for clearing non-existent session.

### `test_get_chat_history`

- Creates session, then `GET /api/sessions/{id}/history` → status 200.
- Response is empty list (new session has no messages).

**What is tested:** Chat history retrieval for new session.

### `test_get_chat_history_not_found`

- `GET /api/sessions/nonexistent/history` → status 404.

**What is tested:** Proper 404 for history of non-existent session.

---

## Design Notes

- **Full stack tests:** These exercise the complete HTTP → routing → service → filesystem path.
- **Status code focus:** Every test verifies the correct HTTP status code, ensuring proper REST semantics.
- **Error handling:** Every endpoint has a "not found" test, ensuring 404s are returned consistently.
- **No mocking of services:** Only settings are mocked — the actual `SessionManager` runs against the filesystem, making these closer to integration tests.
