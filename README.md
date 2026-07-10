# 🧠 Web RAG Assistant

An intelligent web knowledge assistant that creates topic-based knowledge sessions, automatically searches the web, crawls pages, extracts content, builds vector databases, and answers questions using Retrieval-Augmented Generation (RAG).

## Features

- **Automatic Knowledge Building** — Search, crawl, extract, chunk, embed, and store documents automatically
- **Agentic RAG Pipeline** — LangGraph-orchestrated workflow with knowledge gap detection and auto-enrichment
- **Streaming Responses** — Real-time streaming answers with status updates
- **PDF Processing** — Automatic PDF detection, download, parsing, and ingestion
- **Duplicate Detection** — Content hash-based deduplication prevents redundant embeddings
- **Session Management** — Create, manage, and delete independent topic knowledge bases
- **Source Citations** — Every answer includes cited sources
- **Knowledge Gap Detection** — Dual method (similarity threshold + LLM evaluation) automatically enriches knowledge when needed

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | FastAPI |
| Frontend | React (Vite) |
| LLM | Ollama (llama3.2:latest) |
| Embeddings | Ollama (nomic-embed-text:latest) |
| Vector DB | ChromaDB |
| RAG Framework | LangChain + LangGraph |
| Web Search | Tavily |
| Package Manager | UV |

## Quick Start

### Prerequisites

1. **Python 3.11+**
2. **Node.js 18+** (for frontend development)
3. **Ollama** running locally with models pulled:
   ```bash
   ollama pull llama3.2:latest
   ollama pull nomic-embed-text:latest
   ```
4. **Tavily API Key** — Get one at [tavily.com](https://tavily.com)

### Installation

```bash
# Install UV (if not already installed)
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Install dependencies (including dev tools)
uv sync --extra dev

# Copy and configure environment
cp .env.example .env
# Edit .env with your Tavily API key
```

### Running

```bash
# Start the full application (backend + frontend)
python run.py

# Backend only
python run.py --backend-only

# Custom port
python run.py --port 9000

# Frontend only
python run.py --frontend-only
```

The backend runs at `http://localhost:8000` and the frontend at `http://localhost:5173` (Vite default).

> **Windows note:** `run.py` automatically uses `.venv\Scripts\python.exe` for the backend and `npm.cmd` for the frontend, so no manual venv activation is needed.

## Project Structure

```
├── run.py                  # Single entry point
├── config.py               # Centralized pydantic-settings configuration
├── pyproject.toml          # UV project definition
├── .env.example            # Environment template
├── backend/
│   ├── api/                # FastAPI routes and app
│   │   ├── app.py          # FastAPI application factory
│   │   └── routes.py       # API endpoint definitions
│   ├── rag/                # RAG pipeline
│   │   ├── graph.py        # LangGraph workflow
│   │   ├── nodes.py        # Graph node implementations
│   │   ├── chains.py       # LangChain chains
│   │   ├── retriever.py    # ChromaDB retriever
│   │   └── gap_detector.py # Knowledge gap detection
│   ├── services/           # Business logic
│   │   ├── search_service.py    # Tavily search + crawl + ingest
│   │   └── session_manager.py   # Session CRUD
│   ├── models/
│   │   └── schemas.py      # Pydantic models
│   └── utils/
│       ├── logging.py      # Structured logging
│       ├── hashing.py      # Content deduplication
│       └── helpers.py      # General utilities
├── frontend/               # React application
│   └── src/
│       ├── pages/          # Page components
│       ├── components/     # Shared components
│       └── services/       # API client
├── tests/                  # Comprehensive test suite
├── docs/                   # Extended documentation
├── VectorDB/               # ChromaDB session storage
└── logs/                   # Application logs
```

## API Documentation

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/status` | System status |
| GET | `/api/config` | Current configuration |
| POST | `/api/sessions` | Create session |
| GET | `/api/sessions` | List sessions |
| GET | `/api/sessions/{id}` | Session detail |
| DELETE | `/api/sessions/{id}` | Delete session |
| POST | `/api/sessions/{id}/clear` | Clear chat |
| GET | `/api/sessions/{id}/history` | Chat history |
| POST | `/api/sessions/{id}/ask` | Ask question |
| POST | `/api/sessions/{id}/ask/stream` | Ask with streaming |

### Interactive Docs

When the backend is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Configuration

All settings are configurable via `.env` file or environment variables. See `.env.example` for the full list.

Key settings:
- `TAVILY_API_KEY` — Required for web search
- `OLLAMA_BASE_URL` — Ollama server URL (default: http://localhost:11434)
- `CHUNK_SIZE` / `CHUNK_OVERLAP` — Document chunking parameters
- `SIMILARITY_THRESHOLD` — Knowledge gap detection threshold
- `MAX_SEARCH_RESULTS` — Number of Tavily search results

## Development

### Running Tests

```bash
# All tests
uv run pytest

# With coverage
uv run pytest --cov=backend

# Specific category
uv run pytest tests/unit/
uv run pytest tests/api/
uv run pytest tests/integration/
```

### Linting & Formatting

```bash
uv run ruff check .
uv run ruff format .
```

### Type Checking

```bash
uv run mypy backend/ config.py
```

## Architecture

The RAG pipeline follows an agentic workflow:

```
Question → Retrieve → Evaluate Context
                         │
                    ┌────┴────┐
                    │         │
               Sufficient  Knowledge Gap
                    │         │
                    ▼         ▼
              Generate    Search Web
               Answer        │
                    │    Extract Content
                    │         │
                    │    Embed & Store
                    │         │
                    │    Retrieve Again
                    │         │
                    └─────────┘
                         │
                    Generate Answer
```

## License

MIT
