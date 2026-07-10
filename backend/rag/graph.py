"""LangGraph RAG workflow orchestration.

Implements the agentic RAG pipeline:
  Question → Retrieve → Evaluate Context → Generate Answer
                                         ↓ (knowledge gap)
                          Search → Extract → Embed → Retrieve Again → Generate
"""

from collections.abc import AsyncGenerator
from typing import Any

from langgraph.graph import END, StateGraph

from backend.models.schemas import AnswerResponse
from backend.rag.nodes import (
    RagState,
    enrich_knowledge_node,
    evaluate_context_node,
    generate_answer_node,
    retrieve_node,
)
from backend.utils.logging import get_logger

logger = get_logger("retrieval")


def build_rag_graph() -> StateGraph:
    """Build the LangGraph RAG workflow.

    Returns:
        Compiled StateGraph for the RAG pipeline.
    """
    workflow = StateGraph(RagState)

    # Add nodes
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("evaluate_context", evaluate_context_node)
    workflow.add_node("generate_answer", generate_answer_node)
    workflow.add_node("enrich_knowledge", enrich_knowledge_node)

    # Set entry point
    workflow.set_entry_point("retrieve")

    # Add edges
    workflow.add_edge("retrieve", "evaluate_context")
    workflow.add_conditional_edges(
        "evaluate_context",
        _route_after_evaluation,
        {
            "generate": "generate_answer",
            "enrich": "enrich_knowledge",
        },
    )
    workflow.add_edge("enrich_knowledge", "retrieve")
    workflow.add_edge("generate_answer", END)

    return workflow.compile()


def _route_after_evaluation(state: RagState) -> str:
    """Route based on context evaluation results.

    Args:
        state: Current graph state.

    Returns:
        Next node name: 'generate' or 'enrich'.
    """
    if state.get("knowledge_gap_detected") and not state.get("enrichment_attempted"):
        return "enrich"
    return "generate"


async def run_rag_pipeline(session_id: str, question: str) -> AnswerResponse:
    """Run the RAG pipeline synchronously and return the final answer.

    Args:
        session_id: Session identifier.
        question: User question.

    Returns:
        AnswerResponse with answer, sources, and metadata.
    """
    graph = build_rag_graph()

    initial_state: RagState = {
        "session_id": session_id,
        "question": question,
        "context_documents": [],
        "knowledge_gap_detected": False,
        "enrichment_attempted": False,
        "answer": "",
        "sources": [],
        "new_sources": [],
    }

    result = await graph.ainvoke(initial_state)

    return AnswerResponse(
        answer=result.get("answer", "Unable to generate an answer."),
        sources=result.get("sources", []),
        knowledge_gap_detected=result.get("knowledge_gap_detected", False),
        new_sources_added=result.get("new_sources", []),
    )


async def run_rag_pipeline_stream(
    session_id: str, question: str
) -> AsyncGenerator[dict[str, Any], None]:
    """Run the RAG pipeline with streaming events.

    Args:
        session_id: Session identifier.
        question: User question.

    Yields:
        Dict events with type and data for SSE streaming.
    """
    graph = build_rag_graph()

    initial_state: RagState = {
        "session_id": session_id,
        "question": question,
        "context_documents": [],
        "knowledge_gap_detected": False,
        "enrichment_attempted": False,
        "answer": "",
        "sources": [],
        "new_sources": [],
    }

    yield {"type": "status", "status": "retrieving"}

    # Stream through graph nodes
    async for event in graph.astream(initial_state, stream_mode="updates"):
        for node_name, node_output in event.items():
            if node_name == "retrieve":
                yield {"type": "status", "status": "retrieving"}
            elif node_name == "evaluate_context":
                if node_output.get("knowledge_gap_detected"):
                    yield {"type": "knowledge_gap"}
                    yield {"type": "status", "status": "searching"}
            elif node_name == "enrich_knowledge":
                new_sources = node_output.get("new_sources", [])
                if new_sources:
                    yield {"type": "new_sources", "sources": new_sources}
                yield {"type": "status", "status": "embedding"}
            elif node_name == "generate_answer":
                yield {"type": "status", "status": "generating"}
                answer = node_output.get("answer", "")
                sources = node_output.get("sources", [])

                # Stream the answer token by token
                for char in answer:
                    yield {"type": "token", "token": char}

                if sources:
                    yield {"type": "sources", "sources": sources}

    yield {"type": "done"}
