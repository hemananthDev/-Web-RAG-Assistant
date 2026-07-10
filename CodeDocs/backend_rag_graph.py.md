# Documentation: `backend/rag/graph.py`

## File Purpose Summary

This file implements the **LangGraph RAG workflow orchestration** — the core state machine that governs how a user question is processed through the Retrieval-Augmented Generation pipeline. It defines the graph topology (nodes + edges), routing logic, and two execution modes: synchronous (full result) and streaming (real-time events via SSE).

The workflow follows an **agentic pattern**: Retrieve → Evaluate → (optionally Enrich) → Generate.

---

## Line-by-Line Explanation

### Module Docstring and Imports

```python
"""LangGraph RAG workflow orchestration.

Implements the agentic RAG pipeline:
  Question → Retrieve → Evaluate Context → Generate Answer
                                         ↓ (knowledge gap)
                          Search → Extract → Embed → Retrieve Again → Generate
"""
```

Documents the high-level pipeline flow with an ASCII diagram showing the conditional enrichment branch.

```python
from collections.abc import AsyncGenerator
from typing import Any
```

- `AsyncGenerator`: Type hint for the streaming function yielding events.
- `Any`: Generic type for yielded event dictionaries.

```python
from langgraph.graph import END, StateGraph
```

- `StateGraph`: LangGraph class for building stateful directed-graph workflows.
- `END`: Sentinel node representing terminal state.

```python
from backend.models.schemas import AnswerResponse
from backend.rag.nodes import (
    RagState, enrich_knowledge_node, evaluate_context_node,
    generate_answer_node, retrieve_node,
)
from backend.utils.logging import get_logger

logger = get_logger("retrieval")
```

Imports response model, all node functions + state type, and structured logger.

---

### `build_rag_graph()` Function

```python
def build_rag_graph() -> StateGraph:
    workflow = StateGraph(RagState)
```

Factory that constructs and compiles the graph. `RagState` defines the state schema.

```python
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("evaluate_context", evaluate_context_node)
    workflow.add_node("generate_answer", generate_answer_node)
    workflow.add_node("enrich_knowledge", enrich_knowledge_node)
```

Registers four named nodes, each an async function receiving state and returning partial updates.

```python
    workflow.set_entry_point("retrieve")
```

Marks `"retrieve"` as the first node executed.

```python
    workflow.add_edge("retrieve", "evaluate_context")
```

Unconditional edge: after retrieval, always evaluate context quality.

```python
    workflow.add_conditional_edges(
        "evaluate_context", _route_after_evaluation,
        {"generate": "generate_answer", "enrich": "enrich_knowledge"},
    )
```

Conditional branching: routing function returns `"generate"` or `"enrich"`.

```python
    workflow.add_edge("enrich_knowledge", "retrieve")
    workflow.add_edge("generate_answer", END)
    return workflow.compile()
```

- After enrichment, loop back to retrieve (bounded cycle).
- After generation, terminate.
- `compile()` produces a runnable graph object.

---

### `_route_after_evaluation()` Function

```python
def _route_after_evaluation(state: RagState) -> str:
    if state.get("knowledge_gap_detected") and not state.get("enrichment_attempted"):
        return "enrich"
    return "generate"
```

**Cycle-breaking guard**: Enrichment only happens if a gap was detected AND we haven't already tried enriching. Prevents infinite loops.

---

### `run_rag_pipeline()` Function

```python
async def run_rag_pipeline(session_id: str, question: str) -> AnswerResponse:
    graph = build_rag_graph()
    initial_state: RagState = {
        "session_id": session_id, "question": question,
        "context_documents": [], "knowledge_gap_detected": False,
        "enrichment_attempted": False, "answer": "", "sources": [], "new_sources": [],
    }
    result = await graph.ainvoke(initial_state)
    return AnswerResponse(
        answer=result.get("answer", "Unable to generate an answer."),
        sources=result.get("sources", []),
        knowledge_gap_detected=result.get("knowledge_gap_detected", False),
        new_sources_added=result.get("new_sources", []),
    )
```

Non-streaming entry point. Builds graph, initializes full state, invokes asynchronously, and constructs a Pydantic response.

---

### `run_rag_pipeline_stream()` Function

```python
async def run_rag_pipeline_stream(
    session_id: str, question: str
) -> AsyncGenerator[dict[str, Any], None]:
```

Streaming entry point yielding SSE-compatible events.

```python
    yield {"type": "status", "status": "retrieving"}
```

Emits initial status before graph execution.

```python
    async for event in graph.astream(initial_state, stream_mode="updates"):
        for node_name, node_output in event.items():
```

`astream` with `stream_mode="updates"` yields one event per node completion.

- **retrieve** → emits `{"type": "status", "status": "retrieving"}`
- **evaluate_context** → if gap detected, emits `{"type": "knowledge_gap"}` + searching status
- **enrich_knowledge** → emits new sources + embedding status
- **generate_answer** → streams answer char-by-char as `{"type": "token"}` events, then sources

```python
    yield {"type": "done"}
```

Terminal event signals stream completion.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **State Graph** | LangGraph `StateGraph` models the pipeline as a directed graph with typed state. |
| **Agentic Loop with Cycle Guard** | Bounded cycle (enrich → retrieve) prevented from infinite looping by `enrichment_attempted`. |
| **Conditional Routing** | `add_conditional_edges` separates branching logic from node implementations. |
| **Factory Function** | Fresh graph per request ensures no shared mutable state. |
| **Async Generator Streaming** | `async for` + `yield` provides real-time SSE events without buffering. |
| **Event-Driven Frontend Communication** | Typed events (`status`, `token`, `sources`, `done`) map to UI state transitions. |
