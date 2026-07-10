# Documentation: `tests/conftest.py`

## File Purpose Summary

This file contains **shared pytest fixtures** used across the entire test suite. It provides reusable test infrastructure including temporary directories, mock application settings, and a FastAPI test client. These fixtures eliminate duplication and ensure consistent test environments.

---

## Imports

| Line | Code | Explanation |
|------|------|-------------|
| 1 | `"""Shared test fixtures."""` | Module docstring describing the file's purpose. |
| 3 | `from pathlib import Path` | Imports `Path` for cross-platform filesystem path manipulation. |
| 4 | `from unittest.mock import patch` | Imports `patch` to mock/replace functions during tests. |
| 6 | `import pytest` | Imports the pytest framework for defining fixtures and test utilities. |
| 7 | `from fastapi.testclient import TestClient` | Imports FastAPI's synchronous test client for making HTTP requests without a running server. |
| 9 | `from backend.api.app import app` | Imports the FastAPI application instance to be tested. |
| 10 | `from config import Settings` | Imports the Pydantic Settings class for typed configuration. |

---

## Fixtures Explained

### `temp_dir`

```python
@pytest.fixture
def temp_dir(tmp_path: Path) -> Path:
    """Provide a temporary directory for test data."""
    return tmp_path
```

- **`@pytest.fixture`** — Registers this function as a pytest fixture, making it injectable into test functions.
- **`tmp_path: Path`** — Uses pytest's built-in `tmp_path` fixture which provides a unique temporary directory per test.
- **`return tmp_path`** — Returns the temporary path. This is a convenience alias giving a semantically meaningful name to `tmp_path`.

**Purpose:** Provides an isolated filesystem directory for each test, automatically cleaned up after the test session.

---

### `test_settings`

```python
@pytest.fixture
def test_settings(temp_dir: Path) -> Settings:
    """Create test settings with temporary paths."""
    return Settings(
        vectordb_path=str(temp_dir / "VectorDB"),
        logs_path=str(temp_dir / "logs"),
        tavily_api_key="test-key",
        ollama_base_url="http://localhost:11434",
        llm_model="llama3.2:latest",
        embedding_model="nomic-embed-text:latest",
    )
```

- **Depends on `temp_dir`** — Gets a temporary directory for isolated storage.
- **`vectordb_path`** — Points vector database storage to a temp directory so tests don't affect production data.
- **`logs_path`** — Redirects logs to temp directory.
- **`tavily_api_key="test-key"`** — Provides a fake Tavily API key (no real API calls).
- **`ollama_base_url`** — Sets the Ollama LLM server URL (default local).
- **`llm_model` / `embedding_model`** — Configures model names.

**Purpose:** Creates a fully configured `Settings` object using temporary paths, preventing tests from writing to real application directories.

---

### `mock_settings`

```python
@pytest.fixture
def mock_settings(test_settings: Settings):
    """Patch get_settings to return test settings."""
    with patch("config.get_settings", return_value=test_settings):
        yield test_settings
```

- **`with patch(...)`** — Replaces the `get_settings()` function so any code calling it receives test settings.
- **`yield test_settings`** — Yields the settings to the test. The patch is active during the test and automatically reverted after.

**Purpose:** Ensures application code calling `get_settings()` during a test receives mocked test configuration.

---

### `client`

```python
@pytest.fixture
def client() -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)
```

- **`TestClient(app)`** — Wraps the application in a synchronous test client that can make HTTP requests without starting a real server.

**Purpose:** Provides an HTTP client for testing API endpoints. Does NOT mock settings — tests using it need their own patches.

---

## Design Notes

- **Isolation:** Each test gets its own temporary directory via `tmp_path`.
- **Layered fixtures:** `temp_dir` → `test_settings` → `mock_settings` creates a clean dependency chain.
- **Yield vs return:** `mock_settings` uses `yield` for cleanup (un-patching); others use `return`.
