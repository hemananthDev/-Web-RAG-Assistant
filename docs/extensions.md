# Future Extension Guide

This document describes how to extend the Web RAG Assistant with new capabilities.

## Adding a New LLM Provider

1. **Create a new chain factory** in `backend/rag/chains.py`:
   ```python
   def _get_openai_llm():
       from langchain_openai import ChatOpenAI
       return ChatOpenAI(model="gpt-4")
   ```

2. **Add config option** in `config.py`:
   ```python
   llm_provider: str = "ollama"  # "ollama" | "openai"
   ```

3. **Update `_get_llm()`** to dispatch based on provider.

## Adding a New Vector Store

1. **Create a new retriever module** or modify `backend/rag/retriever.py`
2. **Implement** `get_vector_store()`, `get_retriever()`, `add_documents_to_store()`
3. **Update config** with provider selection

## Adding New Document Types

1. **Add a LangChain loader** in `search_service.py`:
   ```python
   from langchain_community.document_loaders import DocxLoader
   ```

2. **Add detection** in `helpers.py`:
   ```python
   def is_docx_url(url: str) -> bool: ...
   ```

3. **Handle in** `_extract_single_url()` method

## Adding Authentication

1. **Add dependency** in `backend/api/routes.py`:
   ```python
   from fastapi import Depends, Security
   from fastapi.security import HTTPBearer
   ```

2. **Create auth middleware** in `backend/api/auth.py`
3. **Add to route dependencies**

## Adding Multi-User Support

1. **Add user context** to sessions (user_id in metadata)
2. **Filter session listing** by user
3. **Add auth middleware** (see above)

## Adding Conversation Memory

1. **Create a memory chain** using LangChain's `ConversationBufferMemory`
2. **Inject chat history** into the generation prompt
3. **Limit context window** to last N messages

## Adding Custom Embeddings

1. **Add provider selection** to config
2. **Create embeddings factory** in `retriever.py`:
   ```python
   def _get_embeddings():
       if settings.embedding_provider == "openai":
           return OpenAIEmbeddings()
       return OllamaEmbeddings(...)
   ```

## Adding Export/Import

1. **Export** — Serialize session directory to ZIP
2. **Import** — Unzip into VectorDB directory
3. **Add API endpoints**: `GET /sessions/{id}/export`, `POST /sessions/import`

## Adding Webhooks/Notifications

1. **Add webhook URL** to session config
2. **Emit events** from `search_service.py` during ingestion
3. **POST to webhook** on completion or error

## Graph Extensions

The LangGraph workflow can be extended by:
1. Adding new nodes in `backend/rag/nodes.py`
2. Registering them in `backend/rag/graph.py`
3. Adding conditional edges for routing

Example: Add a "summarize" node that runs after generation:
```python
workflow.add_node("summarize", summarize_node)
workflow.add_edge("generate_answer", "summarize")
workflow.add_edge("summarize", END)
```
