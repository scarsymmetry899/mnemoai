"""
Episodic Memory — What happened?

Stores conversation turns with session scoping and timestamp-ordered retrieval.
Backed by SQLite (zero-config) or Supabase (production).
"""

import sqlite3
import json
import time
import uuid
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict


@dataclass
class Episode:
    """A single stored conversation turn."""
    id: str
    session_id: str
    role: str               # "user" or "assistant"
    content: str
    timestamp: float
    metadata: Dict[str, Any]

    def to_message(self) -> Dict[str, str]:
        """Convert back to Anthropic messages format."""
        return {"role": self.role, "content": self.content}


class EpisodicMemory:
    """
    Stores and retrieves conversation history across sessions.

    Usage:
        mem = EpisodicMemory()
        mem.store("session_1", "user", "Hello, my name is Abhiteja")
        mem.store("session_1", "assistant", "Nice to meet you, Abhiteja!")
        history = mem.recall("session_1", limit=10)
    """

    def __init__(self, backend: str = "sqlite", db_path: str = ".mnemo/episodic.db"):
        self.backend = backend
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database and create tables."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS episodes (
                    id          TEXT PRIMARY KEY,
                    session_id  TEXT NOT NULL,
                    role        TEXT NOT NULL,
                    content     TEXT NOT NULL,
                    timestamp   REAL NOT NULL,
                    metadata    TEXT NOT NULL DEFAULT '{}'
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_session_time
                ON episodes (session_id, timestamp)
            """)

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def store(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Episode:
        """Store a single message turn."""
        episode = Episode(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role=role,
            content=content,
            timestamp=time.time(),
            metadata=metadata or {},
        )
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO episodes VALUES (?, ?, ?, ?, ?, ?)",
                (
                    episode.id,
                    episode.session_id,
                    episode.role,
                    episode.content,
                    episode.timestamp,
                    json.dumps(episode.metadata),
                ),
            )
        return episode

    def store_exchange(
        self,
        session_id: str,
        messages: List[Dict[str, str]],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Episode]:
        """Store a full list of messages (e.g. an entire conversation turn)."""
        return [
            self.store(session_id, m["role"], m["content"], metadata)
            for m in messages
        ]

    def recall(
        self,
        session_id: str,
        limit: int = 20,
        since: Optional[float] = None,
    ) -> List[Episode]:
        """
        Retrieve past episodes for a session, ordered oldest-first.

        Args:
            session_id: The session to recall from.
            limit: Max number of turns to return.
            since: Only return episodes after this Unix timestamp.
        """
        query = "SELECT * FROM episodes WHERE session_id = ?"
        params: List[Any] = [session_id]

        if since:
            query += " AND timestamp > ?"
            params.append(since)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()

        episodes = [
            Episode(
                id=row[0],
                session_id=row[1],
                role=row[2],
                content=row[3],
                timestamp=row[4],
                metadata=json.loads(row[5]),
            )
            for row in rows
        ]

        # Return in chronological order (oldest first, for prompt building)
        return list(reversed(episodes))

    def recall_as_messages(
        self, session_id: str, limit: int = 20
    ) -> List[Dict[str, str]]:
        """Shortcut: return history ready to inject into Claude messages array."""
        return [e.to_message() for e in self.recall(session_id, limit)]

    def clear(self, session_id: str) -> int:
        """Delete all episodes for a session. Returns count deleted."""
        with self._conn() as conn:
            cursor = conn.execute(
                "DELETE FROM episodes WHERE session_id = ?", (session_id,)
            )
            return cursor.rowcount

    def session_stats(self, session_id: str) -> Dict[str, Any]:
        """Return stats for a session."""
        with self._conn() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*), MIN(timestamp), MAX(timestamp)
                FROM episodes WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()

        return {
            "session_id": session_id,
            "total_turns": row[0],
            "first_seen": row[1],
            "last_seen": row[2],
        }
