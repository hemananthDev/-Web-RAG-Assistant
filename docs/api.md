# API Documentation

## Base URL

```
http://localhost:8000/api
```

## Authentication

No authentication required (local development tool).

## Endpoints

### Health & Status

#### GET /health

Check application health.

**Response 200:**
```json
{
  "status": "healthy",
  "ollama_connected": true,
  "vectordb_available": true,
  "version": "1.0.0"
}
```

#### GET /status

Detailed system status.

**Response 200:**
```json
{
  "status": "healthy",
  "ollama": {"connected": true, "models": ["llama3.2:latest", "nomic-embed-text:latest"]},
  "vectordb": {"path": "/path/to/VectorDB", "exists": true},
  "sessions": {"total": 3, "active": 2},
  "config": {"llm_model": "llama3.2:latest", "embedding_model": "nomic-embed-text:latest"}
}
```

#### GET /config

Current application configuration.

**Response 200:**
```json
{
  "ollama_base_url": "http://localhost:11434",
  "llm_model": "llama3.2:latest",
  "embedding_model": "nomic-embed-text:latest",
  "max_search_results": 5,
  "chunk_size": 1000,
  "chunk_overlap": 200,
  "retrieval_top_k": 5,
  "similarity_threshold": 0.7,
  "temperature": 0.7,
  "streaming": true,
  "pdf_support": true,
  "duplicate_detection": true
}
```

### Sessions

#### POST /sessions

Create a new knowledge session.

**Request:**
```json
{"topic": "Quantum Computing"}
```

**Response 201:**
```json
{
  "session_id": "Quantum_Computing_20260710_120000",
  "topic": "Quantum Computing",
  "created_at": "2026-07-10T12:00:00+00:00",
  "last_updated": "2026-07-10T12:00:00+00:00",
  "status": "active",
  "source_count": 0,
  "message_count": 0
}
```

#### GET /sessions

List all sessions.

**Response 200:**
```json
[
  {
    "session_id": "...",
    "topic": "...",
    "created_at": "...",
    "last_updated": "...",
    "status": "active",
    "source_count": 5,
    "message_count": 10
  }
]
```

#### GET /sessions/{session_id}

Get session detail including sources.

**Response 200:**
```json
{
  "session_id": "...",
  "topic": "...",
  "sources": [
    {"url": "...", "title": "...", "content_type": "html", "timestamp": "...", "chunk_count": 12}
  ],
  "message_count": 5,
  "config": {"chunk_size": 1000}
}
```

**Response 404:**
```json
{"detail": "Session not found"}
```

#### DELETE /sessions/{session_id}

Delete a session and all data.

**Response 204:** No content

#### POST /sessions/{session_id}/clear

Clear chat history (keeps vector DB).

**Response 204:** No content

#### GET /sessions/{session_id}/history

Get chat history.

**Response 200:**
```json
[
  {"role": "user", "content": "...", "timestamp": "...", "sources": [], "metadata": {}},
  {"role": "assistant", "content": "...", "timestamp": "...", "sources": [...], "metadata": {...}}
]
```

### Question Answering

#### POST /sessions/{session_id}/ask

Ask a question (non-streaming).

**Request:**
```json
{"question": "What are qubits?"}
```

**Response 200:**
```json
{
  "answer": "Qubits are the fundamental units of quantum information...",
  "sources": [
    {"url": "https://...", "title": "...", "content_type": "html", "timestamp": "...", "chunk_count": 5}
  ],
  "knowledge_gap_detected": false,
  "new_sources_added": []
}
```

#### POST /sessions/{session_id}/ask/stream

Ask a question with streaming (SSE).

**Request:**
```json
{"question": "What are qubits?"}
```

**Response:** Server-Sent Events stream

Events:
- `status` — Pipeline stage: `{"status": "retrieving"}`
- `token` — Answer token: `{"token": "Q"}`
- `sources` — Source citations: `{"sources": [...]}`
- `knowledge_gap` — Gap detected: `{"detected": true}`
- `new_sources` — Newly ingested: `{"sources": [...]}`
- `done` — Stream complete: `{"complete": true}`
- `error` — Error occurred: `{"error": "message"}`

## Error Responses

All errors return:
```json
{"detail": "Human-readable error message"}
```

Common status codes:
- `404` — Resource not found
- `422` — Validation error (invalid request body)
- `500` — Internal server error
