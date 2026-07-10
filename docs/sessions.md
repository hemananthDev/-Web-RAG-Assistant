# Session Management Guide

## Overview

Sessions are the core organizational unit. Each session represents a topic with its own:
- ChromaDB vector database
- Chat history
- Source catalog
- Configuration

## Session Lifecycle

### Creating a Session

**UI:** Enter a topic on the Home page and click "Create Session"

**API:**
```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"topic": "Artificial Intelligence"}'
```

This creates a directory structure:
```
VectorDB/Artificial_Intelligence_20260710_120000/
├── chroma/              # Vector database (created on first ingest)
├── metadata.json        # Session metadata
├── chat_history.json    # Message history
├── sources.json         # Ingested sources
└── session_config.json  # Per-session settings
```

### Asking Questions

When you ask a question:
1. The system retrieves relevant chunks from ChromaDB
2. Evaluates if the context is sufficient (knowledge gap detection)
3. If insufficient: searches the web, extracts content, ingests it, then retrieves again
4. Generates an answer using the LLM with retrieved context
5. Returns the answer with source citations

**API:**
```bash
curl -X POST http://localhost:8000/api/sessions/{session_id}/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the latest trends in AI?"}'
```

### Clearing Chat

Removes all messages but keeps the vector database intact. Useful when you want to start a fresh conversation but retain the knowledge base.

**API:**
```bash
curl -X POST http://localhost:8000/api/sessions/{session_id}/clear
```

### Deleting a Session

Removes everything: vector database, chat history, sources, metadata.

**API:**
```bash
curl -X DELETE http://localhost:8000/api/sessions/{session_id}
```

## Session Storage Format

### metadata.json
```json
{
  "session_id": "Topic_Name_20260710_120000",
  "topic": "Topic Name",
  "created_at": "2026-07-10T12:00:00+00:00",
  "last_updated": "2026-07-10T12:05:00+00:00",
  "status": "active"
}
```

### sources.json
```json
[
  {
    "url": "https://example.com/article",
    "title": "Article Title",
    "content_type": "html",
    "timestamp": "2026-07-10T12:01:00+00:00",
    "chunk_count": 12
  }
]
```

### chat_history.json
```json
[
  {
    "role": "user",
    "content": "What is machine learning?",
    "timestamp": "2026-07-10T12:02:00+00:00",
    "sources": [],
    "metadata": {}
  },
  {
    "role": "assistant",
    "content": "Machine learning is...",
    "timestamp": "2026-07-10T12:02:05+00:00",
    "sources": [{"url": "...", "title": "..."}],
    "metadata": {"knowledge_gap_detected": false}
  }
]
```

## Session Statuses

| Status | Description |
|--------|-------------|
| `active` | Normal operational state |
| `indexing` | Currently ingesting new content |
| `error` | An error occurred during processing |
