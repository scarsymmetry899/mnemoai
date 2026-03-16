---
title: Quickstart
description: Get Claude remembering things in under 5 minutes.
---

# Quickstart

## Prerequisites

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com)

## Install

```bash
pip install mnemo-ai
export ANTHROPIC_API_KEY=sk-ant-...
```

## Your first memory-enabled Claude

```python
import asyncio
from mnemo import Memory, AuditedClient

async def main():
    mem    = Memory()          # SQLite backend, zero config
    client = AuditedClient()

    # First conversation
    await client.message(
        model="claude-opus-4-5",
        system="You are a helpful assistant.",
        messages=[{"role": "user", "content": "My name is Abhiteja. I build AI tools."}],
        session_id="demo",
        memory=mem,
    )

    # Second conversation — Claude remembers
    r = await client.message(
        model="claude-opus-4-5",
        system="You are a helpful assistant.",
        messages=[{"role": "user", "content": "What do you know about me?"}],
        session_id="demo",
        memory=mem,
    )
    print(r.content)
    # → "You mentioned your name is Abhiteja and that you build AI tools."

asyncio.run(main())
```

## Add semantic knowledge

Beyond conversation history, you can teach Claude facts about a user directly:

```python
mem.semantic.learn("demo", "User prefers concise responses without filler text")
mem.semantic.learn("demo", "User is based in Hyderabad, India, works in AI")
mem.semantic.learn("demo", "User is building an open-source Claude infrastructure library")
```

These are automatically injected into the system prompt on every call.

## Run a multi-agent pipeline

```python
from mnemo import Agent, Orchestrator

researcher = Agent(role="researcher", prompt="You find and synthesise technical information.")
writer     = Agent(role="writer",     prompt="You write clear prose for developers.")

orch   = Orchestrator(verbose=True)
result = await orch.run(
    task="Explain the state of LLM memory systems in 2025",
    pipeline=[researcher, writer],
)
print(result.output)
orch.print_report()   # Visual telemetry tree
```

## Run the full demo

```bash
python demo.py all
```

This runs all three pillars end-to-end against the real Claude API.

---

## Why not LangChain?

| | LangChain | Mnemo |
|--|-----------|-------|
| Designed for | All LLMs (lowest common denominator) | Claude specifically |
| Memory model | Bolted-on, inconsistent | First-class, three-tier |
| Safety layer | None | Constitutional AI built-in |
| Audit trail | None | Every call logged + traceable |
| Bundle | Enormous | Minimal, zero unnecessary deps |

## Next steps

- [Memory Engine deep dive →](/guides/memory)
- [Build an agent pipeline →](/guides/agents)
- [Configure safety & audit →](/guides/safety)
