"""LangChain chain definitions for RAG generation and gap detection."""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableSequence
from langchain_ollama import ChatOllama

from config import get_settings


def _get_llm() -> ChatOllama:
    """Create the Ollama LLM instance.

    Returns:
        Configured ChatOllama instance.
    """
    settings = get_settings()
    return ChatOllama(
        model=settings.llm_model,
        base_url=settings.ollama_base_url,
        temperature=settings.temperature,
        num_predict=settings.max_tokens,
    )


def build_generation_chain() -> RunnableSequence:
    """Build the RAG answer generation chain.

    Returns:
        RunnableSequence that takes {question, context} and returns a string answer.
    """
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a knowledgeable assistant. Answer the user's question based on "
            "the provided context. Be thorough and accurate. If the context doesn't "
            "contain enough information to fully answer the question, say so clearly. "
            "Always cite your sources when possible.",
        ),
        (
            "human",
            "Context:\n{context}\n\nQuestion: {question}\n\nAnswer:",
        ),
    ])

    llm = _get_llm()
    return prompt | llm | StrOutputParser()


def build_gap_detection_chain() -> RunnableSequence:
    """Build the knowledge gap detection chain.

    The chain evaluates whether the provided context is sufficient
    to answer the given question.

    Returns:
        RunnableSequence that takes {question, context} and returns
        'sufficient' or 'insufficient'.
    """
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a context evaluator. Your job is to determine if the provided "
            "context contains enough information to answer the given question. "
            "Respond with ONLY one word: 'sufficient' if the context can answer "
            "the question, or 'insufficient' if more information is needed.",
        ),
        (
            "human",
            "Context:\n{context}\n\nQuestion: {question}\n\nIs the context sufficient? ",
        ),
    ])

    llm = _get_llm()
    return prompt | llm | StrOutputParser()


def build_query_rewrite_chain() -> RunnableSequence:
    """Build a chain to rewrite user questions into better search queries.

    Returns:
        RunnableSequence that takes {question} and returns a search-optimized query.
    """
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a search query optimizer. Rewrite the user's question into "
            "a concise, effective web search query. Return ONLY the search query, "
            "nothing else.",
        ),
        (
            "human",
            "Question: {question}\n\nSearch query:",
        ),
    ])

    llm = _get_llm()
    return prompt | llm | StrOutputParser()
