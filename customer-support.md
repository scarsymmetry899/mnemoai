---
title: "Example: Customer Support Bot"
description: A support agent with memory, safety checks, and full audit trail.
---

# Example: Customer Support Bot

A production-ready customer support agent that remembers customer history,
checks every response for safety, and logs a full audit trail.

```python
import asyncio
from mnemo import Memory, AuditedClient

mem    = Memory()
client = AuditedClient(
    constitutional_check=True,
    drift_detection=True,
    log_to_file=True,
    verbose=False,
)

SYSTEM = """You are a customer support agent for Mnemo, an open-source
Python library for Claude developers.

Be helpful, honest, and concise. If you don't know something,
say so — don't make things up. Escalate to a human if the user
is frustrated or the issue is outside your knowledge."""

async def support(customer_id: str, message: str) -> str:
    # Load any known facts about this customer
    # (could be populated from your CRM)
    response = await client.message(
        model="claude-opus-4-5",
        system=SYSTEM,
        messages=[{"role": "user", "content": message}],
        session_id=f"support_{customer_id}",
        memory=mem,
        metadata={"customer_id": customer_id, "channel": "web"},
    )

    # Flag if constitutional issues detected
    if response.audit.constitutional_flags:
        print(f"⚠ Flagged response for {customer_id}: {response.audit.constitutional_flags}")

    return response.content

async def main():
    # Simulate a multi-turn support conversation
    cid = "cust_12345"

    replies = [
        await support(cid, "Hi, I'm getting an error when I try to use the Supabase backend."),
        await support(cid, "I already tried reinstalling. Same error."),
        await support(cid, "What was the error I mentioned earlier?"),  # Tests memory
    ]

    for i, r in enumerate(replies, 1):
        print(f"Turn {i}: {r}\n")

    # Review audit log
    stats = client.stats()
    print(f"Total calls: {stats['calls']} | Avg latency: {stats['avg_latency_ms']}ms")

asyncio.run(main())
```

## What the audit log captures

Every call writes a line to `.mnemo/audit.jsonl`:

```json
{
  "call_id": "mnm_a1b2c3d4e5f6",
  "timestamp": 1710672191.4,
  "model": "claude-opus-4-5",
  "session_id": "support_cust_12345",
  "input_tokens": 847,
  "output_tokens": 312,
  "latency_ms": 1203.4,
  "constitutional_flags": [],
  "drift_score": 0.03,
  "metadata": {"customer_id": "cust_12345", "channel": "web"}
}
```

This gives you a complete, queryable record of every AI decision your product makes.
