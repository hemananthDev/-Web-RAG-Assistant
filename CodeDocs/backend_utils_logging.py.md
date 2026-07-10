# Documentation: `backend/utils/logging.py`

## File Purpose Summary

This module provides a centralized, structured logging configuration for the Web RAG Assistant application. It sets up:

- A consistent log format across all loggers
- Console output for real-time monitoring
- Rotating file handlers that split logs into **category-based files** (e.g., `search.log`, `errors.log`)
- Automatic log rotation to prevent unbounded disk usage

The design ensures that different parts of the application (search, embedding, retrieval, etc.) write to their own dedicated log files while sharing a uniform format.

---

## Line-by-Line Explanation

### Module Docstring & Imports

```python
"""Structured logging configuration with rotation."""
```
Module-level docstring describing the file's responsibility.

```python
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
```
- `logging` — Python's standard logging framework.
- `sys` — Used to access `sys.stdout` for the console handler.
- `RotatingFileHandler` — A handler that automatically rotates log files when they reach a size limit.
- `Path` — Object-oriented filesystem path manipulation.

```python
from config import get_settings
```
Imports the application's centralized settings (Pydantic-based configuration) to retrieve the logs directory path.

---

### `setup_logging()` Function

```python
def setup_logging() -> None:
    """Configure structured logging with file rotation and console output."""
```
The main entry point to initialize the entire logging system. Called once at application startup. Returns nothing (side-effect only).

```python
    settings = get_settings()
    logs_dir = settings.logs_dir
    logs_dir.mkdir(exist_ok=True)
```
- Fetches the application configuration singleton.
- Reads the configured `logs_dir` path (a `Path` object).
- Creates the logs directory if it doesn't already exist. `exist_ok=True` prevents an error if the directory already exists.

```python
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(log_format, datefmt=date_format)
```
- Defines a structured log format with pipe-separated fields: timestamp, level (left-aligned, padded to 8 chars), logger name, and message.
- Sets a human-readable date format without microseconds.
- Creates a `Formatter` instance that will be shared across all handlers for consistency.

```python
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
```
- Gets the root logger (parent of all loggers in the hierarchy).
- Sets the minimum severity to `INFO`, meaning `DEBUG` messages are filtered out by default.

```python
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
```
- Creates a stream handler that writes to standard output (instead of the default `stderr`).
- Applies the shared formatter.
- Attaches it to the root logger so **all** log messages appear in the console.

```python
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
```
Defines named log categories. Each category corresponds to a domain concern and will get its own rotating log file.

```python
    for category in log_categories:
        _configure_file_handler(logs_dir, category, formatter)
```
Iterates through categories and configures a dedicated file handler for each.

---

### `_configure_file_handler()` Function

```python
def _configure_file_handler(
    logs_dir: Path, category: str, formatter: logging.Formatter
) -> None:
    """Configure a rotating file handler for a log category."""
```
A private helper function (indicated by the `_` prefix) that attaches a rotating file handler to a named logger.

```python
    logger = logging.getLogger(category)
```
Gets (or creates) a logger with the given category name. Loggers are singletons keyed by name.

```python
    handler = RotatingFileHandler(
        logs_dir / f"{category}.log",
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8",
    )
```
- Creates a `RotatingFileHandler` that writes to `<logs_dir>/<category>.log`.
- `maxBytes=10 * 1024 * 1024` — Rotates when the file reaches 10 MB.
- `backupCount=5` — Keeps at most 5 rotated backups (e.g., `search.log.1` through `search.log.5`). Older files are deleted.
- `encoding="utf-8"` — Ensures proper handling of Unicode content.

```python
    handler.setFormatter(formatter)
    logger.addHandler(handler)
```
- Applies the shared formatter for consistent output.
- Attaches the handler to this category's logger.

---

### `get_logger()` Function

```python
def get_logger(name: str) -> logging.Logger:
    """Get a logger instance by name."""
    return logging.getLogger(name)
```
A convenience factory function that wraps `logging.getLogger()`. Other modules import and call `get_logger("search")` to get a logger that writes to the appropriate category file. This provides a single import point and makes it easy to swap the implementation later.

---

## Key Concepts and Design Patterns

| Pattern | Description |
|---------|-------------|
| **Centralized Configuration** | All logging setup happens in one place, called once at startup. Other modules just call `get_logger()`. |
| **Category-based Separation** | Each domain concern (search, embedding, etc.) has its own log file, making debugging and monitoring easier. |
| **Log Rotation** | `RotatingFileHandler` prevents log files from growing indefinitely, implementing a bounded-storage pattern. |
| **Single Responsibility** | `setup_logging()` orchestrates, `_configure_file_handler()` handles the details — separation of concerns within the module. |
| **Factory Function** | `get_logger()` acts as a simple factory, abstracting away the `logging.getLogger` call and centralizing the import path. |
| **Convention over Configuration** | Logger names match category names, so `get_logger("search")` automatically routes to `search.log` without additional mapping. |
| **Private Helper Convention** | The `_` prefix on `_configure_file_handler` signals internal use, keeping the module's public API minimal (`setup_logging` and `get_logger`). |
