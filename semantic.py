"""
Semantic Memory — What do we know?

Stores facts and knowledge about users or entities.
Uses TF-IDF style keyword matching for MVP (vector embeddings in v0.2).
"""

import sqlite3
import json
import time
import uuid
import math
import re
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass
from collections import Counter


@dataclass
class Fact:
    """A stored piece of knowledge."""
    id: str
    entity_id: str          # e.g. user_id, org_id, topic
    content: str            # The fact itself
    source: str             # Where did this come from? ("conversation", "manual", "inferred")
    confidence: float       # 0.0 - 1.0
    timestamp: float
    tags: List[str]
    metadata: Dict[str, Any]


class SemanticMemory:
    """
    Stores and retrieves facts about users and entities.

    Usage:
        mem = SemanticMemory()
        mem.learn("user_123", "User's name is Abhiteja, works in AI in India")
        mem.learn("user_123", "Prefers concise responses, dislikes over-explanation")

        facts = mem.query("user_123", "What is the user's communication style?")
        context = mem.build_context("user_123")  # Ready for system prompt injection
    """

    STOP_WORDS = {
        "a", "an", "the", "is", "are", "was", "were", "be", "been",
        "have", "has", "had", "do", "does", "did", "will", "would",
        "could", "should", "may", "might", "shall", "can", "need",
        "in", "on", "at", "to", "for", "of", "with", "by", "from",
        "up", "about", "into", "through", "during", "this", "that",
        "these", "those", "i", "you", "he", "she", "it", "we", "they",
        "what", "which", "who", "when", "where", "why", "how",
    }

    def __init__(self, backend: str = "sqlite", db_path: str = ".mnemo/semantic.db"):
        self.backend = backend
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS facts (
                    id          TEXT PRIMARY KEY,
                    entity_id   TEXT NOT NULL,
                    content     TEXT NOT NULL,
                    source      TEXT NOT NULL DEFAULT 'manual',
                    confidence  REAL NOT NULL DEFAULT 1.0,
                    timestamp   REAL NOT NULL,
                    tags        TEXT NOT NULL DEFAULT '[]',
                    metadata    TEXT NOT NULL DEFAULT '{}'
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_entity
                ON facts (entity_id, timestamp)
            """)

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenizer that strips stop words."""
        words = re.findall(r'\b[a-z]+\b', text.lower())
        return [w for w in words if w not in self.STOP_WORDS and len(w) > 2]

    def _score(self, query_tokens: List[str], fact_content: str) -> float:
        """
        TF-IDF inspired relevance score between query tokens and a fact.
        Returns 0.0 - 1.0.
        """
        fact_tokens = self._tokenize(fact_content)
        if not fact_tokens or not query_tokens:
            return 0.0

        fact_counter = Counter(fact_tokens)
        query_counter = Counter(query_tokens)

        # Count matching tokens weighted by frequency
        score = 0.0
        for token, q_count in query_counter.items():
            if token in fact_counter:
                # TF component: how often does the token appear in the fact?
                tf = fact_counter[token] / len(fact_tokens)
                score += tf * q_count

        # Normalize by query length
        return min(score / len(query_tokens), 1.0)

    def learn(
        self,
        entity_id: str,
        content: str,
        source: str = "manual",
        confidence: float = 1.0,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Fact:
        """Store a new fact about an entity."""
        fact = Fact(
            id=str(uuid.uuid4()),
            entity_id=entity_id,
            content=content,
            source=source,
            confidence=confidence,
            timestamp=time.time(),
            tags=tags or [],
            metadata=metadata or {},
        )
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO facts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    fact.id,
                    fact.entity_id,
                    fact.content,
                    fact.source,
                    fact.confidence,
                    fact.timestamp,
                    json.dumps(fact.tags),
                    json.dumps(fact.metadata),
                ),
            )
        return fact

    def query(
        self,
        entity_id: str,
        question: str,
        top_k: int = 5,
        min_score: float = 0.01,
    ) -> List[Tuple[Fact, float]]:
        """
        Find the most relevant facts for a given question.

        Returns:
            List of (Fact, relevance_score) tuples, sorted by relevance.
        """
        all_facts = self._get_all(entity_id)
        if not all_facts:
            return []

        query_tokens = self._tokenize(question)
        scored = [
            (fact, self._score(query_tokens, fact.content))
            for fact in all_facts
        ]

        # Filter, sort, and return top_k
        scored = [(f, s) for f, s in scored if s >= min_score]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def build_context(self, entity_id: str, max_facts: int = 10) -> str:
        """
        Build a context block ready to inject into a Claude system prompt.

        Returns something like:
            ## What I know about this user
            - User's name is Abhiteja
            - Works in AI in India
            - Prefers concise responses
        """
        facts = self._get_all(entity_id, limit=max_facts)
        if not facts:
            return ""

        lines = [f"## Context about {entity_id}"]
        for fact in facts:
            confidence_note = f" (confidence: {fact.confidence:.0%})" if fact.confidence < 0.8 else ""
            lines.append(f"- {fact.content}{confidence_note}")

        return "\n".join(lines)

    def _get_all(self, entity_id: str, limit: int = 100) -> List[Fact]:
        """Retrieve all facts for an entity."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM facts WHERE entity_id = ? ORDER BY timestamp DESC LIMIT ?",
                (entity_id, limit),
            ).fetchall()

        return [
            Fact(
                id=row[0],
                entity_id=row[1],
                content=row[2],
                source=row[3],
                confidence=row[4],
                timestamp=row[5],
                tags=json.loads(row[6]),
                metadata=json.loads(row[7]),
            )
            for row in rows
        ]

    def forget(self, entity_id: str, fact_id: Optional[str] = None) -> int:
        """
        Forget facts for an entity.
        If fact_id is given, forget only that fact. Otherwise forget all.
        """
        with self._conn() as conn:
            if fact_id:
                cursor = conn.execute(
                    "DELETE FROM facts WHERE entity_id = ? AND id = ?",
                    (entity_id, fact_id),
                )
            else:
                cursor = conn.execute(
                    "DELETE FROM facts WHERE entity_id = ?", (entity_id,)
                )
            return cursor.rowcount
