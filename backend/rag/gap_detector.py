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


class KnowledgeGapDetector:
    """Detects knowledge gaps using dual methods: similarity + LLM evaluation."""

    def __init__(self, session_id: str) -> None:
        """Initialize the gap detector for a session.

        Args:
            session_id: Session identifier.
        """
        self._session_id = session_id
        self._settings = get_settings()

    async def detect_gap(
        self, question: str, documents: list[Document]
    ) -> "GapDetectionResult":
        """Run both gap detection methods and return the combined result.

        A knowledge gap is detected if EITHER method identifies one.

        Args:
            question: User question.
            documents: Retrieved context documents.

        Returns:
            GapDetectionResult with detection outcome and reasoning.
        """
        # No documents at all is always a gap
        if not documents:
            return GapDetectionResult(
                gap_detected=True,
                method="no_documents",
                reason="No documents found in knowledge base",
                similarity_score=0.0,
            )

        # Method 1: Similarity threshold
        similarity_result = self._check_similarity_threshold(question)
        if similarity_result.gap_detected:
            logger.info(
                "Gap detected via similarity threshold: %.2f < %.2f",
                similarity_result.similarity_score,
                self._settings.similarity_threshold,
            )
            return similarity_result

        # Method 2: LLM evaluation
        llm_result = await self._check_llm_evaluation(question, documents)
        if llm_result.gap_detected:
            logger.info("Gap detected via LLM evaluation: %s", llm_result.reason)
            return llm_result

        return GapDetectionResult(
            gap_detected=False,
            method="none",
            reason="Context is sufficient",
            similarity_score=similarity_result.similarity_score,
        )

    def _check_similarity_threshold(self, question: str) -> "GapDetectionResult":
        """Method 1: Check if similarity scores meet the threshold.

        Args:
            question: User question.

        Returns:
            GapDetectionResult from similarity check.
        """
        scores = get_similarity_scores(self._session_id, question)

        if not scores:
            return GapDetectionResult(
                gap_detected=True,
                method="similarity_threshold",
                reason="No similarity scores available",
                similarity_score=0.0,
            )

        max_score = max(scores)
        threshold = self._settings.similarity_threshold

        return GapDetectionResult(
            gap_detected=max_score < threshold,
            method="similarity_threshold",
            reason=(
                f"Max similarity {max_score:.2f} < threshold {threshold:.2f}"
                if max_score < threshold
                else f"Max similarity {max_score:.2f} >= threshold {threshold:.2f}"
            ),
            similarity_score=max_score,
        )

    async def _check_llm_evaluation(
        self, question: str, documents: list[Document]
    ) -> "GapDetectionResult":
        """Method 2: Use LLM to evaluate context sufficiency.

        Args:
            question: User question.
            documents: Retrieved documents.

        Returns:
            GapDetectionResult from LLM evaluation.
        """
        try:
            chain = build_gap_detection_chain()
            context_text = "\n\n".join(
                doc.page_content for doc in documents[:5]
            )

            result = await chain.ainvoke({
                "question": question,
                "context": context_text,
            })

            # Parse LLM response
            response_lower = result.strip().lower()
            is_insufficient = (
                "insufficient" in response_lower
                or response_lower.startswith("no")
            )

            return GapDetectionResult(
                gap_detected=is_insufficient,
                method="llm_evaluation",
                reason=f"LLM assessment: {result.strip()[:100]}",
                similarity_score=0.0,
            )
        except Exception as e:
            logger.warning("LLM gap detection failed: %s", e)
            return GapDetectionResult(
                gap_detected=False,
                method="llm_evaluation",
                reason=f"LLM evaluation error: {e!s}",
                similarity_score=0.0,
            )


class GapDetectionResult:
    """Result of knowledge gap detection."""

    def __init__(
        self,
        gap_detected: bool,
        method: str,
        reason: str,
        similarity_score: float,
    ) -> None:
        """Initialize gap detection result.

        Args:
            gap_detected: Whether a knowledge gap was found.
            method: Detection method that triggered (similarity_threshold, llm_evaluation, none).
            reason: Human-readable explanation.
            similarity_score: Highest similarity score found (0.0 if not applicable).
        """
        self.gap_detected = gap_detected
        self.method = method
        self.reason = reason
        self.similarity_score = similarity_score

    def __repr__(self) -> str:
        return (
            f"GapDetectionResult(gap={self.gap_detected}, "
            f"method={self.method}, score={self.similarity_score:.2f})"
        )
