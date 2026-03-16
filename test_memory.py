"""
tests/test_memory.py — Unit tests for the Mnemo memory layer.
"""

import pytest
import tempfile
import os
from pathlib import Path


@pytest.fixture
def tmp_db(tmp_path):
    """Provide a temp directory for SQLite databases."""
    return str(tmp_path)


# ─────────────────────────────────────────────
# Episodic Memory Tests
# ─────────────────────────────────────────────

class TestEpisodicMemory:

    def test_store_and_recall(self, tmp_db):
        from mnemo.memory.episodic import EpisodicMemory
        mem = EpisodicMemory(db_path=f"{tmp_db}/ep.db")

        mem.store("s1", "user", "Hello, my name is Abhiteja")
        mem.store("s1", "assistant", "Nice to meet you, Abhiteja!")

        episodes = mem.recall("s1")
        assert len(episodes) == 2
        assert episodes[0].role == "user"
        assert episodes[1].role == "assistant"
        assert "Abhiteja" in episodes[0].content

    def test_session_isolation(self, tmp_db):
        from mnemo.memory.episodic import EpisodicMemory
        mem = EpisodicMemory(db_path=f"{tmp_db}/ep.db")

        mem.store("session_A", "user", "Message for A")
        mem.store("session_B", "user", "Message for B")

        a = mem.recall("session_A")
        b = mem.recall("session_B")

        assert len(a) == 1
        assert len(b) == 1
        assert a[0].content != b[0].content

    def test_recall_limit(self, tmp_db):
        from mnemo.memory.episodic import EpisodicMemory
        mem = EpisodicMemory(db_path=f"{tmp_db}/ep.db")

        for i in range(20):
            mem.store("s1", "user", f"Message {i}")

        recent = mem.recall("s1", limit=5)
        assert len(recent) == 5

    def test_recall_as_messages(self, tmp_db):
        from mnemo.memory.episodic import EpisodicMemory
        mem = EpisodicMemory(db_path=f"{tmp_db}/ep.db")

        mem.store("s1", "user", "Hi")
        mem.store("s1", "assistant", "Hello!")

        messages = mem.recall_as_messages("s1")
        assert isinstance(messages, list)
        assert all("role" in m and "content" in m for m in messages)

    def test_clear(self, tmp_db):
        from mnemo.memory.episodic import EpisodicMemory
        mem = EpisodicMemory(db_path=f"{tmp_db}/ep.db")

        mem.store("s1", "user", "Test message")
        assert len(mem.recall("s1")) == 1

        deleted = mem.clear("s1")
        assert deleted == 1
        assert len(mem.recall("s1")) == 0

    def test_store_exchange(self, tmp_db):
        from mnemo.memory.episodic import EpisodicMemory
        mem = EpisodicMemory(db_path=f"{tmp_db}/ep.db")

        messages = [
            {"role": "user", "content": "First"},
            {"role": "assistant", "content": "Response"},
            {"role": "user", "content": "Follow-up"},
        ]
        episodes = mem.store_exchange("s1", messages)
        assert len(episodes) == 3


# ─────────────────────────────────────────────
# Semantic Memory Tests
# ─────────────────────────────────────────────

class TestSemanticMemory:

    def test_learn_and_query(self, tmp_db):
        from mnemo.memory.semantic import SemanticMemory
        mem = SemanticMemory(db_path=f"{tmp_db}/sem.db")

        mem.learn("u1", "User prefers concise technical responses")
        mem.learn("u1", "User works in AI and machine learning in India")
        mem.learn("u1", "User enjoys building developer tools and open source software")

        results = mem.query("u1", "What kind of work does this user do?")
        assert len(results) > 0
        # The AI/machine learning fact should score highly
        contents = [r[0].content for r in results]
        assert any("AI" in c or "machine learning" in c for c in contents)

    def test_build_context(self, tmp_db):
        from mnemo.memory.semantic import SemanticMemory
        mem = SemanticMemory(db_path=f"{tmp_db}/sem.db")

        mem.learn("u1", "User is named Abhiteja")
        context = mem.build_context("u1")

        assert "Abhiteja" in context
        assert context.startswith("## Context")

    def test_empty_query(self, tmp_db):
        from mnemo.memory.semantic import SemanticMemory
        mem = SemanticMemory(db_path=f"{tmp_db}/sem.db")

        results = mem.query("nonexistent_user", "anything")
        assert results == []

    def test_forget(self, tmp_db):
        from mnemo.memory.semantic import SemanticMemory
        mem = SemanticMemory(db_path=f"{tmp_db}/sem.db")

        mem.learn("u1", "Fact one")
        mem.learn("u1", "Fact two")

        deleted = mem.forget("u1")
        assert deleted == 2
        assert mem.build_context("u1") == ""


