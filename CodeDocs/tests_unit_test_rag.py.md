# Documentation: `tests/unit/test_rag.py`

## File Purpose Summary

This file contains **unit tests for the RAG (Retrieval-Augmented Generation) components**, specifically the `KnowledgeGapDetector` and its result dataclass `GapDetectionResult`. The gap detector determines whether retrieved documents sufficiently answer a user's question or if additional web search is needed. This is a critical decision point in the agentic RAG pipeline.

---

## Imports

| Line | Code | Explanation |
|------|------|-------------|
| 3 | `from unittest.mock import AsyncMock, MagicMock, patch` | Mocking tools for async functions and patching. |
| 5 | `import pytest` | Test framework. |
| 6 | `from langchain_core.documents import Document` | LangChain's document class, representing a chunk of retrieved text. |
| 8 | `from backend.rag.gap_detector import GapDetectionResult, KnowledgeGapDetector` | The classes under test. |

---

## Test Class: `TestGapDetectionResult`

**Purpose:** Tests the `GapDetectionResult` dataclass which holds the outcome of gap detection.

### `test_repr`

```python
result = GapDetectionResult(
    gap_detected=True,
    method="similarity_threshold",
    reason="score too low",
    similarity_score=0.3,
)
assert "gap=True" in repr(result)
assert "similarity_threshold" in repr(result)
```

- Creates a result indicating a knowledge gap was detected.
- Verifies the `__repr__` includes key information for debugging.

**What is tested:** Human-readable string representation for logging/debugging.

### `test_attributes`

- Creates a result with `gap_detected=False`, score `0.85`.
- Asserts all attributes are stored correctly.

**What is tested:** Basic data storage and attribute access.

---

## Test Class: `TestKnowledgeGapDetector`

**Purpose:** Tests the `KnowledgeGapDetector` which uses dual methods (similarity threshold + LLM evaluation) to decide if retrieved context is sufficient.

### Fixture: `detector`

```python
@pytest.fixture
def detector(self, tmp_path):
    from config import Settings
    settings = Settings(
        vectordb_path=str(tmp_path / "VectorDB"),
        logs_path=str(tmp_path / "logs"),
        tavily_api_key="test",
        similarity_threshold=0.7,
    )
    with patch("backend.rag.gap_detector.get_settings", return_value=settings):
        yield KnowledgeGapDetector("test_session")
```

- Creates test settings with `similarity_threshold=0.7` (scores below this indicate a gap).
- Patches settings within the gap_detector module.
- Yields a `KnowledgeGapDetector` instance bound to `"test_session"`.

---

### `test_no_documents_is_gap`

```python
async def test_no_documents_is_gap(self, detector):
    result = await detector.detect_gap("What is AI?", [])
    assert result.gap_detected is True
    assert result.method == "no_documents"
```

- Passes an empty document list to `detect_gap`.
- Asserts gap is detected with method `"no_documents"`.

**What is tested:** When no documents are retrieved at all, it's always a knowledge gap (fast path, no similarity computation needed).

---

### `test_low_similarity_is_gap`

```python
async def test_low_similarity_is_gap(self, detector):
    docs = [Document(page_content="Some unrelated content")]
    with patch(
        "backend.rag.gap_detector.get_similarity_scores",
        return_value=[0.3, 0.4],
    ):
        result = await detector.detect_gap("What is quantum computing?", docs)
        assert result.gap_detected is True
        assert result.method == "similarity_threshold"
```

- Provides documents with mocked low similarity scores (0.3, 0.4 — both below threshold 0.7).
- Asserts gap detected via `"similarity_threshold"` method.

**What is tested:** When retrieved documents are semantically distant from the query, the system triggers additional web search.

---

### `test_high_similarity_no_gap`

```python
async def test_high_similarity_no_gap(self, detector):
    docs = [Document(page_content="Quantum computing uses qubits")]
    with (
        patch("backend.rag.gap_detector.get_similarity_scores", return_value=[0.9]),
        patch("backend.rag.gap_detector.build_gap_detection_chain") as mock_chain,
    ):
        chain_instance = MagicMock()
        chain_instance.ainvoke = AsyncMock(return_value="sufficient")
        mock_chain.return_value = chain_instance

        result = await detector.detect_gap("What is quantum computing?", docs)
        assert result.gap_detected is False
```

- Provides documents with high similarity score (0.9 > 0.7 threshold).
- Mocks the LLM chain to return `"sufficient"` (second validation step passes).
- Asserts no gap detected — the existing knowledge is adequate.

**What is tested:** Happy path — good similarity + LLM confirms sufficiency → no additional search needed.

---

## Design Notes

- **Async tests:** Uses `@pytest.mark.asyncio` because `detect_gap` is an async method.
- **Dual validation:** The detector uses two methods: similarity threshold (fast, numeric) and LLM evaluation (slow, semantic). Tests cover both.
- **Heavy mocking:** External dependencies (similarity scoring, LLM chain) are mocked to isolate the detector's decision logic.
- **Decision boundary:** The threshold of 0.7 is configured in settings, making it testable with controlled scores.
