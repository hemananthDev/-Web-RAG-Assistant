# Development Guide

## Development Setup

```bash
# Install all dependencies including dev tools
uv sync --extra dev

# Activate virtual environment (optional — uv run and python run.py handle this automatically)
# Linux/macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Windows (CMD)
.venv\Scripts\activate.bat
```

## Code Quality Tools

### Ruff (Linting & Formatting)

```bash
# Check for issues
uv run ruff check .

# Auto-fix issues
uv run ruff check --fix .

# Format code
uv run ruff format .
```

### MyPy (Type Checking)

```bash
uv run mypy backend/ config.py
```

### Pytest (Testing)

```bash
# All tests
uv run pytest

# With coverage
uv run pytest --cov=backend --cov-report=term-missing

# Specific test file
uv run pytest tests/unit/test_hashing.py

# Verbose output
uv run pytest -v
```

## Project Conventions

### Code Style

- **Type hints** on all function signatures
- **Docstrings** on all public functions (Google style)
- **Line length**: 100 characters
- **Imports**: sorted by ruff (isort rules)

### Module Organization

- `backend/api/` — HTTP layer only (no business logic)
- `backend/rag/` — RAG pipeline components
- `backend/services/` — Business logic and external integrations
- `backend/models/` — Shared data models
- `backend/utils/` — Pure utility functions

### Error Handling

- Use specific exception types
- Log errors before raising
- Return meaningful HTTP error responses
- Never crash on single-page extraction failures

### Testing

- Unit tests: no external dependencies, mocked I/O
- Integration tests: may use file system, mocked external APIs
- API tests: use FastAPI TestClient with mocked settings

## Adding a New Feature

### Example: Adding a new search provider

1. Create implementation in `backend/services/`:
   ```python
   # backend/services/alternative_search.py
   class AlternativeSearchService:
       async def search(self, query: str) -> list[dict]: ...
   ```

2. Add configuration to `config.py`:
   ```python
   search_provider: str = "tavily"  # or "alternative"
   ```

3. Update `search_service.py` to use the new provider

4. Add tests in `tests/`

5. Run verification:
   ```bash
   uv run ruff check .
   uv run pytest
   ```

## Architecture Decisions

Key design decisions are documented in `docs/architecture.md`. When making changes:
- Keep nodes in `backend/rag/nodes.py` small and focused
- New LangChain chains go in `backend/rag/chains.py`
- Configuration additions go in `config.py` with `.env.example` updated
- All file I/O stays within the project directory
