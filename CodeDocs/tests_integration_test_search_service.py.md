# Documentation: `tests/integration/test_search_service.py`

## File Purpose Summary

This file contains **integration tests for the `SearchService`** in `backend/services/search_service.py`. The `SearchService` orchestrates the full search-and-ingest pipeline: searching the web via Tavily, extracting page content, chunking text, embedding it, and storing it in ChromaDB. These tests verify the pipeline's behavior with mocked external services (Tavily API, embedding store) while exercising real internal logic like deduplication and cleanup.

---

## Imports

| Line | Code | Explanation |
|------|------|-------------|
| 3 | `from unittest.mock import patch` | For mocking external dependencies. |
| 5 | `import pytest` | Test framework. |
| 7 | `from backend.services.search_service import SearchService` | The class under test. |
| 8 | `from config import Settings` | Configuration class. |

---

## Fixtures

### `search_service`

```python
@pytest.fixture
def search_service(tmp_path):
    settings = Settings(
        vectordb_path=str(tmp_path / "VectorDB"),
        logs_path=str(tmp_path / "logs"),
        tavily_api_key="test-key",
        max_search_results=3,
        max_crawl_depth=1,
        max_recursive_pages=5,
        chunk_size=500,
        chunk_overlap=50,
    )
    session_dir = tmp_path / "VectorDB" / "test_session"
    session_dir.mkdir(parents=True)
    metadata = (
        '{"session_id":"test_session","topic":"Test",'
        '"created_at":"2024-01-01T00:00:00",'
        '"last_updated":"2024-01-01T00:00:00","status":"active"}'
    )
    (session_dir / "metadata.json").write_text(metadata)
    (session_dir / "sources.json").write_text("[]")
    (session_dir / "chat_history.json").write_text("[]")
    (session_dir / "session_config.json").write_text("{}")

    with patch("backend.services.search_service.get_settings", return_value=settings):
        with patch("backend.services.session_manager.get_settings", return_value=settings):
            yield SearchService("test_session")
```

**Detailed breakdown:**

- **Settings:** Configures search parameters (3 results max, depth 1, chunk size 500 with 50 overlap).
- **Session directory setup:** Manually creates the session directory and all required JSON files (`metadata.json`, `sources.json`, `chat_history.json`, `session_config.json`) — simulating an existing session.
- **Dual patching:** Patches `get_settings` in both the search service and session manager modules since `SearchService` uses `SessionManager` internally.
- **Yields:** A `SearchService` instance bound to `"test_session"`.

**Purpose:** Provides a fully configured `SearchService` with a pre-existing session, isolated in a temp directory.

---

## Test Class: `TestSearchService`

### `test_search_and_ingest_no_results`

```python
@pytest.mark.asyncio
async def test_search_and_ingest_no_results(self, search_service):
    with patch.object(search_service, "_tavily_search", return_value=[]):
        result = await search_service.search_and_ingest("test query")
        assert result == []
```

- Mocks Tavily search to return empty results.
- Calls `search_and_ingest` and asserts empty list returned.

**What is tested:** Graceful handling of no search results — no crashes, no side effects.

---

### `test_search_and_ingest_with_results`

```python
@pytest.mark.asyncio
async def test_search_and_ingest_with_results(self, search_service):
    mock_results = [
        {"url": "https://example.com/page1", "title": "Page 1", "content": "Content 1"},
    ]
    mock_extract_result = {
        "url": "https://example.com/page1",
        "title": "Page 1",
        "content": "This is content about artificial intelligence..." * 20,
        "content_type": "html",
        "discovered_urls": [],
    }
    with (
        patch.object(search_service, "_tavily_search", return_value=mock_results),
        patch.object(search_service, "_extract_single_url", return_value=mock_extract_result),
        patch("backend.services.search_service.add_documents_to_store", return_value=5),
    ):
        result = await search_service.search_and_ingest("artificial intelligence")
        assert len(result) == 1
        assert result[0].url == "https://example.com/page1"
```

- Mocks the full pipeline: Tavily returns 1 result, extraction returns content, document store accepts 5 chunks.
- Asserts 1 source info object is returned with the correct URL.

**What is tested:** Happy path — full search → extract → ingest pipeline produces correct output.

---

### `test_duplicate_detection`

```python
@pytest.mark.asyncio
async def test_duplicate_detection(self, search_service):
    content = "Same content repeated"
    search_service._content_hashes.add(
        __import__("hashlib").sha256(content.encode()).hexdigest()
    )
    mock_results = [{"url": "https://example.com/dup", "title": "Dup", "content": content}]
    mock_extract = {
        "url": "https://example.com/dup",
        "title": "Dup",
        "content": content,
        "content_type": "html",
        "discovered_urls": [],
    }
    with (
        patch.object(search_service, "_tavily_search", return_value=mock_results),
        patch.object(search_service, "_extract_single_url", return_value=mock_extract),
        patch("backend.services.search_service.add_documents_to_store", return_value=0),
    ):
        result = await search_service.search_and_ingest("test")
        assert len(result) == 0
```

- Pre-populates `_content_hashes` with the hash of `"Same content repeated"`.
- Simulates search returning content that matches the existing hash.
- Asserts the duplicate is skipped — 0 sources returned.

**What is tested:** Content deduplication — previously seen content is not re-ingested into the vector store.

---

### `test_cleanup_removes_temp_dir`

```python
def test_cleanup_removes_temp_dir(self, search_service):
    search_service._pdf_dir.mkdir(parents=True, exist_ok=True)
    (search_service._pdf_dir / "test.pdf").write_text("fake")
    search_service._cleanup()
    assert not search_service._pdf_dir.exists()
```

- Creates the PDF temp directory and a fake PDF file.
- Calls `_cleanup()`.
- Asserts the directory no longer exists.

**What is tested:** Resource cleanup — temporary PDF downloads are properly removed after processing.

---

## Design Notes

- **Async tests:** All search/ingest tests use `@pytest.mark.asyncio` since `SearchService` methods are async.
- **Layer mocking:** External services (Tavily API, vector store) are mocked while internal logic (deduplication, pipeline flow) runs for real.
- **Pre-populated state:** The fixture manually creates session files, simulating a realistic starting state without needing the full `SessionManager` creation flow.
- **Cleanup test is sync:** `_cleanup()` is a synchronous filesystem operation, tested without async.
