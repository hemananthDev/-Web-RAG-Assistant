"""Unit tests for helper utilities."""


from backend.utils.helpers import (
    format_session_dirname,
    generate_timestamp,
    is_pdf_url,
    sanitize_topic_name,
    validate_url,
)


class TestSanitizeTopicName:
    """Tests for topic name sanitization."""

    def test_basic_topic(self) -> None:
        """Simple topic should just replace spaces."""
        assert sanitize_topic_name("Machine Learning") == "Machine_Learning"

    def test_special_characters(self) -> None:
        """Special characters should be removed."""
        result = sanitize_topic_name("AI & ML: The Future!")
        assert "&" not in result
        assert ":" not in result
        assert "!" not in result

    def test_truncates_long_names(self) -> None:
        """Names over 100 chars should be truncated."""
        long_name = "a" * 200
        result = sanitize_topic_name(long_name)
        assert len(result) <= 100

    def test_strips_whitespace(self) -> None:
        """Leading/trailing whitespace should be stripped."""
        result = sanitize_topic_name("  test  ")
        assert result == "test"

    def test_multiple_spaces(self) -> None:
        """Multiple consecutive spaces become single underscore."""
        result = sanitize_topic_name("hello   world")
        assert result == "hello_world"


class TestValidateUrl:
    """Tests for URL validation."""

    def test_valid_http(self) -> None:
        assert validate_url("http://example.com") is True

    def test_valid_https(self) -> None:
        assert validate_url("https://example.com/path") is True

    def test_invalid_no_scheme(self) -> None:
        assert validate_url("example.com") is False

    def test_invalid_ftp(self) -> None:
        assert validate_url("ftp://example.com") is False

    def test_invalid_empty(self) -> None:
        assert validate_url("") is False

    def test_invalid_just_scheme(self) -> None:
        assert validate_url("http://") is False


class TestIsPdfUrl:
    """Tests for PDF URL detection."""

    def test_pdf_extension(self) -> None:
        assert is_pdf_url("https://example.com/doc.pdf") is True

    def test_pdf_uppercase(self) -> None:
        assert is_pdf_url("https://example.com/doc.PDF") is True

    def test_not_pdf(self) -> None:
        assert is_pdf_url("https://example.com/page.html") is False

    def test_pdf_in_path_not_extension(self) -> None:
        assert is_pdf_url("https://example.com/pdf/page") is False


class TestGenerateTimestamp:
    """Tests for timestamp generation."""

    def test_format(self) -> None:
        """Timestamp should match YYYYMMDD_HHMMSS format."""
        result = generate_timestamp()
        assert len(result) == 15
        assert result[8] == "_"


class TestFormatSessionDirname:
    """Tests for session directory name formatting."""

    def test_includes_topic_and_timestamp(self) -> None:
        """Directory name should include sanitized topic and timestamp."""
        result = format_session_dirname("My Topic")
        assert result.startswith("My_Topic_")
        assert len(result) > len("My_Topic_")

    def test_sanitizes_special_chars(self) -> None:
        """Special characters in topic should be cleaned."""
        result = format_session_dirname("AI/ML & Data!")
        assert "/" not in result
        assert "&" not in result
