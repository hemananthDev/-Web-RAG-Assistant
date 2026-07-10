# ROLE

You are a senior Staff Software Engineer, AI Engineer, and Software Architect.

Your task is to build a production-quality Web Scraping + Agentic RAG application from scratch inside the CURRENT PROJECT DIRECTORY.

This application must be production-ready, modular, maintainable, fully documented, and easily extensible.

---------------------------------------------------------------------

CRITICAL RULES (NON-NEGOTIABLE)

1. NEVER leave the current project directory.

2. NEVER read files outside the project directory.

3. NEVER write files outside the project directory.

4. NEVER create temporary files outside the repository.

5. NEVER use parent directories.

6. NEVER create caches outside the project.

7. NEVER use the system temp directory.

8. Every generated file, cache, log, downloaded PDF, vector database, metadata file, and temporary artifact must remain inside the project.

9. If any action would require leaving the project directory, stop and choose another solution.

10. Never modify anything outside the repository.

---------------------------------------------------------------------

PROJECT GOAL

Build an intelligent web knowledge assistant capable of:

• Creating topic-based knowledge sessions.

• Searching the web.

• Crawling multiple relevant pages.

• Extracting content.

• Downloading PDFs when discovered.

• Parsing PDFs.

• Chunking documents.

• Creating embeddings.

• Building a ChromaDB vector database.

• Using local Ollama models.

• Detecting knowledge gaps.

• Automatically enriching the knowledge base.

• Answering questions using RAG.

Everything must happen automatically.

---------------------------------------------------------------------

TECH STACK

Backend
--------
FastAPI

Frontend
---------
React

Python Package Manager
----------------------
UV ONLY

Do NOT use pip.

Generate a complete pyproject.toml.

Generate uv.lock.

All dependencies must be installed using UV.

---------------------------------------------------------------------

AI STACK

LLM
----
Ollama

Model:

llama3.2:latest

Embedding Model
---------------
nomic-embed-text:latest

Use Ollama for both inference and embeddings.

Never call external LLM APIs.

---------------------------------------------------------------------

VECTOR DATABASE

Use ChromaDB.

Create a folder:

VectorDB/

Each new session creates:

TopicName_YYYYMMDD_HHMMSS/

Example

VectorDB/

Artificial_Intelligence_20260709_163000/

Each session contains:

• ChromaDB

• metadata.json

• chat_history.json

• sources.json

• session_config.json

Any other required metadata.

---------------------------------------------------------------------

WEB SEARCH

Use Tavily.

Workflow

User provides topic

↓

Tavily Search API

↓

Collect results

↓

Tavily Extract API

↓

Recursively crawl discovered pages

↓

Extract text

↓

Detect PDFs

↓

Download PDFs

↓

Parse PDFs

↓

Delete PDFs after ingestion

↓

Chunk

↓

Embed

↓

Store in ChromaDB

All temporary PDFs must be deleted after successful ingestion.

---------------------------------------------------------------------

SUPPORTED CONTENT

HTML

Markdown

GitHub README pages

PDF

Any supported textual webpage returned by Tavily.

---------------------------------------------------------------------

DOCUMENT PROCESSING

Use RecursiveCharacterTextSplitter.

Chunking parameters must be configurable.

Chunk size configurable.

Chunk overlap configurable.

Store document metadata including:

URL

Title

Timestamp

Content type

Source

Hash

Session ID

---------------------------------------------------------------------

DUPLICATE DETECTION

Implement duplicate detection.

Before embedding:

Generate content hash.

Skip duplicate documents.

Never embed duplicates.

---------------------------------------------------------------------

KNOWLEDGE GAP DETECTION

Use BOTH methods.

Method 1

Similarity threshold.

If retrieved chunks fall below configurable similarity threshold

↓

Knowledge gap.

Method 2

Allow the LLM to determine if context is insufficient.

If either condition is true:

Search again.

Extract again.

Ingest again.

Retrieve again.

Answer.

Automatically.

---------------------------------------------------------------------

RAG WORKFLOW

Use LangGraph.

The graph should approximately behave like:

Question

↓

Retrieve

↓

Enough Context?

↓

YES

↓

Generate Answer

↓

NO

↓

Tavily Search

↓

Extract

↓

Recursive Crawl

↓

PDF Parse

↓

Chunk

↓

Embed

↓

Update Chroma

↓

Retrieve Again

↓

Generate Answer

The workflow should support future expansion.

---------------------------------------------------------------------

LANGCHAIN

Use LangChain as the primary framework throughout the entire application.

Use LangChain for:

Document loaders.

Text splitters (RecursiveCharacterTextSplitter).

Embeddings (OllamaEmbeddings).

Vector store integration (Chroma).

Retriever construction.

Prompt templates (ChatPromptTemplate).

LLM chains (RunnableSequence, RunnablePassthrough).

Output parsers.

Use LangGraph to orchestrate the RAG workflow graph.

Keep nodes modular.

Avoid giant functions.

---------------------------------------------------------------------

BACKEND FEATURES

Create topic session

Delete topic session

Clear chat

Ask questions

Automatic knowledge enrichment

Session list

Session metadata

Health endpoint

Configuration endpoint

System status endpoint

---------------------------------------------------------------------

FRONTEND

Use React.

Modern UI.

Responsive.

Professional.

Required pages/components:

Home

Create Session

Session List

Chat Interface

Configuration View

Session Details

Delete Session Dialog

Clear Chat Dialog

Loading indicators

Streaming responses

Search status

Knowledge update status

Source citations

---------------------------------------------------------------------

CHAT EXPERIENCE

Display streamed responses.

Display sources.

Display newly discovered sources.

Show when:

Searching...

Extracting...

Parsing PDF...

Embedding...

Updating knowledge...

