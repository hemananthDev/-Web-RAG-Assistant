# Documentation: `backend/services/search_service.py`

## File Purpose Summary

This file implements the `SearchService` class, which orchestrates the full web search → content extraction → crawling → ingestion pipeline for the Web RAG Assistant. It is responsible for:

1. **Searching the web** using the Tavily API
2. **Extracting content** from discovered URLs (HTML and PDF)
3. **Recursively crawling** linked pages up to a configurable depth
4. **Deduplicating content** via hash-based detection
5. **Chunking and embedding** content into a ChromaDB vector store

This is the primary mechanism for building the knowledge base that powers RAG-based question answering.

---

## Line-by-Line Explanation

### Module Docstring & Imports

```python
"""Search service: Tavily search, extract, recursive crawl, PDF processing, and ingestion."""
```
Module-level docstring summarizing the file's four major capabilities.

```python
import asyncio
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin, urlparse
```
- `asyncio`: For concurrent URL extraction using `asyncio.gather`.
- `datetime` / `UTC`: Timezone-aware timestamps for source tracking.
- `Any`: Type hint for flexible JSON-like data structures.
- `urljoin` / `urlparse`: URL manipulation — resolving relative links and extracting domain info.

```python
import httpx
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from tavily import TavilyClient
```
- `httpx`: Async HTTP client for downloading PDFs.
- `PyMuPDFLoader`: LangChain loader for parsing PDF files using the PyMuPDF library.
- `Document`: LangChain's standard document class (holds `page_content` + `metadata`).
- `RecursiveCharacterTextSplitter`: LangChain's text chunking utility that splits on hierarchical separators.
- `TavilyClient`: Official Tavily SDK for web search and content extraction APIs.

```python
from backend.models.schemas import SourceInfo
from backend.rag.retriever import add_documents_to_store
from backend.services.session_manager import SessionManager
from backend.utils.hashing import generate_content_hash, generate_url_hash
from backend.utils.helpers import is_pdf_url, validate_url
from backend.utils.logging import get_logger
from config import PROJECT_ROOT, get_settings
```
- `SourceInfo`: Pydantic model for source metadata (URL, title, chunk count, etc.).
- `add_documents_to_store`: Function that adds LangChain `Document` objects to the session's ChromaDB collection.
- `SessionManager`: Used to persist source records to the session.
- `generate_content_hash` / `generate_url_hash`: Hash utilities for deduplication.
- `is_pdf_url` / `validate_url`: URL validation helpers.
- `get_logger`: Structured logging utility.
- `PROJECT_ROOT` / `get_settings`: Configuration access.

```python
logger = get_logger("search")
```
Creates a logger namespaced to "search" for filtering search-related log entries.

---

### Class Definition

```python
class SearchService:
    """Handles web search, content extraction, crawling, and ingestion."""
```
The main class implementing the search-to-ingestion pipeline. Each instance is scoped to a single session.

---

### `__init__`

```python
def __init__(self, session_id: str) -> None:
    """Initialize search service for a specific session."""
    self._settings = get_settings()
    self._session_id = session_id
    self._session_manager = SessionManager()
    self._processed_urls: set[str] = set()
    self._content_hashes: set[str] = set()
    self._pdf_dir = PROJECT_ROOT / "VectorDB" / session_id / "temp_pdfs"
```

| Line | Explanation |
|------|-------------|
| `self._settings = get_settings()` | Loads application configuration (API keys, limits, thresholds). |
| `self._session_id = session_id` | Binds this service instance to a specific knowledge session. |
| `self._session_manager = SessionManager()` | Creates a session manager to persist source records. |
| `self._processed_urls: set[str] = set()` | Tracks already-visited URLs within this pipeline run to avoid re-crawling. |
| `self._content_hashes: set[str] = set()` | Tracks content hashes for **deduplication** — prevents embedding the same content twice. |
| `self._pdf_dir = PROJECT_ROOT / "VectorDB" / session_id / "temp_pdfs"` | Temporary directory for downloaded PDFs (cleaned up after processing). |

---

### `search_and_ingest`

```python
async def search_and_ingest(self, query: str) -> list[SourceInfo]:
    """Execute the full search → extract → crawl → ingest pipeline."""
    new_sources: list[SourceInfo] = []
```
Entry point for the entire pipeline. Returns a list of successfully ingested sources.

```python
    # Step 1: Tavily Search
    logger.info("Searching for: %s", query)
    search_results = self._tavily_search(query)

    if not search_results:
        logger.warning("No search results found for: %s", query)
        return new_sources
```
- Performs web search via Tavily API.
- Returns early if no results are found (avoids pointless extraction attempts).

