# Documentation: `backend/rag/chains.py`

## File Purpose Summary

This file defines the **LangChain chain compositions** used throughout the RAG pipeline. It contains factory functions that build `RunnableSequence` chains (prompt → LLM → output parser) for three distinct tasks: answer generation, knowledge gap detection, and query rewriting. All chains use Ollama as the LLM backend.

---

## Line-by-Line Explanation

### Imports

```python
"""LangChain chain definitions for RAG generation and gap detection."""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableSequence
from langchain_ollama import ChatOllama

from config import get_settings
```

- `StrOutputParser`: Extracts the string content from the LLM's response message.
- `ChatPromptTemplate`: Creates structured chat prompts with system/human message pairs.
- `RunnableSequence`: Type annotation for the composed chain (prompt | llm | parser).
- `ChatOllama`: LangChain integration for Ollama's chat API.
- `get_settings`: Centralized configuration access (model names, URLs, parameters).

---

### `_get_llm()` Private Helper

```python
def _get_llm() -> ChatOllama:
    """Create the Ollama LLM instance."""
    settings = get_settings()
    return ChatOllama(
        model=settings.llm_model,
        base_url=settings.ollama_base_url,
        temperature=settings.temperature,
        num_predict=settings.max_tokens,
    )
```

- **Factory pattern**: Creates a fresh LLM instance configured from settings.
- `model`: The Ollama model name (e.g., `llama3.2:latest`).
- `base_url`: Ollama server URL (default `http://localhost:11434`).
- `temperature`: Controls randomness (lower = more deterministic).
- `num_predict`: Maximum tokens to generate (Ollama-specific parameter for `max_tokens`).

This is a private helper (prefixed with `_`) shared by all chain builders, ensuring consistent LLM configuration.

---

### `build_generation_chain()`

```python
def build_generation_chain() -> RunnableSequence:
    """Build the RAG answer generation chain.

    Returns:
        RunnableSequence that takes {question, context} and returns a string answer.
    """
```

The primary chain used by `generate_answer_node` to produce answers.

```python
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
```

Two-message prompt template:
- **System message**: Sets the assistant's behavior — thorough, accurate, cite sources, acknowledge gaps.
- **Human message**: Template with `{context}` and `{question}` placeholders filled at runtime.

```python
    llm = _get_llm()
    return prompt | llm | StrOutputParser()
```

Uses LangChain's pipe (`|`) operator to compose: prompt formatting → LLM inference → string extraction. The result is a `RunnableSequence` that accepts `{"question": ..., "context": ...}` and returns a plain string.

---

### `build_gap_detection_chain()`

```python
def build_gap_detection_chain() -> RunnableSequence:
    """Build the knowledge gap detection chain."""
```

Used by `KnowledgeGapDetector` to determine if context is sufficient.

```python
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
```

- System prompt constrains the LLM to respond with a single word (`sufficient`/`insufficient`).
- This structured output makes parsing reliable without needing JSON mode.

```python
    llm = _get_llm()
    return prompt | llm | StrOutputParser()
```

Same composition pattern. Returns `{"question": ..., "context": ...}` → string (`"sufficient"` or `"insufficient"`).

---

### `build_query_rewrite_chain()`

```python
def build_query_rewrite_chain() -> RunnableSequence:
    """Build a chain to rewrite user questions into better search queries."""
```

Transforms conversational questions into concise search-optimized queries for Tavily.

```python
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
```

- System prompt instructs the LLM to output only the search query.
- Input template has only `{question}` — no context needed.

```python
    llm = _get_llm()
    return prompt | llm | StrOutputParser()
```

Returns `{"question": ...}` → optimized search query string.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **LCEL Pipe Composition** | LangChain Expression Language (`|` operator) composes prompt → LLM → parser into a single runnable. |
| **Factory Functions** | Each chain is built fresh when called, allowing configuration changes without restart. |
| **Shared LLM Helper** | `_get_llm()` centralizes Ollama configuration, applying DRY principle. |
| **Structured Prompting** | System messages tightly constrain LLM output format (single word, search query only) for reliable parsing. |
| **Separation from Orchestration** | Chain definitions are separate from graph logic — chains are pure data transformers, nodes handle state management. |
| **Configuration-Driven** | All model parameters (name, URL, temperature, max tokens) come from centralized settings, not hardcoded. |
