"""General helper utilities."""

import re
from datetime import UTC, datetime
from urllib.parse import urlparse


def generate_timestamp() -> str:
    """Generate a timestamp string in YYYYMMDD_HHMMSS format."""
    return datetime.now(UTC).strftime("%Y%m%d_%H%M%S")


def sanitize_topic_name(topic: str) -> str:
    """Sanitize a topic name for use as a directory name.

    Args:
        topic: Raw topic string from user input.

    Returns:
        Sanitized string safe for filesystem use.
    """
    sanitized = re.sub(r"[^\w\s-]", "", topic)
    sanitized = re.sub(r"\s+", "_", sanitized.strip())
    return sanitized[:100]  # Limit length


def validate_url(url: str) -> bool:
    """Validate that a string is a proper URL.

    Args:
        url: URL string to validate.

    Returns:
        True if the URL is valid.
    """
    try:
        result = urlparse(url)
        return all([result.scheme in ("http", "https"), result.netloc])
    except (ValueError, AttributeError):
        return False


def is_pdf_url(url: str) -> bool:
    """Check if a URL points to a PDF file.

    Args:
        url: URL to check.

    Returns:
        True if the URL appears to be a PDF.
    """
    parsed = urlparse(url)
    return parsed.path.lower().endswith(".pdf")


def format_session_dirname(topic: str) -> str:
    """Format a session directory name with topic and timestamp.

    Args:
        topic: Session topic name.

    Returns:
        Directory name in format TopicName_YYYYMMDD_HHMMSS.
    """
    sanitized = sanitize_topic_name(topic)
    timestamp = generate_timestamp()
    return f"{sanitized}_{timestamp}"
