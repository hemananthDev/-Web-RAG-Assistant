"""Unit tests for session manager."""

from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from backend.models.schemas import ChatMessage, SessionStatus, SourceInfo
from backend.services.session_manager import SessionManager
from config import Settings


@pytest.fixture
def session_manager(tmp_path):
    """Create a session manager with temporary storage."""
    settings = Settings(
        vectordb_path=str(tmp_path / "VectorDB"),
        logs_path=str(tmp_path / "logs"),
        tavily_api_key="test",
    )
    with patch("backend.services.session_manager.get_settings", return_value=settings):
        mgr = SessionManager()
        yield mgr


class TestCreateSession:
    """Tests for session creation."""

    def test_creates_session(self, session_manager: SessionManager) -> None:
        """Should create a session and return SessionInfo."""
        result = session_manager.create_session("Test Topic")
        assert result.topic == "Test Topic"
        assert result.status == SessionStatus.ACTIVE
        assert result.source_count == 0

    def test_creates_directory_structure(self, session_manager: SessionManager) -> None:
        """Session directory should contain metadata files."""
        result = session_manager.create_session("Test")
        path = session_manager.get_session_path(result.session_id)
        assert path is not None
        assert (path / "metadata.json").exists()
        assert (path / "chat_history.json").exists()
        assert (path / "sources.json").exists()
        assert (path / "session_config.json").exists()

    def test_unique_session_ids(self, session_manager: SessionManager) -> None:
        """Multiple sessions should have unique IDs."""
        s1 = session_manager.create_session("Topic A")
        s2 = session_manager.create_session("Topic B")
        assert s1.session_id != s2.session_id


class TestListSessions:
    """Tests for session listing."""

    def test_empty_list(self, session_manager: SessionManager) -> None:
        """Should return empty list when no sessions exist."""
        result = session_manager.list_sessions()
        assert result == []

    def test_lists_created_sessions(self, session_manager: SessionManager) -> None:
        """Should list all created sessions."""
        session_manager.create_session("Topic 1")
        session_manager.create_session("Topic 2")
        result = session_manager.list_sessions()
        assert len(result) == 2


class TestGetSession:
    """Tests for getting session details."""

    def test_returns_detail(self, session_manager: SessionManager) -> None:
        """Should return full session detail."""
        created = session_manager.create_session("Detail Topic")
        detail = session_manager.get_session(created.session_id)
        assert detail is not None
        assert detail.topic == "Detail Topic"
        assert detail.sources == []

    def test_not_found(self, session_manager: SessionManager) -> None:
        """Should return None for non-existent session."""
        result = session_manager.get_session("nonexistent_session_id")
        assert result is None


class TestDeleteSession:
    """Tests for session deletion."""

    def test_deletes_session(self, session_manager: SessionManager) -> None:
        """Should delete session and all data."""
        created = session_manager.create_session("Delete Me")
        result = session_manager.delete_session(created.session_id)
        assert result is True
        assert session_manager.get_session(created.session_id) is None

    def test_delete_nonexistent(self, session_manager: SessionManager) -> None:
        """Should return False for non-existent session."""
        result = session_manager.delete_session("fake_id")
        assert result is False


class TestClearChat:
    """Tests for clearing chat history."""

    def test_clears_messages(self, session_manager: SessionManager) -> None:
        """Should clear messages but keep session."""
        created = session_manager.create_session("Chat Topic")
        msg = ChatMessage(role="user", content="Hello", timestamp=datetime.now(UTC))
        session_manager.add_message(created.session_id, msg)
        session_manager.clear_chat(created.session_id)
        history = session_manager.get_chat_history(created.session_id)
        assert len(history) == 0

    def test_clear_nonexistent(self, session_manager: SessionManager) -> None:
        """Should return False for non-existent session."""
        result = session_manager.clear_chat("fake_id")
        assert result is False


class TestChatHistory:
    """Tests for chat history management."""

    def test_add_and_get_messages(self, session_manager: SessionManager) -> None:
        """Should add and retrieve messages in order."""
        created = session_manager.create_session("Chat")
        m1 = ChatMessage(role="user", content="Q1", timestamp=datetime.now(UTC))
        m2 = ChatMessage(role="assistant", content="A1", timestamp=datetime.now(UTC))
        session_manager.add_message(created.session_id, m1)
        session_manager.add_message(created.session_id, m2)
        history = session_manager.get_chat_history(created.session_id)
        assert len(history) == 2
        assert history[0].role == "user"
        assert history[1].role == "assistant"


class TestSources:
    """Tests for source management."""

    def test_add_source(self, session_manager: SessionManager) -> None:
        """Should add source to session."""
        created = session_manager.create_session("Sources")
        source = SourceInfo(
            url="https://example.com",
            title="Example",
            content_type="html",
            timestamp=datetime.now(UTC),
            chunk_count=5,
        )
        session_manager.add_source(created.session_id, source)
        detail = session_manager.get_session(created.session_id)
        assert detail is not None
        assert len(detail.sources) == 1
        assert detail.sources[0].url == "https://example.com"


class TestUpdateStatus:
    """Tests for status updates."""

    def test_update_status(self, session_manager: SessionManager) -> None:
        """Should update session status."""
        created = session_manager.create_session("Status Test")
        session_manager.update_status(created.session_id, SessionStatus.INDEXING)
        detail = session_manager.get_session(created.session_id)
        assert detail is not None
        assert detail.status == SessionStatus.INDEXING
