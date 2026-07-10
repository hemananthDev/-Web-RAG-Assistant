# Setup Guide

## Prerequisites

### Python 3.11+

```bash
python3 --version
```

### Node.js 18+ (for frontend)

```bash
node --version
npm --version
```

### Ollama

Install Ollama from [ollama.ai](https://ollama.ai) and start the service:

```bash
# Install (Linux)
curl -fsSL https://ollama.ai/install.sh | sh

# Pull required models
ollama pull llama3.2:latest
ollama pull nomic-embed-text:latest

# Verify
ollama list
```

### Tavily API Key

1. Go to [tavily.com](https://tavily.com)
2. Sign up for a free account
3. Copy your API key

## Installation

### 1. Install UV

```bash
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Install Dependencies

```bash
# Clone or navigate to project
cd web-rag-assistant

# Install all dependencies (including dev)
uv sync --extra dev
```

### 3. Configure Environment

```bash
# Linux/macOS
cp .env.example .env

# Windows
copy .env.example .env
```

Edit `.env` and set at minimum:
```
TAVILY_API_KEY=tvly-your-actual-key-here
```

### 4. Frontend Setup (Optional)

`run.py` handles this automatically on first launch. To install manually:

```bash
cd frontend
npm install
cd ..
```

## Running

### Full Application

```bash
python run.py
```

This starts:
- Backend at `http://localhost:8000`
- Frontend at `http://localhost:5173` (Vite default)

> **Windows note:** `run.py` auto-resolves `.venv\Scripts\python.exe` for the backend and uses `npm.cmd` for the frontend. You do **not** need to manually activate the venv before running `python run.py`.

### Backend Only

```bash
python run.py --backend-only
```

### Custom Host/Port

```bash
python run.py --host 127.0.0.1 --port 9000
```

### Frontend Development Server

In a separate terminal:
```bash
cd frontend
npm run dev
```

## Verification

### Check Health

```bash
curl http://localhost:8000/api/health
```

Expected:
```json
{
  "status": "healthy",
  "ollama_connected": true,
  "vectordb_available": true,
  "version": "1.0.0"
}
```

### Check Config

```bash
curl http://localhost:8000/api/config
```

### Run Tests

```bash
uv run pytest
```

## Troubleshooting

### Ollama not connected

- Ensure Ollama is running: `ollama serve`
- Check the URL in `.env`: `OLLAMA_BASE_URL=http://localhost:11434`
- Verify models are pulled: `ollama list`

### Tavily search fails

- Verify your API key in `.env`
- Check you haven't exceeded rate limits

### ChromaDB errors

- Ensure the `VectorDB/` directory is writable
- Try deleting the session and recreating it

### Frontend not loading

- Ensure `npm install` was run in `frontend/` (or let `python run.py` do it automatically)
- Check that port 5173 is not in use
- Verify the proxy in `vite.config.js` points to the correct backend port
- On Windows, run `python run.py` directly — it handles `npm.cmd` and venv resolution automatically
