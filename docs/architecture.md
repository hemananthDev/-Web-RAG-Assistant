# Architecture Documentation

## System Overview

The Web RAG Assistant is a modular application built around the concept of knowledge sessions. Each session represents an independent topic with its own vector database, chat history, and source catalog.

## Core Components

### 1. FastAPI Backend (`backend/api/`)

The API layer is a thin routing layer that delegates to services. It handles:
- Request validation via Pydantic models
- Error handling and HTTP status codes
- SSE (Server-Sent Events) for streaming responses
- CORS for frontend communication

### 2. RAG Pipeline (`backend/rag/`)

The heart of the application. Built with **LangGraph** for workflow orchestration and **LangChain** for component composition.

#### Graph Architecture

```
┌─────────────┐
│   Entry     │
│ (question)  │
└──────┬──────┘
       │
┌──────▼──────┐
│  Retrieve   │ ← ChromaDB similarity search
└──────┬──────┘
       │
┌──────▼──────┐
│  Evaluate   │ ← Dual gap detection
│   Context   │
└──────┬──────┘
       │
   ┌───┴───┐
   │       │
Sufficient  Gap
   │       │
   │  ┌────▼────┐
   │  │ Enrich  │ ← Tavily search + ingest
   │  │Knowledge│
   │  └────┬────┘
   │       │
   │  ┌────▼────┐
   │  │Retrieve │ ← Re-retrieve with new data
   │  │  Again  │
   │  └────┬────┘
   │       │
┌──▼───────▼──┐
│  Generate   │ ← LLM answer generation
│   Answer    │
└─────────────┘
```

#### LangChain Usage

| Component | LangChain Class |
|-----------|----------------|
| Document loading | `PyMuPDFLoader` |
| Text splitting | `RecursiveCharacterTextSplitter` |
| Embeddings | `OllamaEmbeddings` |
| Vector store | `Chroma` |
| Retriever | `VectorStoreRetriever` |
| Prompts | `ChatPromptTemplate` |
| Chains | `RunnableSequence` (pipe operator) |
| LLM | `ChatOllama` |
| Output | `StrOutputParser` |

### 3. Search Service (`backend/services/search_service.py`)

Handles the full content acquisition pipeline:

1. **Tavily Search** — Initial web search for relevant pages
2. **Tavily Extract** — Content extraction from discovered URLs
3. **Recursive Crawling** — Depth-limited crawling of linked pages
4. **PDF Processing** — Download, parse (via PyMuPDF), then delete
5. **Chunking** — `RecursiveCharacterTextSplitter` with configurable params
6. **Deduplication** — SHA-256 content hashing prevents duplicate embeddings
7. **Ingestion** — Bulk add to ChromaDB with metadata

### 4. Session Manager (`backend/services/session_manager.py`)

File-based session storage (no external database required):

```
VectorDB/
└── TopicName_YYYYMMDD_HHMMSS/
    ├── chroma/              # ChromaDB vector database
    ├── metadata.json        # Session metadata
    ├── chat_history.json    # Conversation history
    ├── sources.json         # Ingested source catalog
    └── session_config.json  # Per-session configuration
```

### 5. Knowledge Gap Detection (`backend/rag/gap_detector.py`)

Dual-method gap detection:

1. **Similarity Threshold** — If the best matching chunk scores below the configured threshold, the knowledge base likely lacks relevant information.

2. **LLM Evaluation** — A dedicated chain asks the LLM whether the retrieved context is sufficient to answer the question.

Both methods run in sequence. If **either** detects a gap, the enrichment loop triggers.

## Data Flow

### Question Answering (Non-Streaming)

```
Client POST /api/sessions/{id}/ask
  → Save user message
  → Run LangGraph pipeline
    → Retrieve from ChromaDB
    → Evaluate context (gap detection)
    → [If gap: Search + Extract + Embed → Retrieve again]
    → Generate answer via Ollama
  → Save assistant message
  → Return AnswerResponse
```

### Question Answering (Streaming)

```
Client POST /api/sessions/{id}/ask/stream
  → SSE connection established
  → Events emitted:
    - status: "retrieving"
    - status: "searching" (if gap detected)
    - knowledge_gap: {detected: true}
    - new_sources: [...]
    - status: "generating"
    - token: "..." (character by character)
    - sources: [...]
    - done: {complete: true}
```

## Design Decisions

1. **File-based sessions** — No external database dependency; sessions are self-contained directories.
2. **UV-only** — Modern Python package management, faster than pip.
3. **Pydantic Settings** — Type-safe configuration with .env support.
4. **LangGraph over custom loops** — Standardized, debuggable, and extensible workflow.
5. **Dual gap detection** — Neither method alone is reliable; combining both reduces false negatives.
6. **PDF deletion after ingestion** — Keeps project directory clean; content lives in ChromaDB.
7. **Structured logging with rotation** — Production-ready observability.

## Security Considerations

- All user inputs validated via Pydantic models with length limits
- URLs sanitized before any network requests
- Downloaded content never executed
- No secret values in responses
- CORS configured for known frontend origins only
