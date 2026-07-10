"""Structured logging configuration with rotation."""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config import get_settings


def setup_logging() -> None:
    """Configure structured logging with file rotation and console output."""
    settings = get_settings()
    logs_dir = settings.logs_dir
    logs_dir.mkdir(exist_ok=True)

    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(log_format, datefmt=date_format)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Log categories with separate files
    log_categories = [
        "app",
        "search",
        "extraction",
        "embedding",
        "retrieval",
        "errors",
        "sessions",
    ]

    for category in log_categories:
        _configure_file_handler(logs_dir, category, formatter)


def _configure_file_handler(
    logs_dir: Path, category: str, formatter: logging.Formatter
) -> None:
    """Configure a rotating file handler for a log category."""
    logger = logging.getLogger(category)
    handler = RotatingFileHandler(
        logs_dir / f"{category}.log",
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance by name."""
    return logging.getLogger(name)
