---
title: Memory Engine
description: Three-tier persistent memory for Claude applications.
---

# Memory Engine

Mnemo's memory engine has three tiers, each solving a distinct problem.

## The Three Tiers

| Tier | Question | Storage |
|------|----------|---------|
| **Episodic** | What happened? | Conversation turns, ordered by time |
| **Semantic** | What do we know? | Facts about users and entities |
| **Working** | What fits right now? | Active context window management |

---

## Episodic Memory

Stores and retrieves conversation history across sessions.

```python
from mnemo.memory.episodic import EpisodicMemory

mem = EpisodicMemory()  # SQLite by default

# Store individual turns
mem.store("user_123", "user",      "Hello, my name is Abhiteja")
mem.store("user_123", "assistant", "Nice to meet you, Abhiteja!")

# Store a full exchange at once
mem.store_exchange("user_123", [
    {"role": "user",      "content": "What time is it?"},
    {"role": "assistant", "content": "I don't have access to real-time data."},
])

# Retrieve history
episodes = mem.recall("user_123", limit=20)

# Ready-to-use messages array for Claude API
messages = mem.recall_as_messages("user_123", limit=20)

# Session stats
print(mem.session_stats("user_123"))
# → {"session_id": "user_123", "total_turns": 4, ...}
```

---

## Semantic Memory

Stores facts about users and entities as searchable knowledge.

```python
from mnemo.memory.semantic import SemanticMemory

mem = SemanticMemory()

# Teach facts
mem.learn("user_123", "User's name is Abhiteja, based in Hyderabad")
mem.learn("user_123", "Prefers concise technical responses")
mem.learn("user_123", "Works in AI, building developer tools",
          confidence=0.9, tags=["work", "ai"])

# Query relevant facts for a given question
results = mem.query(
    "user_123",
    "What is the user's professional background?",
    top_k=3
)
for fact, score in results:
    print(f"[{score:.2f}] {fact.content}")

# Build a context block ready to inject into a system prompt
context = mem.build_context("user_123")
print(context)
# ## Context about user_123
# - User's name is Abhiteja, based in Hyderabad
# - Works in AI, building developer tools
# - Prefers concise technical responses
```

---

## Working Memory

Intelligently packs all context to fit within Claude's 200k token window.

```python
from mnemo.memory.working import WorkingMemory

wm = WorkingMemory(model="claude-opus-4-5")

packed = wm.pack(
    system_prompt="You are a helpful assistant.",
    history=long_history,           # may be truncated
    semantic_context=context_block, # injected into system
    new_message={"role": "user", "content": "My question here"},
)

# packed["messages"] is safe to pass directly to the Claude API
# packed["was_truncated"] tells you if history was clipped
# packed["token_estimates"] gives full breakdown

# Print a human-readable budget report
print(wm.budget_report(system_prompt="...", history=history))
# Context Window Report (claude-opus-4-5)
# ─────────────────────────────────────────────
#   System prompt :    1,240 tokens
#   History       :   18,432 tokens
#   New message   :       42 tokens
# ─────────────────────────────────────────────
#   Total         :   19,714 / 200,000
#   [███░░░░░░░░░░░░░░░░░░░░░░░░░░░] 9.9%
```

**Truncation strategy:** When history is too long, Mnemo always keeps the first message (often important context) and fills backwards from most recent.

---

## The Unified Facade

Use the `Memory` class to get all three tiers from one import:

```python
from mnemo import Memory

mem = Memory(backend="sqlite", model="claude-opus-4-5")

# Access individual tiers
mem.episode.store(...)
mem.semantic.learn(...)
mem.working.pack(...)

# Or use the one-shot payload builder
payload = mem.build_payload(
    session_id="user_123",
    new_user_message="What did we discuss last time?",
    system_prompt="You are a helpful assistant.",
)
# payload["system"] and payload["messages"] are ready for the API
```
