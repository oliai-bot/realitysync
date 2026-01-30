"""
Session storage manager for RealitySync Debugger.

Handles session directory creation, listing, cleanup,
and optional compression of old sessions.
"""

import shutil
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from ..config import StorageConfig


class StorageManager:
    """
    Manages debug session storage and cleanup.

    Automatically removes old sessions to prevent disk space issues
    while keeping recent sessions for debugging.
    """

    def __init__(self, base_dir: Path, config: StorageConfig):
        """
        Initialize storage manager.

        Args:
            base_dir: Base directory for all debug sessions
            config: Storage configuration
        """
        self.base_dir = base_dir
        self.config = config

    def ensure_base_dir(self) -> None:
        """Create base directory if it doesn't exist."""
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_session_dir(self, session_id: str) -> Path:
        """
        Create a new session directory.

        Args:
            session_id: Unique session identifier

        Returns:
            Path to created session directory
        """
        self.ensure_base_dir()
        session_dir = self.base_dir / session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        (session_dir / "video").mkdir(exist_ok=True)
        (session_dir / "screenshots").mkdir(exist_ok=True)

        return session_dir

    def list_sessions(self) -> list[dict]:
        """
        List all debug sessions.

        Returns:
            List of session info dicts with id, path, created_at, size
        """
        if not self.base_dir.exists():
            return []

        sessions = []
        for session_dir in sorted(self.base_dir.iterdir(), reverse=True):
            if not session_dir.is_dir():
                continue

            # Skip compressed archives
            if session_dir.suffix == ".zip":
                continue

            # Try to parse session ID as datetime
            try:
                created_at = datetime.strptime(session_dir.name, "%Y%m%d_%H%M%S")
            except ValueError:
                created_at = datetime.fromtimestamp(session_dir.stat().st_ctime)

            # Calculate total size
            size = sum(f.stat().st_size for f in session_dir.rglob("*") if f.is_file())

            # Check for manifest
            has_manifest = (session_dir / "manifest.json").exists()

            sessions.append({
                "id": session_dir.name,
                "path": session_dir,
                "created_at": created_at,
                "size_bytes": size,
                "size_mb": round(size / (1024 * 1024), 2),
                "has_manifest": has_manifest,
            })

        return sessions

    def get_session(self, session_id: str) -> Optional[Path]:
        """
        Get path to a specific session.

        Args:
            session_id: Session identifier

        Returns:
            Path if session exists, None otherwise
        """
        session_dir = self.base_dir / session_id
        if session_dir.exists() and session_dir.is_dir():
            return session_dir
        return None

    def get_latest_session(self) -> Optional[Path]:
        """
        Get the most recent session.

        Returns:
            Path to latest session or None
        """
        sessions = self.list_sessions()
        if sessions:
            return sessions[0]["path"]
        return None

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session and all its files.

        Args:
            session_id: Session identifier

        Returns:
            True if deleted, False if not found
        """
        session_dir = self.base_dir / session_id
        if session_dir.exists():
            shutil.rmtree(session_dir)
            print(f"[Storage] Deleted session: {session_id}")
            return True
        return False

    def compress_session(self, session_id: str) -> Optional[Path]:
        """
        Compress a session to a zip archive.

        Args:
            session_id: Session identifier

        Returns:
            Path to zip file or None if failed
        """
        session_dir = self.base_dir / session_id
        if not session_dir.exists():
            return None

        zip_path = self.base_dir / f"{session_id}.zip"

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for file in session_dir.rglob("*"):
                if file.is_file():
                    arcname = file.relative_to(session_dir)
                    zipf.write(file, arcname)

        # Remove original directory after compression
        shutil.rmtree(session_dir)
        print(f"[Storage] Compressed session: {session_id}")

        return zip_path

    def cleanup_old_sessions(self, max_age_days: Optional[int] = None) -> int:
        """
        Remove sessions older than max_age_days.

        Args:
            max_age_days: Override config max_age_days

        Returns:
            Number of sessions removed
        """
        max_age = max_age_days or self.config.max_age_days
        cutoff = datetime.now() - timedelta(days=max_age)
        removed = 0

        sessions = self.list_sessions()
        for session in sessions:
            if session["created_at"] < cutoff:
                self.delete_session(session["id"])
                removed += 1

        return removed

    def cleanup_excess_sessions(self, max_sessions: Optional[int] = None) -> int:
        """
        Remove oldest sessions if count exceeds max_sessions.

        Args:
            max_sessions: Override config max_sessions

        Returns:
            Number of sessions removed
        """
        max_count = max_sessions or self.config.max_sessions
        sessions = self.list_sessions()
        removed = 0

        if len(sessions) > max_count:
            # Remove oldest sessions (they're sorted newest first)
            for session in sessions[max_count:]:
                self.delete_session(session["id"])
                removed += 1

        return removed

    def auto_cleanup(self) -> dict:
        """
        Perform automatic cleanup based on config.

        Returns:
            Dict with cleanup statistics
        """
        stats = {
            "removed_by_age": 0,
            "removed_by_count": 0,
            "compressed": 0,
        }

        # Remove old sessions
        stats["removed_by_age"] = self.cleanup_old_sessions()

        # Remove excess sessions
        stats["removed_by_count"] = self.cleanup_excess_sessions()

        # Compress old sessions (older than 1 day but within retention)
        if self.config.compress_old_sessions:
            cutoff = datetime.now() - timedelta(days=1)
            for session in self.list_sessions():
                if session["created_at"] < cutoff:
                    if self.compress_session(session["id"]):
                        stats["compressed"] += 1

        return stats

    def get_total_size(self) -> dict:
        """
        Get total storage usage.

        Returns:
            Dict with total_bytes, total_mb, session_count
        """
        sessions = self.list_sessions()
        total_bytes = sum(s["size_bytes"] for s in sessions)

        return {
            "total_bytes": total_bytes,
            "total_mb": round(total_bytes / (1024 * 1024), 2),
            "session_count": len(sessions),
        }
