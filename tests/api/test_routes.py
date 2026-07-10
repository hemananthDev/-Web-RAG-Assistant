"""API tests for FastAPI endpoints."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.api.app import app
from config import Settings


@pytest.fixture
def api_client(tmp_path):
    """Create test client with patched settings."""
    settings = Settings(
        vectordb_path=str(tmp_path / "VectorDB"),
        logs_path=str(tmp_path / "logs"),
        tavily_api_key="test-key",
    )
    with patch("config.get_settings", return_value=settings):
        yield TestClient(app)


class TestHealthEndpoint:
    """Tests for /api/health endpoint."""

    def test_health_check(self, api_client: TestClient) -> None:
        """Health endpoint should return 200."""
        response = api_client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "ollama_connected" in data
        assert "vectordb_available" in data

    def test_health_version(self, api_client: TestClient) -> None:
        """Health should include version."""
        response = api_client.get("/api/health")
        data = response.json()
        assert data["version"] == "1.0.0"


class TestConfigEndpoint:
    """Tests for /api/config endpoint."""

    def test_get_config(self, api_client: TestClient) -> None:
        """Config endpoint should return settings."""
        response = api_client.get("/api/config")
        assert response.status_code == 200
        data = response.json()
        assert "llm_model" in data
        assert "chunk_size" in data
        assert "similarity_threshold" in data


class TestSessionEndpoints:
    """Tests for session CRUD endpoints."""

    def test_create_session(self, api_client: TestClient) -> None:
        """Should create a new session."""
        response = api_client.post("/api/sessions", json={"topic": "Test Topic"})
        assert response.status_code == 201
        data = response.json()
        assert data["topic"] == "Test Topic"
        assert data["status"] == "active"
        assert "session_id" in data

    def test_create_session_empty_topic(self, api_client: TestClient) -> None:
        """Should reject empty topic."""
        response = api_client.post("/api/sessions", json={"topic": ""})
        assert response.status_code == 422

    def test_list_sessions(self, api_client: TestClient) -> None:
        """Should list all sessions."""
        api_client.post("/api/sessions", json={"topic": "Topic 1"})
        api_client.post("/api/sessions", json={"topic": "Topic 2"})
        response = api_client.get("/api/sessions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2

    def test_get_session_detail(self, api_client: TestClient) -> None:
        """Should get session details."""
        create_resp = api_client.post("/api/sessions", json={"topic": "Detail"})
        session_id = create_resp.json()["session_id"]

        response = api_client.get(f"/api/sessions/{session_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["topic"] == "Detail"
        assert "sources" in data

    def test_get_session_not_found(self, api_client: TestClient) -> None:
        """Should return 404 for non-existent session."""
        response = api_client.get("/api/sessions/nonexistent")
        assert response.status_code == 404

    def test_delete_session(self, api_client: TestClient) -> None:
        """Should delete a session."""
        create_resp = api_client.post("/api/sessions", json={"topic": "Delete Me"})
        session_id = create_resp.json()["session_id"]

        response = api_client.delete(f"/api/sessions/{session_id}")
        assert response.status_code == 204

        # Verify deleted
        get_resp = api_client.get(f"/api/sessions/{session_id}")
        assert get_resp.status_code == 404

    def test_delete_session_not_found(self, api_client: TestClient) -> None:
        """Should return 404 for non-existent session."""
        response = api_client.delete("/api/sessions/nonexistent")
        assert response.status_code == 404

    def test_clear_chat(self, api_client: TestClient) -> None:
        """Should clear chat history."""
        create_resp = api_client.post("/api/sessions", json={"topic": "Chat Clear"})
        session_id = create_resp.json()["session_id"]

        response = api_client.post(f"/api/sessions/{session_id}/clear")
        assert response.status_code == 204

    def test_clear_chat_not_found(self, api_client: TestClient) -> None:
        """Should return 404 for non-existent session."""
        response = api_client.post("/api/sessions/nonexistent/clear")
        assert response.status_code == 404

    def test_get_chat_history(self, api_client: TestClient) -> None:
        """Should get empty chat history for new session."""
        create_resp = api_client.post("/api/sessions", json={"topic": "History"})
        session_id = create_resp.json()["session_id"]

        response = api_client.get(f"/api/sessions/{session_id}/history")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_chat_history_not_found(self, api_client: TestClient) -> None:
        """Should return 404 for non-existent session."""
        response = api_client.get("/api/sessions/nonexistent/history")
        assert response.status_code == 404
