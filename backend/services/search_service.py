"""Search service: Tavily search, extract, recursive crawl, PDF processing, and ingestion."""

import asyncio
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from tavily import TavilyClient

from backend.models.schemas import SourceInfo
from backend.rag.retriever import add_documents_to_store
from backend.services.session_manager import SessionManager
from backend.utils.hashing import generate_content_hash, generate_url_hash
from backend.utils.helpers import is_pdf_url, validate_url
from backend.utils.logging import get_logger
from config import PROJECT_ROOT, get_settings

logger = get_logger("search")


class SearchService:
    """Handles web search, content extraction, crawling, and ingestion."""

    def __init__(self, session_id: str) -> None:
        """Initialize search service for a specific session.

        Args:
            session_id: Session identifier.
        """
        self._settings = get_settings()
        self._session_id = session_id
        self._session_manager = SessionManager()
        self._processed_urls: set[str] = set()
        self._content_hashes: set[str] = set()
        self._pdf_dir = PROJECT_ROOT / "VectorDB" / session_id / "temp_pdfs"

    async def search_and_ingest(self, query: str) -> list[SourceInfo]:
        """Execute the full search → extract → crawl → ingest pipeline.

        Args:
            query: Search query.

        Returns:
            List of SourceInfo for newly ingested sources.
        """
        new_sources: list[SourceInfo] = []

        # Step 1: Tavily Search
        logger.info("Searching for: %s", query)
        search_results = self._tavily_search(query)

        if not search_results:
            logger.warning("No search results found for: %s", query)
            return new_sources

        # Step 2: Tavily Extract on result URLs
        urls_to_extract = [r["url"] for r in search_results if validate_url(r.get("url", ""))]
        logger.info("Extracting content from %d URLs", len(urls_to_extract))

        extracted_content = await self._extract_and_crawl(urls_to_extract)

        # Step 3: Process and ingest content
        if extracted_content:
            sources = await self._ingest_content(extracted_content)
            new_sources.extend(sources)

        logger.info("Ingested %d new sources", len(new_sources))
        return new_sources

    def _tavily_search(self, query: str) -> list[dict[str, Any]]:
        """Perform Tavily search.

        Args:
            query: Search query.

        Returns:
            List of search result dicts with url, title, content.
        """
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

    async def _extract_and_crawl(
        self, urls: list[str]
    ) -> list[dict[str, Any]]:
        """Extract content from URLs and recursively crawl discovered links.

        Args:
            urls: List of URLs to extract content from.

        Returns:
            List of content dicts with url, title, content, content_type.
        """
        all_content: list[dict[str, Any]] = []
        urls_to_process = list(urls[:self._settings.max_recursive_pages])

        depth = 0
        while urls_to_process and depth < self._settings.max_crawl_depth:
            next_level_urls: list[str] = []

            # Process current level in parallel
            tasks = [
                self._extract_single_url(url)
                for url in urls_to_process
                if url not in self._processed_urls
            ]

            results = await asyncio.gather(*tasks, return_exceptions=True)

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

            # Prepare next level
            urls_to_process = [
                u for u in next_level_urls
                if u not in self._processed_urls
                and validate_url(u)
            ][:self._settings.max_recursive_pages - len(all_content)]

            depth += 1

        return all_content

    async def _extract_single_url(self, url: str) -> dict[str, Any] | None:
        """Extract content from a single URL.

        Args:
            url: URL to extract from.

        Returns:
            Content dict or None if extraction fails.
        """
        if url in self._processed_urls:
            return None

        self._processed_urls.add(url)
        generate_url_hash(url)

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

    def _tavily_extract(self, url: str) -> dict[str, Any] | None:
        """Use Tavily Extract API for a single URL.

        Args:
            url: URL to extract.

        Returns:
            Extracted content dict or None.
        """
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

    async def _process_pdf(self, url: str) -> dict[str, Any] | None:
        """Download, parse, and delete a PDF.

        Args:
            url: PDF URL.

        Returns:
            Content dict or None.
        """
        self._pdf_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = self._pdf_dir / f"{generate_url_hash(url)}.pdf"

        try:
            # Download PDF
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, follow_redirects=True)
                if response.status_code != 200:
                    return None
                pdf_path.write_bytes(response.content)

            # Parse PDF using LangChain loader
            loader = PyMuPDFLoader(str(pdf_path))
            pages = loader.load()
            content = "\n\n".join(page.page_content for page in pages)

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

    async def _ingest_content(
        self, content_list: list[dict[str, Any]]
    ) -> list[SourceInfo]:
        """Chunk, embed, and store content in ChromaDB.

        Args:
            content_list: List of content dicts to ingest.

        Returns:
            List of SourceInfo for ingested sources.
        """
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self._settings.chunk_size,
            chunk_overlap=self._settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

        all_documents: list[Document] = []
        sources: list[SourceInfo] = []

        for content in content_list:
            text = content.get("content", "")
            if not text.strip():
                continue

            # Duplicate detection
            if self._settings.duplicate_detection:
                content_hash = generate_content_hash(text)
                if content_hash in self._content_hashes:
                    logger.debug("Skipping duplicate: %s", content["url"])
                    continue
                self._content_hashes.add(content_hash)

            # Chunk the content
            chunks = text_splitter.split_text(text)
            if not chunks:
                continue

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

            # Create LangChain documents
            documents = [
                Document(page_content=chunk, metadata={**metadata, "chunk_index": i})
                for i, chunk in enumerate(chunks)
            ]
            all_documents.extend(documents)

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

        # Add all documents to vector store
        if all_documents:
            add_documents_to_store(self._session_id, all_documents)
            logger.info(
                "Added %d chunks from %d sources to vector store",
                len(all_documents),
                len(sources),
            )

        return sources

    def _extract_urls_from_content(
        self, content: str, base_url: str
    ) -> list[str]:
        """Extract valid URLs from HTML content for recursive crawling.

        Args:
            content: Raw content text.
            base_url: Base URL for resolving relative links.

        Returns:
            List of discovered URLs.
        """
        import re

        url_pattern = re.compile(r'href=["\']([^"\']+)["\']')
        matches = url_pattern.findall(content)

        urls: list[str] = []
        for match in matches:
            # Resolve relative URLs
            full_url = urljoin(base_url, match)
            if validate_url(full_url) and full_url not in self._processed_urls:
                urls.append(full_url)

        return urls[:20]  # Limit discovered URLs

    def _cleanup(self) -> None:
        """Clean up temporary PDF directory."""
        if self._pdf_dir.exists():
            import shutil

            shutil.rmtree(self._pdf_dir, ignore_errors=True)


async def search_and_ingest(session_id: str, query: str) -> list[SourceInfo]:
    """Convenience function to search and ingest content for a session.

    Args:
        session_id: Session identifier.
        query: Search query.

    Returns:
        List of newly ingested SourceInfo.
    """
    service = SearchService(session_id)
    try:
        return await service.search_and_ingest(query)
    finally:
        service._cleanup()
