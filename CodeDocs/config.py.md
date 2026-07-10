# config.py — Line-by-Line Documentation

## Purpose
Centralized configuration management for the entire application using `pydantic-settings`. Reads from environment variables and `.env` file with type validation and defaults.

---

## Line-by-Line Explanation

```python
"""Centralized application configuration using pydantic-settings."""
```
- **Line 1**: Module docstring describing the file's purpose.

```python
from functools import lru_cache
from pathlib import Path
```
- **Line 3**: Imports `lru_cache` — a decorator that caches function results so Settings is only loaded once (singleton pattern).
- **Line 4**: Imports `Path` — provides OS-independent filesystem path manipulation.

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
```
- **Line 6**: Imports from the `pydantic-settings` library:
  - `BaseSettings` — base class that automatically reads environment variables and `.env` files.
  - `SettingsConfigDict` — typed configuration for how settings are loaded.

```python
PROJECT_ROOT = Path(__file__).parent.resolve()
```
- **Line 8**: Determines the absolute path of the project root directory.
  - `__file__` is the path to this config.py file.
  - `.parent` gets the directory containing it.
  - `.resolve()` converts to an absolute path, resolving any symlinks.

```python
class Settings(BaseSettings):
```
- **Line 11**: Defines the `Settings` class inheriting from `BaseSettings`. This class represents all configurable values in the application.

```python
    """Application settings loaded from environment variables and .env file."""
```
- **Line 12**: Class docstring.

```python
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
```
- **Lines 14-18**: Configures how pydantic-settings loads values:
  - `env_file`: Path to the `.env` file to read from.
  - `env_file_encoding`: Character encoding for the `.env` file.
  - `case_sensitive=False`: Environment variable names are matched case-insensitively (e.g., `TAVILY_API_KEY` matches `tavily_api_key`).

```python
    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2:latest"
    embedding_model: str = "nomic-embed-text:latest"
```
- **Lines 20-23**: Ollama LLM server settings:
  - `ollama_base_url`: URL where the Ollama server is running (default: localhost:11434).
  - `llm_model`: The language model to use for text generation.
  - `embedding_model`: The model used to create vector embeddings from text.

```python
    # Tavily
    tavily_api_key: str = ""
```
- **Lines 25-26**: Tavily web search API key. Empty by default — must be set in `.env`.

```python
    # Search
    max_search_results: int = 5
    max_crawl_depth: int = 2
    max_recursive_pages: int = 10
```
- **Lines 28-31**: Web search behavior:
  - `max_search_results`: How many results to get from Tavily Search API.
  - `max_crawl_depth`: How many levels deep to recursively crawl linked pages.
  - `max_recursive_pages`: Maximum total pages to crawl per search operation.

```python
    # Document Processing
    chunk_size: int = 1000
    chunk_overlap: int = 200
```
- **Lines 33-35**: Text chunking parameters for `RecursiveCharacterTextSplitter`:
  - `chunk_size`: Maximum characters per text chunk (1000 chars ≈ 200 words).
  - `chunk_overlap`: Characters of overlap between consecutive chunks to maintain context continuity.

```python
    # Retrieval
    retrieval_top_k: int = 5
    similarity_threshold: float = 0.7
    knowledge_gap_threshold: float = 0.6
```
- **Lines 37-40**: Vector retrieval settings:
  - `retrieval_top_k`: Number of most-similar chunks to retrieve from ChromaDB.
  - `similarity_threshold`: Minimum relevance score (0.0-1.0) for a chunk to be considered relevant. Below this triggers knowledge gap detection.
  - `knowledge_gap_threshold`: Secondary threshold for the gap detection system.

```python
    # LLM
    temperature: float = 0.7
    max_tokens: int = 2048
    streaming: bool = True
```
- **Lines 42-45**: LLM generation parameters:
  - `temperature`: Controls randomness (0.0=deterministic, 1.0=creative).
  - `max_tokens`: Maximum length of generated response.
  - `streaming`: Whether to stream tokens as they're generated.

```python
    # Features
    pdf_support: bool = True
    duplicate_detection: bool = True
```
- **Lines 47-49**: Feature flags:
  - `pdf_support`: Enable/disable PDF download and parsing.
  - `duplicate_detection`: Enable/disable content hash deduplication.

```python
    # Paths
    vectordb_path: str = "VectorDB"
    logs_path: str = "logs"
```
- **Lines 51-53**: Relative paths for data storage (relative to project root):
  - `vectordb_path`: Directory for ChromaDB session databases.
  - `logs_path`: Directory for log files.

```python
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
```
- **Lines 55-57**: Server binding configuration:
  - `host`: `0.0.0.0` means listen on all network interfaces.
  - `port`: HTTP port for the FastAPI backend.

```python
    @property
    def vectordb_dir(self) -> Path:
        """Absolute path to vector database directory."""
        return PROJECT_ROOT / self.vectordb_path
```
- **Lines 59-62**: Property that converts the relative `vectordb_path` string into an absolute `Path` object by joining with `PROJECT_ROOT`.

```python
    @property
    def logs_dir(self) -> Path:
        """Absolute path to logs directory."""
        return PROJECT_ROOT / self.logs_path
```
- **Lines 64-67**: Same pattern — converts relative `logs_path` to absolute `Path`.

```python
@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Get cached application settings singleton."""
    return Settings()
```
- **Lines 70-73**: Factory function to get the Settings instance:
  - `@lru_cache(maxsize=1)`: Caches the result — `Settings()` is only constructed once, no matter how many times `get_settings()` is called. This implements the singleton pattern.
  - Returns a `Settings` instance which automatically reads from env vars and `.env` on first creation.

---

## Usage
```python
from config import get_settings

settings = get_settings()
print(settings.llm_model)  # "llama3.2:latest"
print(settings.vectordb_dir)  # /absolute/path/to/VectorDB
```
