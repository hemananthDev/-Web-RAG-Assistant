# Configuration Guide

All configuration is managed through environment variables and the `.env` file. The application uses `pydantic-settings` for type-safe, validated configuration.

## Configuration File

The main configuration is in `config.py` using `pydantic-settings.BaseSettings`. It reads from:
1. Environment variables (highest priority)
2. `.env` file
3. Default values (lowest priority)

## Settings Reference

### Ollama Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `LLM_MODEL` | `llama3.2:latest` | Model for text generation |
| `EMBEDDING_MODEL` | `nomic-embed-text:latest` | Model for embeddings |

### Tavily Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `TAVILY_API_KEY` | *(required)* | Tavily API key for web search |

### Search Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `MAX_SEARCH_RESULTS` | `5` | Number of results from Tavily Search |
| `MAX_CRAWL_DEPTH` | `2` | Maximum recursive crawl depth |
| `MAX_RECURSIVE_PAGES` | `10` | Maximum pages to crawl per search |

### Document Processing

| Variable | Default | Description |
|----------|---------|-------------|
| `CHUNK_SIZE` | `1000` | Characters per text chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between consecutive chunks |

### Retrieval Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `RETRIEVAL_TOP_K` | `5` | Number of chunks to retrieve |
| `SIMILARITY_THRESHOLD` | `0.7` | Minimum similarity for relevant results |
| `KNOWLEDGE_GAP_THRESHOLD` | `0.6` | Threshold for gap detection |

### LLM Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `TEMPERATURE` | `0.7` | Generation temperature (0.0–1.0) |
| `MAX_TOKENS` | `2048` | Maximum tokens in generated response |
| `STREAMING` | `true` | Enable streaming responses |

### Feature Flags

| Variable | Default | Description |
|----------|---------|-------------|
| `PDF_SUPPORT` | `true` | Enable PDF download and parsing |
| `DUPLICATE_DETECTION` | `true` | Enable content hash deduplication |

### Paths

| Variable | Default | Description |
|----------|---------|-------------|
| `VECTORDB_PATH` | `VectorDB` | Directory for ChromaDB storage |
| `LOGS_PATH` | `logs` | Directory for log files |

### Server

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `8000` | Server port |

## Tuning Recommendations

### For Better Search Results
- Increase `MAX_SEARCH_RESULTS` (5–10)
- Increase `MAX_RECURSIVE_PAGES` (10–20)
- Set `MAX_CRAWL_DEPTH` to 2–3

### For Better Answer Quality
- Lower `TEMPERATURE` for factual topics (0.1–0.3)
- Increase `RETRIEVAL_TOP_K` (5–10) for broader context
- Lower `SIMILARITY_THRESHOLD` (0.5–0.6) to include more context

### For Better Chunk Quality
- `CHUNK_SIZE`: 500–1500 (smaller = more precise, larger = more context)
- `CHUNK_OVERLAP`: 10–20% of chunk size

### For Faster Responses
- Decrease `MAX_SEARCH_RESULTS` and `MAX_RECURSIVE_PAGES`
- Use a smaller/faster Ollama model
- Reduce `RETRIEVAL_TOP_K`
