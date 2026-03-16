---
title: Audit API
description: Full reference for AuditedClient and AuditRecord.
---

# Audit API Reference

## AuditedClient

```python
AuditedClient(
    constitutional_check: bool = True,
    drift_detection: bool = True,
    log_to_file: bool = True,
    log_path: str = ".mnemo/audit.jsonl",
    verbose: bool = False,
)
```

### `await client.message(...) → AuditedResponse`

Same signature as `anthropic.Anthropic().messages.create()`, plus:

| Extra Param | Type | Description |
|-------------|------|-------------|
| `session_id` | `Optional[str]` | Memory session ID |
| `memory` | `Optional[Memory]` | Memory object for history injection |
| `metadata` | `Optional[dict]` | Extra data stored in audit record |

### `client.stats() → dict`

Returns aggregate stats across all logged calls.

---

## AuditedResponse

```python
response.content  # str — Claude's response
response.audit    # AuditRecord
response.raw      # Raw anthropic response object
```

---

## AuditRecord

```python
@dataclass
class AuditRecord:
    call_id: str
    timestamp: float
    model: str
    session_id: Optional[str]
    input_tokens: int
    output_tokens: int
    latency_ms: float
    constitutional_flags: List[str]
    drift_score: float
    metadata: Dict[str, Any]
```

**Methods:**
- `record.summary() → str` — One-line human-readable summary
- `record.to_dict() → dict` — Serialise to plain dict
- `record.total_tokens → int` — `input_tokens + output_tokens`
