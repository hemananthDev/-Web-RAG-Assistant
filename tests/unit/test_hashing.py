"""Unit tests for hashing utilities."""


from backend.utils.hashing import generate_content_hash, generate_url_hash


class TestContentHash:
    """Tests for content hash generation."""

    def test_returns_hex_string(self) -> None:
        """Hash should be a valid hex string."""
        result = generate_content_hash("test content")
        assert all(c in "0123456789abcdef" for c in result)

    def test_consistent_for_same_input(self) -> None:
        """Same input should produce same hash."""
        h1 = generate_content_hash("hello world")
        h2 = generate_content_hash("hello world")
        assert h1 == h2

    def test_different_for_different_input(self) -> None:
        """Different inputs should produce different hashes."""
        h1 = generate_content_hash("hello")
        h2 = generate_content_hash("world")
        assert h1 != h2

    def test_sha256_length(self) -> None:
        """SHA-256 produces a 64-character hex string."""
        result = generate_content_hash("test")
        assert len(result) == 64

    def test_empty_string(self) -> None:
        """Empty string should still produce valid hash."""
        result = generate_content_hash("")
        assert len(result) == 64


class TestUrlHash:
    """Tests for URL hash generation."""

    def test_normalizes_trailing_slash(self) -> None:
        """URLs with and without trailing slash should hash the same."""
        h1 = generate_url_hash("https://example.com/path/")
        h2 = generate_url_hash("https://example.com/path")
        assert h1 == h2

    def test_case_insensitive(self) -> None:
        """URL hashing should be case-insensitive."""
        h1 = generate_url_hash("HTTPS://EXAMPLE.COM")
        h2 = generate_url_hash("https://example.com")
        assert h1 == h2

    def test_strips_whitespace(self) -> None:
        """Leading/trailing whitespace should be stripped."""
        h1 = generate_url_hash("  https://example.com  ")
        h2 = generate_url_hash("https://example.com")
        assert h1 == h2

    def test_different_urls_different_hash(self) -> None:
        """Different URLs should produce different hashes."""
        h1 = generate_url_hash("https://example.com")
        h2 = generate_url_hash("https://other.com")
        assert h1 != h2
