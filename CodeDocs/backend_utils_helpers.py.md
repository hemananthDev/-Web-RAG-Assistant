# Documentation: `backend/utils/helpers.py`

## File Purpose Summary

This module provides general-purpose helper utilities used across the Web RAG Assistant backend. It handles:

- **Timestamp generation** — For uniquely naming sessions and directories.
- **Topic name sanitization** — Making user input safe for filesystem use.
- **URL validation** — Ensuring URLs are well-formed before crawling.
- **PDF detection** — Identifying PDF URLs that require special processing.
- **Session directory naming** — Combining sanitized topics with timestamps.

These are pure utility functions with no application state or side effects (except reading the system clock).

---

## Line-by-Line Explanation

### Module Docstring & Imports

```python
"""General helper utilities."""
```
Module-level docstring.

```python
import re
from datetime import UTC, datetime
from urllib.parse import urlparse
```
- `re` — Regular expression module for pattern-based string manipulation.
- `UTC` — The UTC timezone constant (available since Python 3.11). Used to generate timezone-aware timestamps.
- `datetime` — Date and time manipulation class.
- `urlparse` — Parses URLs into their component parts (scheme, netloc, path, etc.).

---

### `generate_timestamp()` Function

```python
def generate_timestamp() -> str:
    """Generate a timestamp string in YYYYMMDD_HHMMSS format."""
    return datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
```
- `datetime.now(UTC)` — Gets the current date and time in UTC. Using `UTC` explicitly avoids ambiguity from local timezone differences across deployments.
- `.strftime("%Y%m%d_%H%M%S")` — Formats as `20260710_065557` — a compact, sortable, filesystem-safe string with no spaces or special characters.

**Usage**: Appended to session directory names for uniqueness and chronological ordering.

---

### `sanitize_topic_name()` Function

```python
def sanitize_topic_name(topic: str) -> str:
    """Sanitize a topic name for use as a directory name.

    Args:
        topic: Raw topic string from user input.

    Returns:
        Sanitized string safe for filesystem use.
    """
```
Takes arbitrary user input and produces a string safe for use as a filesystem directory name.

```python
    sanitized = re.sub(r"[^\w\s-]", "", topic)
```
- `r"[^\w\s-]"` — Matches any character that is NOT a word character (`\w` = `[a-zA-Z0-9_]`), whitespace (`\s`), or hyphen (`-`).
- `re.sub(..., "", topic)` — Removes all matched characters (replaces them with empty string).
- **Effect**: Strips punctuation, special characters, and anything that could cause filesystem issues (e.g., `/`, `\`, `:`, `*`, `?`, `<`, `>`, `|`).

```python
    sanitized = re.sub(r"\s+", "_", sanitized.strip())
```
- `.strip()` — Removes leading and trailing whitespace from the already-sanitized string.
- `re.sub(r"\s+", "_", ...)` — Replaces one or more consecutive whitespace characters with a single underscore. This converts "machine learning basics" → "machine_learning_basics".

```python
    return sanitized[:100]  # Limit length
```
- Truncates to 100 characters maximum. This prevents excessively long directory names that could hit filesystem path length limits (typically 255 chars for a single component on Linux/macOS).

---

### `validate_url()` Function

```python
def validate_url(url: str) -> bool:
    """Validate that a string is a proper URL.

    Args:
        url: URL string to validate.

    Returns:
        True if the URL is valid.
    """
```
Validates that a given string is a well-formed HTTP(S) URL.

```python
    try:
        result = urlparse(url)
```
- `urlparse(url)` — Parses the URL into a `ParseResult` named tuple with fields: `scheme`, `netloc`, `path`, `params`, `query`, `fragment`.
- Wrapped in `try` to catch any exceptions from malformed input.

```python
        return all([result.scheme in ("http", "https"), result.netloc])
```
- `result.scheme in ("http", "https")` — Ensures the URL uses HTTP or HTTPS (rejects `ftp://`, `file://`, empty schemes, etc.).
- `result.netloc` — Ensures there's a network location (domain name), e.g., `example.com`. An empty string is falsy.
- `all([...])` — Returns `True` only if both conditions are `True`.

```python
    except (ValueError, AttributeError):
        return False
```
- Catches `ValueError` (from malformed URL parsing) and `AttributeError` (if `url` is `None` or an unexpected type) and returns `False` instead of crashing.

---

### `is_pdf_url()` Function

```python
def is_pdf_url(url: str) -> bool:
    """Check if a URL points to a PDF file.

    Args:
        url: URL to check.

    Returns:
        True if the URL appears to be a PDF.
    """
```
Determines if a URL points to a PDF, which requires different extraction logic (PDF parser vs. HTML parser).

```python
    parsed = urlparse(url)
    return parsed.path.lower().endswith(".pdf")
```
- `urlparse(url).path` — Extracts just the path component (e.g., `/docs/report.pdf` from `https://example.com/docs/report.pdf?v=2`). This ignores query parameters and fragments.
- `.lower()` — Case-insensitive comparison (handles `.PDF`, `.Pdf`, etc.).
- `.endswith(".pdf")` — Simple suffix check.

**Limitation**: This is a heuristic. Some PDFs are served from URLs without `.pdf` extensions (e.g., behind a CDN or redirect). The application likely has additional content-type detection downstream.

---

### `format_session_dirname()` Function

```python
def format_session_dirname(topic: str) -> str:
    """Format a session directory name with topic and timestamp.

    Args:
        topic: Session topic name.

    Returns:
        Directory name in format TopicName_YYYYMMDD_HHMMSS.
    """
```
Composes a unique, descriptive directory name for a knowledge session.

```python
    sanitized = sanitize_topic_name(topic)
    timestamp = generate_timestamp()
    return f"{sanitized}_{timestamp}"
```
- Reuses `sanitize_topic_name()` to make the topic filesystem-safe.
- Reuses `generate_timestamp()` to append a UTC timestamp.
- Returns a combined string like `machine_learning_basics_20260710_065557`.

**Design note**: The timestamp suffix ensures uniqueness even when the same topic is used multiple times. Directory names sort chronologically due to the `YYYYMMDD_HHMMSS` format.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **Input Sanitization** | `sanitize_topic_name()` implements a whitelist approach — only allowing known-safe characters rather than trying to blacklist dangerous ones. This is more secure. |
| **Defense in Depth** | URL validation checks both scheme and netloc; exception handling provides a fallback. Multiple layers prevent bad data from propagating. |
| **Function Composition** | `format_session_dirname()` composes `sanitize_topic_name()` and `generate_timestamp()` — small, focused functions combined into higher-level behavior. |
| **Pure Functions** | All functions (except `generate_timestamp()` which reads the clock) are pure — same input always yields same output, no side effects. |
| **Fail-Safe Defaults** | `validate_url()` returns `False` on any exception rather than propagating errors. The system safely rejects invalid input. |
| **Truncation as Safety** | The 100-character limit in `sanitize_topic_name()` is a pragmatic safeguard against path-length filesystem limits. |
| **UTC-First Timestamps** | Using `UTC` explicitly avoids timezone ambiguity, ensuring consistent behavior regardless of server locale. |
| **Heuristic Detection** | `is_pdf_url()` uses a simple, fast heuristic (file extension check) appropriate for a first-pass filter, with the understanding that edge cases may exist. |
