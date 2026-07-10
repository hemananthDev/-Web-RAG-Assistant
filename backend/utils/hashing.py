"""Hashing utilities for duplicate content detection."""

import hashlib


def generate_content_hash(content: str) -> str:
    """Generate SHA-256 hash of content for duplicate detection.

    Args:
        content: Text content to hash.

    Returns:
        Hex digest of the content hash.
    """
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def generate_url_hash(url: str) -> str:
    """Generate a hash for a URL for deduplication.

    Args:
        url: URL string to hash.

    Returns:
        Hex digest of the URL hash.
    """
    normalized = url.strip().lower().rstrip("/")
    return hashlib.md5(normalized.encode("utf-8")).hexdigest()
