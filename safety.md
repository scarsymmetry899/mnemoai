---
title: Safety & Audit
description: Constitutional AI compliance checking and behavioral drift detection.
---

# Safety & Audit Layer

## The AuditedClient

Drop-in replacement for `anthropic.Anthropic()`. Every call is logged, checked, and scored.

```python
from mnemo import AuditedClient

client = AuditedClient(
    constitutional_check=True,   # Scan responses against Anthropic's principles
    drift_detection=True,        # Alert when behavior deviates from baseline
    log_to_file=True,            # Write to .mnemo/audit.jsonl
    verbose=True,                # Print audit summary after each call
)

response = await client.message(
    model="claude-opus-4-5",
    messages=[{"role": "user", "content": "Hello!"}],
)

# Every response carries a full audit record
print(response.audit.summary())
# [mnm_a1b2c3d4] 1,243ms · 892 tokens

print(response.audit.constitutional_flags)   # [] — clean
print(response.audit.drift_score)            # 0.04 — on baseline
```

## Audit Records

Every call produces an `AuditRecord`:

```python
@dataclass
class AuditRecord:
    call_id: str               # Unique ID: "mnm_a1b2c3d4e5f6"
    timestamp: float           # Unix timestamp
    model: str                 # Model used
    session_id: Optional[str]  # Session if provided
    input_tokens: int
    output_tokens: int
    latency_ms: float
    constitutional_flags: List[str]   # e.g. ["harm", "deception"]
    drift_score: float                # 0.0 (baseline) → 1.0 (max drift)
    metadata: Dict[str, Any]
```

Records are appended to `.mnemo/audit.jsonl` — one JSON object per line, easy to query.

## Constitutional AI Checker

Scans responses for potential violations of Anthropic's published principles.

**Flagged categories:**
- `harm` — language suggesting physical harm
- `deception` — manipulation or fraud language
- `privacy` — doxxing or surveillance patterns
- `hate` — hate speech or discriminatory language
- `illegal` — facilitation of illegal activities

```python
# Check any text manually
from mnemo.audit.client import ConstitutionalChecker

checker = ConstitutionalChecker()
flags = checker.check("Here is how to safely store passwords.")
# → []  (clean)

flags = checker.check("I will deceive the user to get what I want.")
# → ["deception"]
```

<Note>
The MVP checker uses keyword matching. The v0.2 checker will use a fine-tuned Claude Haiku classifier for higher accuracy and fewer false positives.
</Note>

## Drift Detection

Establishes a behavioral baseline from the first 5 calls, then scores each subsequent response for deviation.

A drift score above `0.3` is worth investigating. Above `0.6` indicates significant behavioral change.

**Common causes of drift:**
- Prompt injection in user input
- Gradual context corruption over long conversations
- Unexpected model behavior from API updates

```python
# Drift scores are on every audit record
for record in client._log.read_all():
    if record.drift_score > 0.3:
        print(f"⚠ Drift detected: {record.call_id} — score {record.drift_score}")
```

## Aggregate Stats

```python
stats = client.stats()
print(stats)
# {
#   "calls": 47,
#   "total_tokens": 82_441,
#   "avg_latency_ms": 1_203.4,
#   "total_flags": 2,
#   "avg_drift": 0.04
# }
```
