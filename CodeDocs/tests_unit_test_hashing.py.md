# Documentation: `tests/unit/test_hashing.py`

## File Purpose Summary

This file contains **unit tests for the hashing utility functions** in `backend/utils/hashing.py`. It verifies content hashing (SHA-256) and URL hashing behavior, including normalization rules like case-insensitivity, trailing slash handling, and whitespace stripping. These hashing functions are used for **content deduplication** — preventing the same web content from being embedded multiple times into the vector database.

---

## Imports

| Line | Code | Explanation |
|------|------|-------------|
| 1 | `"""Unit tests for hashing utilities."""` | Module docstring. |
| 4 | `from backend.utils.hashing import generate_content_hash, generate_url_hash` | Imports the two functions under test. |

---

## Test Class: `TestContentHash`

**Purpose:** Tests `generate_content_hash()` which produces a SHA-256 hash of text content for deduplication.

### `test_returns_hex_string`

- `result = generate_content_hash("test content")` — Generates a hash of the string.
- `assert all(c in "0123456789abcdef" for c in result)` — Verifies every character is a valid hexadecimal digit.

**What is tested:** Output format validity.

### `test_consistent_for_same_input`

- `h1 = generate_content_hash("hello world")` — First hash computation.
- `h2 = generate_content_hash("hello world")` — Second with identical input.
- `assert h1 == h2` — Same input always produces same output (determinism).

**What is tested:** Hash determinism, essential for deduplication.

### `test_different_for_different_input`

- Hashes `"hello"` and `"world"` separately.
- `assert h1 != h2` — Different inputs produce different outputs.

**What is tested:** Collision resistance.

### `test_sha256_length`

- `assert len(result) == 64` — SHA-256 = 256 bits = 32 bytes = 64 hex characters.

**What is tested:** Correct algorithm (SHA-256) is in use, verified by output length.

### `test_empty_string`

- `result = generate_content_hash("")` — Hash of empty string (edge case).
- `assert len(result) == 64` — Empty input still produces a valid hash.

**What is tested:** Edge case — function handles empty input gracefully.

---

## Test Class: `TestUrlHash`

**Purpose:** Tests `generate_url_hash()` which normalizes URLs before hashing, ensuring semantically identical URLs produce the same hash.

### `test_normalizes_trailing_slash`

- Hashes `"https://example.com/path/"` and `"https://example.com/path"`.
- `assert h1 == h2` — Trailing slash is stripped before hashing.

**What is tested:** URL normalization — same resource with/without trailing slash deduplicates correctly.

### `test_case_insensitive`

- Hashes `"HTTPS://EXAMPLE.COM"` and `"https://example.com"`.
- `assert h1 == h2` — Case is normalized before hashing.

**What is tested:** Case-insensitive comparison (HTTP schemes/domains are case-insensitive per RFC).

### `test_strips_whitespace`

- Hashes `"  https://example.com  "` and `"https://example.com"`.
- `assert h1 == h2` — Leading/trailing whitespace is stripped.

**What is tested:** Robustness against whitespace in URL inputs.

### `test_different_urls_different_hash`

- Hashes `"https://example.com"` and `"https://other.com"`.
- `assert h1 != h2` — Genuinely different URLs stay distinguishable.

**What is tested:** Hash uniqueness for different URLs.

---

## Design Notes

- **No fixtures needed:** Pure functions with no external dependencies.
- **Deduplication focus:** These hashes power content deduplication in ChromaDB.
- **Normalization testing:** URL tests verify rules (case, whitespace, trailing slash) that prevent false-negative deduplication.