```python
    # Step 2: Tavily Extract on result URLs
    urls_to_extract = [r["url"] for r in search_results if validate_url(r.get("url", ""))]
    logger.info("Extracting content from %d URLs", len(urls_to_extract))

    extracted_content = await self._extract_and_crawl(urls_to_extract)
```
- Extracts valid URLs from search results.
- Passes them to the extraction and crawling pipeline (async for parallelism).

```python
    # Step 3: Process and ingest content
    if extracted_content:
        sources = await self._ingest_content(extracted_content)
        new_sources.extend(sources)

    logger.info("Ingested %d new sources", len(new_sources))
    return new_sources
```
- Chunks, embeds, and stores extracted content if any was retrieved.
- Returns the list of newly created source records.

---

### `_tavily_search`

```python
def _tavily_search(self, query: str) -> list[dict[str, Any]]:
    """Perform Tavily search."""
    try:
        client = TavilyClient(api_key=self._settings.tavily_api_key)
        response = client.search(
            query=query,
            max_results=self._settings.max_search_results,
            include_raw_content=True,
        )
        return response.get("results", [])
    except Exception as e:
        logger.error("Tavily search failed: %s", e)
        return []
```
- Creates a Tavily client with the configured API key.
- Requests search results with `include_raw_content=True` to get full page text (not just snippets).
- `max_results` is configurable via settings.
- **Graceful degradation**: Returns empty list on any failure rather than crashing the pipeline.
- Note: This is synchronous (Tavily SDK doesn't provide async), called from an async method.

---

### `_extract_and_crawl`

```python
async def _extract_and_crawl(
    self, urls: list[str]
) -> list[dict[str, Any]]:
    """Extract content from URLs and recursively crawl discovered links."""
    all_content: list[dict[str, Any]] = []
    urls_to_process = list(urls[:self._settings.max_recursive_pages])
```
- Initializes the content accumulator.
- Limits initial URLs to `max_recursive_pages` to prevent unbounded crawling.

```python
    depth = 0
    while urls_to_process and depth < self._settings.max_crawl_depth:
        next_level_urls: list[str] = []
```
**Breadth-First Search (BFS) crawling pattern**: Processes URLs level by level, up to `max_crawl_depth` levels deep.

```python
        # Process current level in parallel
        tasks = [
            self._extract_single_url(url)
            for url in urls_to_process
            if url not in self._processed_urls
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)
```
- Creates async tasks for all unprocessed URLs at the current level.
- `asyncio.gather` executes them **concurrently** for performance.
- `return_exceptions=True` prevents one failed URL from canceling all others.

```python
        for result in results:
            if isinstance(result, Exception):
                logger.warning("Extraction failed: %s", result)
                continue
            if result is None:
                continue

            all_content.append(result)

            # Collect URLs from content for next crawl level
            if depth < self._settings.max_crawl_depth - 1:
                discovered = result.get("discovered_urls", [])
                next_level_urls.extend(discovered)
```
- Filters out exceptions and `None` results (failed extractions).
- Accumulates successful extractions.
- Collects discovered URLs for the next crawl level (only if not at max depth).

```python
        # Prepare next level
        urls_to_process = [
            u for u in next_level_urls
            if u not in self._processed_urls
            and validate_url(u)
        ][:self._settings.max_recursive_pages - len(all_content)]

        depth += 1

    return all_content
```
- Filters next-level URLs: removes already-processed and invalid ones.
- **Budget limiting**: Caps total pages by subtracting already-collected content from the max.
- Increments depth and continues the BFS loop.

---

### `_extract_single_url`

```python
async def _extract_single_url(self, url: str) -> dict[str, Any] | None:
    """Extract content from a single URL."""
    if url in self._processed_urls:
        return None

    self._processed_urls.add(url)
    generate_url_hash(url)
```
- **Deduplication guard**: Skips if already processed (race condition protection since gather is concurrent).
- Marks URL as processed immediately to prevent parallel duplicates.
- Generates URL hash (side effect — likely for tracking/caching, though the return value is unused here).

```python
    try:
        # Handle PDF URLs
        if is_pdf_url(url) and self._settings.pdf_support:
            return await self._process_pdf(url)

        # Use Tavily Extract for text content
        content = self._tavily_extract(url)
        if not content:
            return None

        return {
            "url": url,
            "title": content.get("title", urlparse(url).netloc),
            "content": content.get("raw_content", content.get("text", "")),
            "content_type": "html",
            "discovered_urls": self._extract_urls_from_content(
                content.get("raw_content", ""), url
            ),
        }
    except Exception as e:
        logger.warning("Failed to extract %s: %s", url, e)
        return None
```
- **Strategy pattern**: Routes PDFs to a dedicated processor, HTML to Tavily Extract.
- Falls back to domain name if no title is found.
- Prefers `raw_content` over `text` for richer content.
- Extracts hyperlinks from the content for recursive crawling.
- Wraps everything in try/except for resilience.

---

### `_tavily_extract`

```python
def _tavily_extract(self, url: str) -> dict[str, Any] | None:
    """Use Tavily Extract API for a single URL."""
    try:
        client = TavilyClient(api_key=self._settings.tavily_api_key)
        response = client.extract(urls=[url])
        results = response.get("results", [])
        if results:
            return results[0]
        return None
    except Exception as e:
        logger.warning("Tavily extract failed for %s: %s", url, e)
        return None
```
- Uses Tavily's dedicated extraction endpoint (different from search — it renders and parses a specific URL).
- Returns the first result or `None`.
- Creates a new client per call (stateless, no connection pooling concern for Tavily SDK).

---

### `_process_pdf`

```python
async def _process_pdf(self, url: str) -> dict[str, Any] | None:
    """Download, parse, and delete a PDF."""
    self._pdf_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = self._pdf_dir / f"{generate_url_hash(url)}.pdf"
```
- Creates temporary PDF directory if needed.
- Uses URL hash as filename to avoid path issues with complex URL characters.

```python
    try:
        # Download PDF
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, follow_redirects=True)
            if response.status_code != 200:
                return None
            pdf_path.write_bytes(response.content)
```
- Downloads the PDF asynchronously with a 30-second timeout.
- Follows redirects (common for PDF hosting services).
- Writes raw bytes to disk (PDFs must be processed from files by PyMuPDF).

```python
        # Parse PDF using LangChain loader
        loader = PyMuPDFLoader(str(pdf_path))
        pages = loader.load()
        content = "\n\n".join(page.page_content for page in pages)
```
- Uses LangChain's `PyMuPDFLoader` for PDF text extraction.
- Joins all pages with double newlines to preserve document structure.

```python
        return {
            "url": url,
            "title": pdf_path.stem,
            "content": content,
            "content_type": "pdf",
            "discovered_urls": [],
        }
    except Exception as e:
        logger.error("PDF processing failed for %s: %s", url, e)
        return None
    finally:
        # Always delete the PDF after processing
        if pdf_path.exists():
            pdf_path.unlink()
            logger.info("Deleted temporary PDF: %s", pdf_path.name)
```
- Returns content with `content_type: "pdf"` and no discovered URLs (PDFs don't have crawlable links).
- **`finally` block** ensures temporary PDF is always deleted, even on exceptions — prevents disk space leaks.
- Uses `pdf_path.unlink()` for single file deletion.

---

### `_ingest_content`

```python
async def _ingest_content(
    self, content_list: list[dict[str, Any]]
) -> list[SourceInfo]:
    """Chunk, embed, and store content in ChromaDB."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=self._settings.chunk_size,
        chunk_overlap=self._settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
```
- Creates a text splitter with configurable chunk size and overlap.
- **Hierarchical separators**: Tries to split on paragraph breaks first, then newlines, then sentences, then words, then characters — preserving semantic coherence.

```python
    all_documents: list[Document] = []
    sources: list[SourceInfo] = []

    for content in content_list:
        text = content.get("content", "")
        if not text.strip():
            continue
```
Iterates through extracted content, skipping empty entries.

```python
        # Duplicate detection
        if self._settings.duplicate_detection:
            content_hash = generate_content_hash(text)
            if content_hash in self._content_hashes:
                logger.debug("Skipping duplicate: %s", content["url"])
                continue
            self._content_hashes.add(content_hash)
```
- **Content-based deduplication**: Hashes the full text content.
- If the same content was already processed (possibly from a different URL), it's skipped.
- This is a configurable feature (can be disabled via settings).
- Prevents redundant embeddings that would waste vector store space and dilute retrieval quality.

```python
        # Chunk the content
        chunks = text_splitter.split_text(text)
        if not chunks:
            continue
```
Splits the text into chunks. Skips if splitting produces nothing (very short content).

```python
        now = datetime.now(UTC)
        metadata = {
            "url": content["url"],
            "title": content.get("title", ""),
            "content_type": content.get("content_type", "html"),
            "timestamp": now.isoformat(),
            "session_id": self._session_id,
            "source_hash": generate_content_hash(text),
            "chunk_count": len(chunks),
        }
```
Builds metadata that will be stored with each chunk in the vector store. This metadata enables:
- Source attribution in answers
- Filtering by content type
- Session isolation
- Deduplication verification

```python
        # Create LangChain documents
        documents = [
            Document(page_content=chunk, metadata={**metadata, "chunk_index": i})
            for i, chunk in enumerate(chunks)
        ]
        all_documents.extend(documents)
```
- Creates `Document` objects with the chunk text and metadata.
- Each chunk gets a `chunk_index` for ordering/debugging.
- Uses `{**metadata, "chunk_index": i}` to create a new dict per chunk (avoids shared mutable reference).

```python
        source_info = SourceInfo(
            url=content["url"],
            title=content.get("title", ""),
            content_type=content.get("content_type", "html"),
            timestamp=now,
            chunk_count=len(chunks),
        )
        sources.append(source_info)

        # Track source in session
        self._session_manager.add_source(self._session_id, source_info)
```
- Creates a `SourceInfo` record for the ingested source.
- Persists it to the session's `sources.json` file via the session manager.

```python
    # Add all documents to vector store
    if all_documents:
        add_documents_to_store(self._session_id, all_documents)
        logger.info(
            "Added %d chunks from %d sources to vector store",
            len(all_documents),
            len(sources),
        )

    return sources
```
- **Batch insertion**: Adds all documents to ChromaDB in one call for efficiency (rather than per-source).
- Logs the total chunks and sources for monitoring.

---

### `_extract_urls_from_content`

```python
def _extract_urls_from_content(
    self, content: str, base_url: str
) -> list[str]:
    """Extract valid URLs from HTML content for recursive crawling."""
    import re

    url_pattern = re.compile(r'href=["\']([^"\']+)["\']')
    matches = url_pattern.findall(content)
```
- **Lazy import**: `re` is imported inside the method (likely to avoid top-level import for a rarely-used module, though `re` is stdlib — this may be a style choice).
- Uses regex to extract `href` attribute values from HTML content.
- Pattern matches both single and double quoted attribute values.

```python
    urls: list[str] = []
    for match in matches:
        # Resolve relative URLs
        full_url = urljoin(base_url, match)
        if validate_url(full_url) and full_url not in self._processed_urls:
            urls.append(full_url)

    return urls[:20]  # Limit discovered URLs
```
- Resolves relative URLs (e.g., `/about` → `https://example.com/about`) using the base URL.
- Filters out invalid URLs and already-processed ones.
- **Hard limit of 20** discovered URLs per page to prevent link explosion.

---

### `_cleanup`

```python
def _cleanup(self) -> None:
    """Clean up temporary PDF directory."""
    if self._pdf_dir.exists():
        import shutil

        shutil.rmtree(self._pdf_dir, ignore_errors=True)
```
- Removes the entire temporary PDF directory.
- `ignore_errors=True` ensures cleanup doesn't fail even if files are locked or already deleted.
- Called in the `finally` block of the convenience function.

---

### Module-Level Convenience Function

```python
async def search_and_ingest(session_id: str, query: str) -> list[SourceInfo]:
    """Convenience function to search and ingest content for a session."""
    service = SearchService(session_id)
    try:
        return await service.search_and_ingest(query)
    finally:
        service._cleanup()
```
- **Factory function pattern**: Creates a `SearchService`, runs the pipeline, and ensures cleanup.
- The `finally` block guarantees cleanup runs even if the pipeline raises an exception.
- Provides a simple functional interface for callers who don't need to manage the service lifecycle.

---

## Key Concepts and Design Patterns

| Pattern | Application |
|---------|-------------|
| **Pipeline Pattern** | `search_and_ingest` orchestrates a multi-stage pipeline: search → extract → crawl → chunk → embed → store. |
| **Breadth-First Search (BFS)** | `_extract_and_crawl` crawls links level by level with depth limiting, preventing infinite recursion. |
| **Async Concurrency** | `asyncio.gather` processes multiple URLs in parallel for performance. |
| **Graceful Degradation** | Every external call (Tavily, HTTP, PDF parsing) is wrapped in try/except — individual failures don't crash the pipeline. |
| **Content Deduplication** | Hash-based duplicate detection prevents redundant embeddings in the vector store. |
| **Strategy Pattern** | URL handling branches between PDF processing and HTML extraction based on URL characteristics. |
| **Resource Cleanup (RAII-style)** | `finally` blocks ensure temporary PDFs and directories are always cleaned up. |
| **Budget/Rate Limiting** | Multiple configurable limits: `max_search_results`, `max_recursive_pages`, `max_crawl_depth`, and hard-coded URL-per-page cap (20). |
| **Separation of Concerns** | Search service handles acquisition; session manager handles persistence; retriever handles vector storage. |
| **Batch Operations** | Documents are accumulated and added to the vector store in a single batch call for efficiency. |
| **Configurable Behavior** | Nearly all limits and thresholds are driven by settings, enabling tuning without code changes. |
| **Lazy Imports** | `re` and `shutil` are imported inside methods where they're used infrequently. |
| **Immutable Metadata Spreading** | `{**metadata, "chunk_index": i}` creates fresh dicts per document, avoiding shared mutable state bugs. |