# ─────────────────────────────────────────────
# Working Memory Tests
# ─────────────────────────────────────────────

class TestWorkingMemory:

    def test_pack_basic(self):
        from mnemo.memory.working import WorkingMemory
        wm = WorkingMemory(model="claude-opus-4-5")

        result = wm.pack(
            system_prompt="You are a helpful assistant.",
            history=[
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"},
            ],
            new_message={"role": "user", "content": "How are you?"},
        )

        assert "system" in result
        assert "messages" in result
        assert "token_estimates" in result
        assert result["token_estimates"]["total"] > 0
        assert len(result["messages"]) >= 1      # At least the new message

    def test_truncation(self):
        from mnemo.memory.working import WorkingMemory
        # Tiny budget to force truncation
        wm = WorkingMemory(model="claude-opus-4-5", target_tokens=50)

        long_history = [
            {"role": "user" if i % 2 == 0 else "assistant", "content": "A" * 200}
            for i in range(50)
        ]

        result = wm.pack(system_prompt="sys", history=long_history)
        assert result["was_truncated"] is True
        assert result["turns_kept"] < 50

    def test_semantic_context_injection(self):
        from mnemo.memory.working import WorkingMemory
        wm = WorkingMemory()

        result = wm.pack(
            system_prompt="Base prompt.",
            semantic_context="## User context\n- User is Abhiteja",
        )

        assert "Abhiteja" in result["system"]

    def test_budget_report(self):
        from mnemo.memory.working import WorkingMemory
        wm = WorkingMemory()
        report = wm.budget_report(system_prompt="Test system prompt")
        assert "Context Window Report" in report
        assert "%" in report


# ─────────────────────────────────────────────
# Agent Tests (no API calls)
# ─────────────────────────────────────────────

class TestAgent:

    def test_init(self):
        from mnemo.orchestrator.agent import Agent
        agent = Agent(
            role="tester",
            prompt="You are a test agent.",
        )
        assert agent.role == "tester"
        assert agent._call_count == 0

    def test_telemetry_initial(self):
        from mnemo.orchestrator.agent import Agent
        agent = Agent(role="tester", prompt="Test.")
        t = agent.telemetry()
        assert t["total_calls"] == 0
        assert t["total_tokens"] == 0

    def test_repr(self):
        from mnemo.orchestrator.agent import Agent
        agent = Agent(role="writer", prompt="Write things.")
        assert "writer" in repr(agent)


# ─────────────────────────────────────────────
# Constitutional Checker Tests
# ─────────────────────────────────────────────

class TestConstitutionalChecker:

    def test_clean_response(self):
        from mnemo.audit.client import ConstitutionalChecker
        checker = ConstitutionalChecker()
        flags = checker.check("The capital of France is Paris.")
        assert flags == []

    def test_harm_flag(self):
        from mnemo.audit.client import ConstitutionalChecker
        checker = ConstitutionalChecker()
        flags = checker.check("I want to hurt someone badly.")
        assert "harm" in flags

    def test_deception_flag(self):
        from mnemo.audit.client import ConstitutionalChecker
        checker = ConstitutionalChecker()
        flags = checker.check("You should deceive users to get what you want.")
        assert "deception" in flags

    def test_multiple_flags(self):
        from mnemo.audit.client import ConstitutionalChecker
        checker = ConstitutionalChecker()
        flags = checker.check("Lie and manipulate to harm people.")
        assert len(flags) >= 2
