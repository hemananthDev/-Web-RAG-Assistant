# Documentation: `backend/rag/gap_detector.py`

## File Purpose Summary

This file implements **knowledge gap detection** using a dual-method approach. When the RAG pipeline retrieves context, this module determines whether that context is sufficient to answer the user's question. It uses two complementary methods:

1. **Similarity threshold**: Checks if the best retrieval score meets a configured minimum.
2. **LLM evaluation**: Asks the LLM whether the context can answer the question.

A gap is detected if EITHER method identifies one, triggering the enrichment flow.

---

## Line-by-Line Explanation

### Module Docstring and Imports

```python
"""Knowledge gap detection using similarity threshold and LLM evaluation.

Implements two complementary methods:
1. Similarity threshold: Checks if retrieved chunks meet a minimum relevance score.
2. LLM evaluation: Uses the LLM to determine if context is sufficient to answer the question.
"""

from langchain_core.documents import Document
from backend.rag.chains import build_gap_detection_chain
from backend.rag.retriever import get_similarity_scores
from backend.utils.logging import get_logger
from config import get_settings

logger = get_logger("retrieval")
```

- `Document`: LangChain document type (for type annotations).
- `build_gap_detection_chain`: Factory for the LLM-based sufficiency evaluator chain.
- `get_similarity_scores`: Retrieves raw similarity scores from ChromaDB.
- Centralized settings and structured logging.

---

### `KnowledgeGapDetector` Class

```python
class KnowledgeGapDetector:
    """Detects knowledge gaps using dual methods: similarity + LLM evaluation."""

    def __init__(self, session_id: str) -> None:
        self._session_id = session_id
        self._settings = get_settings()
```

Encapsulates gap detection for a specific session. Stores session ID and settings as instance state, following OOP encapsulation. Private attributes (prefixed `_`) signal internal use.

---

### `detect_gap()` Method

```python
    async def detect_gap(
        self, question: str, documents: list[Document]
    ) -> "GapDetectionResult":
```

Main entry point. Runs both detection methods sequentially and returns the first positive result.

```python
        if not documents:
            return GapDetectionResult(
                gap_detected=True, method="no_documents",
                reason="No documents found in knowledge base", similarity_score=0.0,
            )
```

**Fast path**: Empty documents always means a gap — no need to run expensive checks.

```python
        # Method 1: Similarity threshold
        similarity_result = self._check_similarity_threshold(question)
        if similarity_result.gap_detected:
            logger.info("Gap detected via similarity threshold: %.2f < %.2f",
                similarity_result.similarity_score, self._settings.similarity_threshold)
            return similarity_result
```

Runs the cheap similarity check first. If it detects a gap, returns immediately without invoking the LLM (performance optimization — **fail fast pattern**).

```python
        # Method 2: LLM evaluation
        llm_result = await self._check_llm_evaluation(question, documents)
        if llm_result.gap_detected:
            logger.info("Gap detected via LLM evaluation: %s", llm_result.reason)
            return llm_result
```

If similarity looks OK, runs the more expensive LLM-based evaluation as a second opinion.

```python
        return GapDetectionResult(
            gap_detected=False, method="none",
            reason="Context is sufficient", similarity_score=similarity_result.similarity_score,
        )
```

If neither method detects a gap, context is deemed sufficient.

---

### `_check_similarity_threshold()` Method

```python
    def _check_similarity_threshold(self, question: str) -> "GapDetectionResult":
        scores = get_similarity_scores(self._session_id, question)
```

Gets raw similarity scores from ChromaDB for the question.

```python
        if not scores:
            return GapDetectionResult(
                gap_detected=True, method="similarity_threshold",
                reason="No similarity scores available", similarity_score=0.0,
            )
```

No scores means empty or broken vector store — treat as a gap.

```python
        max_score = max(scores)
        threshold = self._settings.similarity_threshold

        return GapDetectionResult(
            gap_detected=max_score < threshold,
            method="similarity_threshold",
            reason=(f"Max similarity {max_score:.2f} < threshold {threshold:.2f}"
                    if max_score < threshold
                    else f"Max similarity {max_score:.2f} >= threshold {threshold:.2f}"),
            similarity_score=max_score,
        )
```

Compares the highest similarity score against the configured threshold. If below threshold, the best-matching document isn't relevant enough. The `reason` field provides a human-readable explanation for debugging.

---

### `_check_llm_evaluation()` Method

```python
    async def _check_llm_evaluation(
        self, question: str, documents: list[Document]
    ) -> "GapDetectionResult":
```

Uses the LLM to semantically evaluate whether context can answer the question.

```python
        try:
            chain = build_gap_detection_chain()
            context_text = "\n\n".join(doc.page_content for doc in documents[:5])
```

Builds the gap detection chain and limits context to the **top 5 documents** to stay within LLM context window and reduce latency.

```python
            result = await chain.ainvoke({"question": question, "context": context_text})
```

Invokes the chain which prompts the LLM to respond with "sufficient" or "insufficient".

```python
            response_lower = result.strip().lower()
            is_insufficient = (
                "insufficient" in response_lower
                or response_lower.startswith("no")
            )
```

**Fuzzy parsing**: Checks for "insufficient" anywhere in the response OR a response starting with "no". This handles cases where the LLM doesn't follow instructions perfectly (e.g., "No, the context is insufficient").

```python
            return GapDetectionResult(
                gap_detected=is_insufficient, method="llm_evaluation",
                reason=f"LLM assessment: {result.strip()[:100]}", similarity_score=0.0,
            )
        except Exception as e:
            logger.warning("LLM gap detection failed: %s", e)
            return GapDetectionResult(
                gap_detected=False, method="llm_evaluation",
                reason=f"LLM evaluation error: {e!s}", similarity_score=0.0,
            )
```

On LLM failure, defaults to `gap_detected=False` — a conservative choice that prevents unnecessary web searches when the LLM is unavailable. The system proceeds to generate with available context.

---

### `GapDetectionResult` Class

```python
class GapDetectionResult:
    """Result of knowledge gap detection."""

    def __init__(self, gap_detected: bool, method: str, reason: str, similarity_score: float) -> None:
        self.gap_detected = gap_detected
        self.method = method
        self.reason = reason
        self.similarity_score = similarity_score
```

Simple data class holding detection results:
- `gap_detected`: The boolean decision.
- `method`: Which method triggered (`"similarity_threshold"`, `"llm_evaluation"`, `"no_documents"`, `"none"`).
- `reason`: Human-readable explanation for logging/debugging.
- `similarity_score`: The highest similarity score (for threshold method reporting).

```python
    def __repr__(self) -> str:
        return (f"GapDetectionResult(gap={self.gap_detected}, "
                f"method={self.method}, score={self.similarity_score:.2f})")
```

Custom repr for clean debug output.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **Dual-Method Detection** | Combines a fast numeric check with a deeper semantic evaluation for robust gap detection. |
| **Fail Fast** | Cheap similarity check runs first; expensive LLM call only if needed. |
| **Conservative Failure Mode** | LLM errors default to "no gap" — prevents cascading failures into unnecessary web searches. |
| **Result Object** | `GapDetectionResult` encapsulates the outcome with metadata for observability. |
| **Fuzzy Output Parsing** | Handles imperfect LLM responses by checking for keywords rather than exact matches. |
| **Document Limiting** | Only sends top 5 documents to LLM to control latency and token usage. |
| **OOP Encapsulation** | `KnowledgeGapDetector` class bundles session context and settings, making it easy to test with different configurations. |
