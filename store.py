"""
Memory — Unified interface for all three memory types.

Usage:
    mem = Memory(backend="sqlite")
    mem.episode.store("session_1", "user", "Hello!")
    mem.semantic.learn("user_1", "Prefers short answers")
    packed = mem.working.pack(system_prompt=..., history=...)
"""

from mnemo.memory.episodic import EpisodicMemory
from mnemo.memory.semantic import SemanticMemory
from mnemo.memory.working import WorkingMemory


class Memory:
    """
    Unified memory facade — all three tiers in one object.

    Args:
        backend:    Storage backend. "sqlite" (default) or "supabase".
        model:      Claude model string, used for context window limits.
        db_prefix:  Path prefix for SQLite files.

    Example:
        mem = Memory()

        # Store conversation
        mem.episode.store("u1", "user", "My name is Abhiteja")
        mem.episode.store("u1", "assistant", "Nice to meet you, Abhiteja!")

        # Store a fact
        mem.semantic.learn("u1", "User is based in India, works in AI")

        # Get context-ready history + semantic block
        history = mem.episode.recall_as_messages("u1")
        context = mem.semantic.build_context("u1")
        packed  = mem.working.pack(
            system_prompt="You are a helpful assistant.",
            history=history,
            semantic_context=context,
        )
    """

    def __init__(
        self,
        backend: str = "sqlite",
        model: str = "claude-opus-4-5",
        db_prefix: str = ".mnemo",
    ):
        self.backend = backend
        self.model = model

        self.episode = EpisodicMemory(
            backend=backend,
            db_path=f"{db_prefix}/episodic.db",
        )
        self.semantic = SemanticMemory(
            backend=backend,
            db_path=f"{db_prefix}/semantic.db",
        )
        self.working = WorkingMemory(model=model)

    def build_payload(
        self,
        session_id: str,
        new_user_message: str,
        system_prompt: str = "You are a helpful assistant.",
        history_limit: int = 20,
    ) -> dict:
        """
        One-shot helper: build a complete, memory-enriched API payload.

        Returns a dict you can pass directly to the Anthropic client.
        Includes episodic history + semantic context, all packed to fit.
        """
        history = self.episode.recall_as_messages(session_id, limit=history_limit)
        semantic_ctx = self.semantic.build_context(session_id)
        new_message = {"role": "user", "content": new_user_message}

        packed = self.working.pack(
            system_prompt=system_prompt,
            history=history,
            semantic_context=semantic_ctx,
            new_message=new_message,
        )

        return {
            "system": packed["system"],
            "messages": packed["messages"],
            "_mnemo_meta": {
                "session_id": session_id,
                "token_estimates": packed["token_estimates"],
                "was_truncated": packed["was_truncated"],
            },
        }
