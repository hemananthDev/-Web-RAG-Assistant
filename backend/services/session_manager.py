"""Session management service for creating, deleting, and managing knowledge sessions."""

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.models.schemas import (
    ChatMessage,
    SessionDetail,
    SessionInfo,
    SessionStatus,
    SourceInfo,
)
from backend.utils.helpers import format_session_dirname
from backend.utils.logging import get_logger
from config import get_settings

logger = get_logger("sessions")


class SessionManager:
    """Manages lifecycle of knowledge sessions including storage and metadata."""

    def __init__(self) -> None:
        """Initialize session manager with vector DB path from settings."""
        self._settings = get_settings()
        self._base_path = self._settings.vectordb_dir
        self._base_path.mkdir(parents=True, exist_ok=True)

    def create_session(self, topic: str) -> SessionInfo:
        """Create a new knowledge session with directory structure.

        Args:
            topic: The topic for this knowledge session.

        Returns:
            SessionInfo with the new session details.
        """
        dirname = format_session_dirname(topic)
        session_path = self._base_path / dirname
        session_path.mkdir(parents=True, exist_ok=True)

        now = datetime.now(UTC)
        metadata = {
            "session_id": dirname,
            "topic": topic,
            "created_at": now.isoformat(),
            "last_updated": now.isoformat(),
            "status": SessionStatus.ACTIVE.value,
        }

        self._write_json(session_path / "metadata.json", metadata)
        self._write_json(session_path / "chat_history.json", [])
        self._write_json(session_path / "sources.json", [])
        self._write_json(session_path / "session_config.json", {
            "chunk_size": self._settings.chunk_size,
            "chunk_overlap": self._settings.chunk_overlap,
            "retrieval_top_k": self._settings.retrieval_top_k,
            "similarity_threshold": self._settings.similarity_threshold,
        })

        logger.info("Created session: %s", dirname)
        return SessionInfo(
            session_id=dirname,
            topic=topic,
            created_at=now,
            last_updated=now,
            status=SessionStatus.ACTIVE,
            source_count=0,
            message_count=0,
        )

    def list_sessions(self) -> list[SessionInfo]:
        """List all available sessions.

        Returns:
            List of SessionInfo for each session found.
        """
        sessions: list[SessionInfo] = []
        if not self._base_path.exists():
            return sessions

        for path in sorted(self._base_path.iterdir(), reverse=True):
            if path.is_dir() and (path / "metadata.json").exists():
                try:
                    info = self._load_session_info(path)
                    sessions.append(info)
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    logger.error("Failed to load session %s: %s", path.name, e)

        return sessions

    def get_session(self, session_id: str) -> SessionDetail | None:
        """Get detailed information about a specific session.

        Args:
            session_id: The session directory name.

        Returns:
            SessionDetail or None if not found.
        """
        session_path = self._base_path / session_id
        if not session_path.exists():
            return None

        metadata = self._read_json(session_path / "metadata.json")
        sources_data = self._read_json(session_path / "sources.json")
        chat_history = self._read_json(session_path / "chat_history.json")
        session_config = self._read_json(session_path / "session_config.json")

        sources = [
            SourceInfo(
                url=s["url"],
                title=s.get("title", ""),
                content_type=s.get("content_type", "html"),
                timestamp=datetime.fromisoformat(s["timestamp"]),
                chunk_count=s.get("chunk_count", 0),
            )
            for s in sources_data
        ]

        return SessionDetail(
            session_id=session_id,
            topic=metadata["topic"],
            created_at=datetime.fromisoformat(metadata["created_at"]),
            last_updated=datetime.fromisoformat(metadata["last_updated"]),
            status=SessionStatus(metadata.get("status", "active")),
            sources=sources,
            message_count=len(chat_history),
            config=session_config,
        )

    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its data.

        Args:
            session_id: The session directory name.

        Returns:
            True if deleted, False if not found.
        """
        session_path = self._base_path / session_id
        if not session_path.exists():
            return False

        shutil.rmtree(session_path)
        logger.info("Deleted session: %s", session_id)
        return True

    def clear_chat(self, session_id: str) -> bool:
        """Clear chat history for a session, keeping vector DB intact.

        Args:
            session_id: The session directory name.

        Returns:
            True if cleared, False if session not found.
        """
        session_path = self._base_path / session_id
        if not session_path.exists():
            return False

        self._write_json(session_path / "chat_history.json", [])
        self._update_timestamp(session_path)
        logger.info("Cleared chat for session: %s", session_id)
        return True

    def add_message(self, session_id: str, message: ChatMessage) -> None:
        """Add a message to the session chat history.

        Args:
            session_id: The session directory name.
            message: The chat message to add.
        """
        session_path = self._base_path / session_id
        history_path = session_path / "chat_history.json"
        history = self._read_json(history_path)
        history.append({
            "role": message.role,
            "content": message.content,
            "timestamp": message.timestamp.isoformat(),
            "sources": [s.model_dump(mode="json") for s in message.sources],
            "metadata": message.metadata,
        })
        self._write_json(history_path, history)
        self._update_timestamp(session_path)

    def get_chat_history(self, session_id: str) -> list[ChatMessage]:
        """Get chat history for a session.

        Args:
            session_id: The session directory name.

        Returns:
            List of ChatMessage objects.
        """
        session_path = self._base_path / session_id
        history_path = session_path / "chat_history.json"
        if not history_path.exists():
            return []

        history = self._read_json(history_path)
        return [
            ChatMessage(
                role=msg["role"],
                content=msg["content"],
                timestamp=datetime.fromisoformat(msg["timestamp"]),
                sources=[SourceInfo(**s) for s in msg.get("sources", [])],
                metadata=msg.get("metadata", {}),
            )
            for msg in history
        ]

    def add_source(self, session_id: str, source: SourceInfo) -> None:
        """Add a source to the session's source list.

        Args:
            session_id: The session directory name.
            source: Source information to add.
        """
        session_path = self._base_path / session_id
        sources_path = session_path / "sources.json"
        sources = self._read_json(sources_path)
        sources.append({
            "url": source.url,
            "title": source.title,
            "content_type": source.content_type,
            "timestamp": source.timestamp.isoformat(),
            "chunk_count": source.chunk_count,
        })
        self._write_json(sources_path, sources)
        self._update_timestamp(session_path)

    def get_session_path(self, session_id: str) -> Path | None:
        """Get the filesystem path for a session.

        Args:
            session_id: The session directory name.

        Returns:
            Path to session directory or None if not found.
        """
        path = self._base_path / session_id
        return path if path.exists() else None

    def update_status(self, session_id: str, status: SessionStatus) -> None:
        """Update the session status.

        Args:
            session_id: The session directory name.
            status: New session status.
        """
        session_path = self._base_path / session_id
        metadata_path = session_path / "metadata.json"
        if metadata_path.exists():
            metadata = self._read_json(metadata_path)
            metadata["status"] = status.value
            self._write_json(metadata_path, metadata)

    def _load_session_info(self, path: Path) -> SessionInfo:
        """Load session info from a session directory."""
        metadata = self._read_json(path / "metadata.json")
        sources = self._read_json(path / "sources.json")
        chat_history = self._read_json(path / "chat_history.json")

        return SessionInfo(
            session_id=metadata["session_id"],
            topic=metadata["topic"],
            created_at=datetime.fromisoformat(metadata["created_at"]),
            last_updated=datetime.fromisoformat(metadata["last_updated"]),
            status=SessionStatus(metadata.get("status", "active")),
            source_count=len(sources),
            message_count=len(chat_history),
        )

    def _update_timestamp(self, session_path: Path) -> None:
        """Update the last_updated timestamp in session metadata."""
        metadata_path = session_path / "metadata.json"
        if metadata_path.exists():
            metadata = self._read_json(metadata_path)
            metadata["last_updated"] = datetime.now(UTC).isoformat()
            self._write_json(metadata_path, metadata)

    @staticmethod
    def _read_json(path: Path) -> Any:
        """Read and parse a JSON file."""
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _write_json(path: Path, data: Any) -> None:
        """Write data to a JSON file."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)
