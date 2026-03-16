---
title: Memory API
description: Full reference for EpisodicMemory, SemanticMemory, WorkingMemory, and Memory.
---

# Memory API Reference

## Memory

```python
Memory(
    backend: str = "sqlite",
    model: str = "claude-opus-4-5",
    db_prefix: str = ".mnemo",
)
```

**Attributes:**
- `episode: EpisodicMemory`
- `semantic: SemanticMemory`
- `working: WorkingMemory`

**Methods:**

### `build_payload(session_id, new_user_message, system_prompt, history_limit) → dict`
One-shot helper. Builds a complete memory-enriched payload ready for the Claude API.
Returns `{"system": str, "messages": list, "_mnemo_meta": dict}`.

---

## EpisodicMemory

```python
EpisodicMemory(backend="sqlite", db_path=".mnemo/episodic.db")
```

| Method | Returns | Description |
|--------|---------|-------------|
| `store(session_id, role, content, metadata)` | `Episode` | Store one turn |
| `store_exchange(session_id, messages, metadata)` | `List[Episode]` | Store multiple turns |
| `recall(session_id, limit, since)` | `List[Episode]` | Retrieve history (oldest first) |
| `recall_as_messages(session_id, limit)` | `List[dict]` | History in Claude messages format |
| `clear(session_id)` | `int` | Delete all history. Returns count deleted. |
| `session_stats(session_id)` | `dict` | Turn count, first/last timestamps |

---

## SemanticMemory

```python
SemanticMemory(backend="sqlite", db_path=".mnemo/semantic.db")
```

| Method | Returns | Description |
|--------|---------|-------------|
| `learn(entity_id, content, source, confidence, tags, metadata)` | `Fact` | Store a fact |
| `query(entity_id, question, top_k, min_score)` | `List[Tuple[Fact, float]]` | Find relevant facts |
| `build_context(entity_id, max_facts)` | `str` | System prompt–ready context block |
| `forget(entity_id, fact_id)` | `int` | Delete one or all facts |

---

## WorkingMemory

```python
WorkingMemory(
    model: str = "claude-opus-4-5",
    target_tokens: Optional[int] = None,
    reserve_for_response: int = 4_000,
)
```

| Method | Returns | Description |
|--------|---------|-------------|
| `pack(system_prompt, history, semantic_context, new_message)` | `dict` | Build token-safe payload |
| `budget_report(system_prompt, history)` | `str` | Human-readable token breakdown |
