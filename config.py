"""Centralized application configuration using pydantic-settings."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).parent.resolve()


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2:latest"
    embedding_model: str = "nomic-embed-text:latest"

    # Tavily
    tavily_api_key: str = ""

    # Search
    max_search_results: int = 5
    max_crawl_depth: int = 2
    max_recursive_pages: int = 10

    # Document Processing
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Retrieval
    retrieval_top_k: int = 5
    similarity_threshold: float = 0.7
    knowledge_gap_threshold: float = 0.6

    # LLM
    temperature: float = 0.7
    max_tokens: int = 2048
    streaming: bool = True

    # Features
    pdf_support: bool = True
    duplicate_detection: bool = True

    # Paths
    vectordb_path: str = "VectorDB"
    logs_path: str = "logs"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    @property
    def vectordb_dir(self) -> Path:
        """Absolute path to vector database directory."""
        return PROJECT_ROOT / self.vectordb_path

    @property
    def logs_dir(self) -> Path:
        """Absolute path to logs directory."""
        return PROJECT_ROOT / self.logs_path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Get cached application settings singleton."""
    return Settings()
