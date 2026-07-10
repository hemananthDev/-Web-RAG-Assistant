"""Shared test fixtures."""

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.api.app import app
from config import Settings


@pytest.fixture
def temp_dir(tmp_path: Path) -> Path:
    """Provide a temporary directory for test data."""
    return tmp_path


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


@pytest.fixture
def mock_settings(test_settings: Settings):
    """Patch get_settings to return test settings."""
    with patch("config.get_settings", return_value=test_settings):
        yield test_settings


@pytest.fixture
def client() -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)
