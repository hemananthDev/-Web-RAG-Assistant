# Documentation: `backend/utils/hashing.py`

## File Purpose Summary

This module provides hashing utility functions used for **content deduplication** in the Web RAG Assistant. When web pages are crawled and their content is extracted, these hashes determine whether the same content or URL has already been processed, preventing redundant embeddings in the vector database.

Two hashing strategies are provided:
- **Content hashing** (SHA-256) — for detecting identical text content regardless of source URL.
- **URL hashing** (MD5) — for detecting duplicate URLs even with minor formatting differences.

---

## Line-by-Line Explanation

### Module Docstring & Imports

```python
"""Hashing utilities for duplicate content detection."""
```
Module-level docstring describing the file's purpose.

```python
import hashlib
```
Imports Python's `hashlib` module, which provides secure hash and message digest algorithms (SHA-256, MD5, etc.).

---

### `generate_content_hash()` Function

```python
def generate_content_hash(content: str) -> str:
    """Generate SHA-256 hash of content for duplicate detection.

    Args:
        content: Text content to hash.

    Returns:
        Hex digest of the content hash.
    """
```
Function signature with full Google-style docstring. Takes a string of text content and returns a hexadecimal hash string.

```python
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
```
- `content.encode("utf-8")` — Converts the string to bytes using UTF-8 encoding. `hashlib` operates on bytes, not strings.
- `hashlib.sha256(...)` — Creates a SHA-256 hash object. SHA-256 produces a 256-bit (32-byte) hash, yielding a 64-character hex string. Chosen for its collision resistance — it's astronomically unlikely that two different documents produce the same hash.
- `.hexdigest()` — Returns the hash as a lowercase hexadecimal string (e.g., `"a3f2b8c1..."`), which is easy to store and compare.

**Usage context**: Before embedding extracted web content, the system computes this hash and checks it against previously stored hashes. If a match is found, the content is skipped.

---

### `generate_url_hash()` Function

```python
def generate_url_hash(url: str) -> str:
    """Generate a hash for a URL for deduplication.

    Args:
        url: URL string to hash.

    Returns:
        Hex digest of the URL hash.
    """
```
Function signature with docstring. Takes a URL string and returns a hashed representation.

```python
    normalized = url.strip().lower().rstrip("/")
```
Normalizes the URL before hashing to catch trivial duplicates:
- `.strip()` — Removes leading/trailing whitespace.
- `.lower()` — Converts to lowercase (URLs are case-insensitive for scheme and host).
- `.rstrip("/")` — Removes trailing slashes so `https://example.com/` and `https://example.com` hash identically.

```python
    return hashlib.md5(normalized.encode("utf-8")).hexdigest()
```
- `hashlib.md5(...)` — Creates an MD5 hash (128-bit, 32-character hex string). MD5 is used here instead of SHA-256 because:
  - URL deduplication doesn't require cryptographic security (no adversarial input).
  - MD5 is faster and produces shorter hashes, which is sufficient for a lookup key.
  - Collision probability is acceptable for this use case.
- `.encode("utf-8")` — Converts the normalized string to bytes.
- `.hexdigest()` — Returns the 32-character hex representation.

**Usage context**: Before crawling a URL, the system checks if this URL hash already exists in the session's processed URLs set.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **Content-Addressable Storage** | Content is identified by its hash rather than its source location. Two identical documents from different URLs are recognized as duplicates. |
| **Normalization Before Hashing** | URL normalization (lowercase, strip, rstrip) ensures minor formatting variations don't defeat deduplication. |
| **Algorithm Selection by Purpose** | SHA-256 for content (collision resistance matters when comparing arbitrary text) vs. MD5 for URLs (speed matters, collision resistance less critical). |
| **Pure Functions** | Both functions are stateless, deterministic, and side-effect-free — ideal for utility functions. They're easy to test and reason about. |
| **Single Responsibility** | Each function handles exactly one concern: hash content or hash a URL. No mixing of concerns. |
| **Idempotency** | The same input always produces the same output, making these functions safe to call repeatedly without side effects. |
