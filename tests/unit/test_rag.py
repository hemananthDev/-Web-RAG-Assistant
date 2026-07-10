"""Unit tests for RAG components."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.documents import Document

from backend.rag.gap_detector import GapDetectionResult, KnowledgeGapDetector


class TestGapDetectionResult:
    """Tests for GapDetectionResult."""

    def test_repr(self) -> None:
        """Should produce readable repr."""
        result = GapDetectionResult(
            gap_detected=True,
            method="similarity_threshold",
            reason="score too low",
            similarity_score=0.3,
        )
        assert "gap=True" in repr(result)
        assert "similarity_threshold" in repr(result)

    def test_attributes(self) -> None:
        """Should store all attributes."""
        result = GapDetectionResult(
            gap_detected=False,
            method="none",
            reason="sufficient",
            similarity_score=0.85,
        )
        assert result.gap_detected is False
        assert result.method == "none"
        assert result.similarity_score == 0.85


class TestKnowledgeGapDetector:
    """Tests for KnowledgeGapDetector."""

    @pytest.fixture
    def detector(self, tmp_path):
        """Create a detector with mocked settings."""
        from config import Settings

        settings = Settings(
            vectordb_path=str(tmp_path / "VectorDB"),
            logs_path=str(tmp_path / "logs"),
            tavily_api_key="test",
            similarity_threshold=0.7,
        )
        with patch("backend.rag.gap_detector.get_settings", return_value=settings):
            yield KnowledgeGapDetector("test_session")

    @pytest.mark.asyncio
    async def test_no_documents_is_gap(self, detector: KnowledgeGapDetector) -> None:
        """Empty document list should always be a gap."""
        result = await detector.detect_gap("What is AI?", [])
        assert result.gap_detected is True
        assert result.method == "no_documents"

    @pytest.mark.asyncio
    async def test_low_similarity_is_gap(self, detector: KnowledgeGapDetector) -> None:
        """Low similarity scores should trigger gap detection."""
        docs = [Document(page_content="Some unrelated content")]
        with patch(
            "backend.rag.gap_detector.get_similarity_scores",
            return_value=[0.3, 0.4],
        ):
            result = await detector.detect_gap("What is quantum computing?", docs)
            assert result.gap_detected is True
            assert result.method == "similarity_threshold"

    @pytest.mark.asyncio
    async def test_high_similarity_no_gap(self, detector: KnowledgeGapDetector) -> None:
        """High similarity scores with sufficient LLM eval should not be a gap."""
        docs = [Document(page_content="Quantum computing uses qubits")]
        with (
            patch(
                "backend.rag.gap_detector.get_similarity_scores",
                return_value=[0.9],
            ),
            patch(
                "backend.rag.gap_detector.build_gap_detection_chain",
            ) as mock_chain,
        ):
            chain_instance = MagicMock()
            chain_instance.ainvoke = AsyncMock(return_value="sufficient")
            mock_chain.return_value = chain_instance

            result = await detector.detect_gap("What is quantum computing?", docs)
            assert result.gap_detected is False
