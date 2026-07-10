# Documentation: `backend/rag/nodes.py`

## File Purpose Summary

This file contains the **node implementations** for the LangGraph RAG pipeline. Each node is an async function that receives the current pipeline state, performs one discrete step (retrieve, evaluate, generate, or enrich), and returns a partial state update. The file also defines `RagState`, the TypedDict that describes the shape of data flowing through the graph.

---

## Line-by-Line Explanation

### Imports

```python
"""LangGraph node implementations for the RAG pipeline."""

from typing import Any, TypedDict
from langchain_core.documents import Document
from backend.models.schemas import SourceInfo
from backend.rag.chains import build_generation_chain
from backend.rag.retriever import get_retriever
from backend.utils.logging import get_logger
from config import get_settings

logger = get_logger("retrieval")
```

- `TypedDict`: Defines the graph state schema.
- `Document`: LangChain container with `page_content` and `metadata`.
- `SourceInfo`: Pydantic model for source citations.
- `build_generation_chain` / `get_retriever`: Factories for LLM chain and vector store retriever.
- Structured logger with `"retrieval"` namespace.

---

### `RagState` TypedDict

```python
class RagState(TypedDict, total=False):
    session_id: str
    question: str
    context_documents: list[Document]
    knowledge_gap_detected: bool
    enrichment_attempted: bool
    answer: str
    sources: list[SourceInfo]
    new_sources: list[SourceInfo]
```

- `total=False`: All fields optional — nodes return only the fields they modify.
- LangGraph merges partial updates into the full state automatically.
- `enrichment_attempted` is the cycle-guard flag preventing infinite enrichment loops.

---

### `retrieve_node()`

```python
async def retrieve_node(state: RagState) -> dict[str, Any]:
    session_id = state["session_id"]
    question = state["question"]
    get_settings()
```

Extracts state values. `get_settings()` ensures config is loaded (side-effect initialization).

```python
    retriever = get_retriever(session_id)
    if retriever is None:
        return {"context_documents": []}
```

Gets session-specific retriever; returns empty if no vector store exists.

```python
    try:
        documents = await retriever.ainvoke(question)
        return {"context_documents": documents}
    except Exception as e:
        logger.error("Retrieval failed: %s", e)
        return {"context_documents": []}
```

Async similarity search with graceful error handling — pipeline continues with empty context.

---

### `evaluate_context_node()`

```python
async def evaluate_context_node(state: RagState) -> dict[str, Any]:
    from backend.rag.gap_detector import KnowledgeGapDetector
```

**Deferred import** avoids circular dependency issues.

```python
    if state.get("enrichment_attempted"):
        return {"knowledge_gap_detected": False}
```

**Cycle guard**: If enrichment was already tried, skip detection and proceed to generation.

```python
    detector = KnowledgeGapDetector(session_id)
    result = await detector.detect_gap(question, documents)
    return {"knowledge_gap_detected": result.gap_detected}
```

Runs dual-method gap detection (similarity threshold + LLM evaluation) and returns the boolean flag.

---

### `generate_answer_node()`

```python
async def generate_answer_node(state: RagState) -> dict[str, Any]:
    documents = state.get("context_documents", [])
    question = state["question"]
```

```python
    if not documents:
        return {"answer": "I don't have enough information...", "sources": []}
```

Early return with helpful message when no context is available.

```python
    context_text = "\n\n".join(doc.page_content for doc in documents)
    generation_chain = build_generation_chain()
    try:
        answer = await generation_chain.ainvoke({"question": question, "context": context_text})
    except Exception as e:
        answer = f"I encountered an error generating the answer: {e!s}"
```

Concatenates documents into context string, invokes the LLM chain, handles failures gracefully.

```python
    sources = _extract_sources(documents)
    return {"answer": answer, "sources": sources}
```

Extracts citations and returns both answer and sources.

---

### `enrich_knowledge_node()`

```python
async def enrich_knowledge_node(state: RagState) -> dict[str, Any]:
    from backend.services.search_service import search_and_ingest
```

Deferred import for the heavy search service.

```python
    try:
        new_sources = await search_and_ingest(session_id, question)
        return {"enrichment_attempted": True, "knowledge_gap_detected": False, "new_sources": new_sources}
    except Exception as e:
        return {"enrichment_attempted": True, "knowledge_gap_detected": False, "new_sources": []}
```

Calls search service (web search → crawl → extract → chunk → embed → store). Sets `enrichment_attempted=True` to prevent re-looping. Graceful failure ensures pipeline continues.

---

### `_extract_sources()` Helper

```python
def _extract_sources(documents: list[Document]) -> list[SourceInfo]:
    seen_urls: set[str] = set()
    sources: list[SourceInfo] = []
    for doc in documents:
        url = doc.metadata.get("url", "")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        sources.append(SourceInfo(
            url=url, title=doc.metadata.get("title", ""),
            content_type=doc.metadata.get("content_type", "html"),
            timestamp=datetime.fromisoformat(doc.metadata.get("timestamp", ...)),
            chunk_count=doc.metadata.get("chunk_count", 1),
        ))
    return sources
```

Deduplicates sources by URL using a set (O(1) lookups). Multiple chunks from the same page produce only one citation. Constructs `SourceInfo` Pydantic models from document metadata.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **TypedDict with `total=False`** | Enables partial state updates — nodes return only changed fields. |
| **Single Responsibility** | Each node does exactly one thing, making them independently testable. |
| **Graceful Degradation** | All external calls wrapped in try/except with sensible defaults. |
| **Deferred Imports** | Breaks circular dependencies and reduces startup time. |
| **Cycle Guard** | `enrichment_attempted` flag bounds the enrichment loop to one iteration. |
| **URL Deduplication** | Set-based dedup ensures clean citations. |
| **Async-First** | All nodes are `async` for concurrent request handling in FastAPI. |
