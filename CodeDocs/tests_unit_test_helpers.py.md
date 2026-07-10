# Documentation: `tests/unit/test_helpers.py`

## File Purpose Summary

This file contains **unit tests for general-purpose helper utility functions** in `backend/utils/helpers.py`. It tests topic name sanitization, URL validation, PDF URL detection, timestamp generation, and session directory name formatting. These utilities support session management, web crawling, and filesystem operations.

---

## Imports

| Line | Code | Explanation |
|------|------|-------------|
| 1 | `"""Unit tests for helper utilities."""` | Module docstring. |
| 4–9 | `from backend.utils.helpers import (...)` | Imports five helper functions: `format_session_dirname`, `generate_timestamp`, `is_pdf_url`, `sanitize_topic_name`, `validate_url`. |

---

## Test Class: `TestSanitizeTopicName`

**Purpose:** Tests `sanitize_topic_name()` which converts user-provided topic names into filesystem-safe strings.

### `test_basic_topic`

- `assert sanitize_topic_name("Machine Learning") == "Machine_Learning"` — Spaces replaced with underscores.

### `test_special_characters`

- Input: `"AI & ML: The Future!"` — contains `&`, `:`, `!`.
- Asserts none of those characters appear in the result.

**What is tested:** Special character stripping for filesystem safety.

### `test_truncates_long_names`

- Creates 200-character input, verifies output is ≤ 100 chars.

**What is tested:** Length capping to prevent overly long directory names.

### `test_strips_whitespace`

- Input `"  test  "` → output `"test"`.

**What is tested:** Whitespace trimming.

### `test_multiple_spaces`

- Input `"hello   world"` → output `"hello_world"`.

**What is tested:** Multiple consecutive spaces collapse to single underscore.

---

## Test Class: `TestValidateUrl`

**Purpose:** Tests `validate_url()` which checks whether a string is a valid HTTP/HTTPS URL.

### `test_valid_http`
- `"http://example.com"` → `True`. Standard HTTP accepted.

### `test_valid_https`
- `"https://example.com/path"` → `True`. HTTPS with path accepted.

### `test_invalid_no_scheme`
- `"example.com"` → `False`. Missing scheme rejected.

### `test_invalid_ftp`
- `"ftp://example.com"` → `False`. Non-HTTP schemes rejected.

### `test_invalid_empty`
- `""` → `False`. Empty string rejected.

### `test_invalid_just_scheme`
- `"http://"` → `False`. Scheme without hostname rejected.

---

## Test Class: `TestIsPdfUrl`

**Purpose:** Tests `is_pdf_url()` which detects whether a URL points to a PDF file. Used to trigger special PDF download/parsing logic.

### `test_pdf_extension`
- `"https://example.com/doc.pdf"` → `True`.

### `test_pdf_uppercase`
- `"https://example.com/doc.PDF"` → `True`. Case-insensitive.

### `test_not_pdf`
- `"https://example.com/page.html"` → `False`.

### `test_pdf_in_path_not_extension`
- `"https://example.com/pdf/page"` → `False`. Word "pdf" in path (not extension) doesn't trigger detection.

---

## Test Class: `TestGenerateTimestamp`

**Purpose:** Tests `generate_timestamp()` which creates formatted timestamp strings for session naming.

### `test_format`

- `assert len(result) == 15` — Format `YYYYMMDD_HHMMSS` = 8 + 1 + 6 = 15 characters.
- `assert result[8] == "_"` — Underscore separator at position 8.

---

## Test Class: `TestFormatSessionDirname`

**Purpose:** Tests `format_session_dirname()` which combines sanitized topic + timestamp for unique directory names.

### `test_includes_topic_and_timestamp`

- `result = format_session_dirname("My Topic")` — Creates directory name.
- `assert result.startswith("My_Topic_")` — Topic sanitized and prefixed.
- `assert len(result) > len("My_Topic_")` — Timestamp suffix appended.

### `test_sanitizes_special_chars`

- Input `"AI/ML & Data!"` — filesystem-unsafe characters.
- Asserts `/` and `&` not in result.

**What is tested:** Sanitization + timestamp composition works together.

---

## Design Notes

- **No fixtures needed:** All functions are pure utilities with no external state.
- **Boundary testing:** Tests cover edge cases (empty strings, long strings, whitespace, case).
- **Safety focus:** Most tests verify outputs are safe for filesystem and URL usage.
