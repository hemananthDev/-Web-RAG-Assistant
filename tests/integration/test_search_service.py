"""Integration tests for the search service."""

from unittest.mock import patch

import pytest

from backend.services.search_service import SearchService
from config import Settings


@pytest.fixture
def search_service(tmp_path):
    """Create a search service with mocked settings."""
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
    # Create session directory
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


class TestSearchService:
    """Integration tests for SearchService."""

    @pytest.mark.asyncio
    async def test_search_and_ingest_no_results(self, search_service: SearchService) -> None:
        """Should handle empty search results gracefully."""
        with patch.object(search_service, "_tavily_search", return_value=[]):
            result = await search_service.search_and_ingest("test query")
            assert result == []

    @pytest.mark.asyncio
    async def test_search_and_ingest_with_results(self, search_service: SearchService) -> None:
        """Should process search results and ingest content."""
        mock_results = [
            {"url": "https://example.com/page1", "title": "Page 1", "content": "Content 1"},
        ]

        mock_extract_result = {
            "url": "https://example.com/page1",
            "title": "Page 1",
            "content": "This is content about artificial intelligence and machine learning. " * 20,
            "content_type": "html",
            "discovered_urls": [],
        }

        with (
            patch.object(search_service, "_tavily_search", return_value=mock_results),
            patch.object(
                search_service,
                "_extract_single_url",
                return_value=mock_extract_result,
            ),
            patch(
                "backend.services.search_service.add_documents_to_store",
                return_value=5,
            ),
        ):
            result = await search_service.search_and_ingest("artificial intelligence")
            assert len(result) == 1
            assert result[0].url == "https://example.com/page1"

    @pytest.mark.asyncio
    async def test_duplicate_detection(self, search_service: SearchService) -> None:
        """Should skip duplicate content."""
        content = "Same content repeated"
        search_service._content_hashes.add(
            __import__("hashlib").sha256(content.encode()).hexdigest()
        )

        mock_results = [
            {"url": "https://example.com/dup", "title": "Dup", "content": content},
        ]

        mock_extract = {
            "url": "https://example.com/dup",
            "title": "Dup",
            "content": content,
            "content_type": "html",
            "discovered_urls": [],
        }

        with (
            patch.object(search_service, "_tavily_search", return_value=mock_results),
            patch.object(
                search_service,
                "_extract_single_url",
                return_value=mock_extract,
            ),
            patch(
                "backend.services.search_service.add_documents_to_store",
                return_value=0,
            ),
        ):
            result = await search_service.search_and_ingest("test")
            # Should skip the duplicate
            assert len(result) == 0

    def test_cleanup_removes_temp_dir(self, search_service: SearchService) -> None:
        """Cleanup should remove temporary PDF directory."""
        search_service._pdf_dir.mkdir(parents=True, exist_ok=True)
        (search_service._pdf_dir / "test.pdf").write_text("fake")
        search_service._cleanup()
        assert not search_service._pdf_dir.exists()