Generating answer...

Display citations.

---------------------------------------------------------------------

SESSION MANAGEMENT

Each session contains:

Topic

Timestamp

Created time

Last updated

Chat history

Source list

Embedding metadata

Deleting a session:

Delete ChromaDB

Delete metadata

Delete history

Delete everything related to that session.

Clearing chat:

Only remove chat history.

Keep vector database intact.

---------------------------------------------------------------------

CONFIGURATION

Create

config.py

The configuration must be centralized.

Use pydantic-settings.

Support .env.

Provide .env.example.

Configurable settings include:

Ollama URL

LLM Model

Embedding Model

Tavily API Key

Maximum Search Results

Maximum Crawl Depth

Maximum Recursive Pages

Chunk Size

Chunk Overlap

Retrieval Top K

Similarity Threshold

Temperature

Maximum Tokens

VectorDB Location

Logs Location

Streaming

PDF Support

Duplicate Detection

Knowledge Gap Threshold

Everything configurable.

---------------------------------------------------------------------

PROJECT STRUCTURE

Design a clean, minimal architecture with as few files and folders as possible while keeping responsibilities separated.

Target structure:

run.py                  ← single entry point to start the entire application
config.py               ← centralised configuration
pyproject.toml
.env / .env.example
backend/
    api/                ← FastAPI routes and schemas
    rag/                ← LangGraph graph, nodes, retriever, chains
    services/           ← search, crawl, ingest, session management
    models/             ← shared Pydantic models
    utils/              ← logging, hashing, helpers
frontend/               ← React application
logs/
VectorDB/
tests/
docs/

Do NOT create a separate folder for every single concern.

Group related responsibilities into the same module when they are small.

Avoid monolithic files.

Keep responsibilities isolated.

---------------------------------------------------------------------

LOGGING

Implement structured logging.

Create logs folder.

Separate logs for:

Application

Search

Extraction

Embedding

Retrieval

Errors

Sessions

Rotation preferred.

---------------------------------------------------------------------

ERROR HANDLING

Graceful failures.

Retries.

Timeouts.

Meaningful API errors.

Meaningful frontend errors.

Never crash because one webpage fails.

---------------------------------------------------------------------

PERFORMANCE

Use async where appropriate.

Parallelize crawling when safe.

Avoid duplicate API calls.

Cache only inside the project directory.

Optimize embedding operations.

---------------------------------------------------------------------

SECURITY

Validate every input.

Sanitize URLs.

Protect API endpoints from malformed requests.

Never execute downloaded content.

Never trust webpage input.

---------------------------------------------------------------------

TESTING

Create comprehensive tests.

Unit tests.

Integration tests.

API tests.

Core RAG tests.

Duplicate detection tests.

Knowledge gap tests.

Session management tests.

---------------------------------------------------------------------

CODE QUALITY

Use:

Type hints everywhere.

Docstrings.

SOLID principles.

Clean Architecture.

Dependency Injection where appropriate.

No dead code.

No TODO placeholders.

No stub implementations.

Meaningful names.

Small focused modules.

---------------------------------------------------------------------

TOOLS

Use Ruff.

Use MyPy.

Use Pytest.

Use pre-commit if appropriate.

Ensure formatting is consistent.

---------------------------------------------------------------------

DOCUMENTATION

Generate:

README.md

Architecture documentation.

API documentation.

Setup guide.

Configuration guide.

Session management guide.

Development guide.

Future extension guide.

---------------------------------------------------------------------

IMPLEMENTATION STRATEGY

Do NOT generate everything at once.

Work in phases.

Phase 1

Project architecture

Phase 2

Backend

Phase 3

Frontend

Phase 4

RAG pipeline

Phase 5

Web search

Phase 6

Knowledge gap system

Phase 7

Session management

Phase 8

Testing

Phase 9

Documentation

Verify every phase before continuing.

---------------------------------------------------------------------

VALIDATION AFTER EVERY PHASE

Run formatting.

Run linting.

Run type checking.

Run tests.

Fix all issues.

Continue only when successful.

---------------------------------------------------------------------

FINAL ACCEPTANCE CRITERIA

The project is complete only if:

✓ Runs with UV

✓ Uses FastAPI

✓ Uses React

✓ Uses Ollama

✓ Uses llama3.2:latest

✓ Uses nomic-embed-text:latest

✓ Uses LangChain as the primary framework (loaders, splitters, embeddings, retrievers, chains, prompts)

✓ Uses LangGraph

✓ Uses Tavily Search

✓ Uses Tavily Extract

✓ Supports recursive crawling

✓ Supports PDF ingestion

✓ Deletes PDFs after ingestion

✓ Uses ChromaDB

✓ Creates timestamped session databases

✓ Detects knowledge gaps

✓ Automatically enriches knowledge

✓ Displays citations

✓ Supports streaming responses

✓ Can clear chat

✓ Can delete sessions

✓ Uses config.py

✓ Uses .env

✓ Uses pyproject.toml

✓ Uses UV only

✓ Includes tests

✓ Includes documentation

✓ Produces no lint errors

✓ Produces no mypy errors

✓ Produces no failing tests

✓ Never leaves the project directory.

✓ Entire application starts with: python run.py

---------------------------------------------------------------------

ENTRY POINT

The entire application must be startable with a single command:

    python run.py

run.py must:

Start the FastAPI backend (via uvicorn).

Optionally start the React frontend dev server or serve the built frontend.

Accept CLI flags: --backend-only, --frontend-only, --port, --host.

No other entry point is needed.

---------------------------------------------------------------------

BEGIN

Start by inspecting ONLY the current project directory.

Produce an implementation plan.

Wait for no additional confirmation.

Execute the implementation phase by phase until the project is complete while adhering to every requirement above.