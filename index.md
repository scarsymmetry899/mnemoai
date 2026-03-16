---
title: Introduction
description: The missing infrastructure layer for Claude.
---

# Mnemo

**Persistent Memory · Multi-Agent Orchestration · Safety-First Audit**

Mnemo is the infrastructure layer that was always missing between your application and the Claude API. Every developer building on Claude hits the same three walls:

- Claude has **no memory** between API calls
- Multi-agent coordination has **no standard protocol**
- When Claude behaves unexpectedly, there is **zero observability**

Mnemo solves all three — in one package, built specifically for Claude's architecture.

## Install

```bash
pip install mnemo-ai
```

## Five-line quickstart

```python
from mnemo import Memory, AuditedClient

mem    = Memory()                       # SQLite, zero config
client = AuditedClient()

# Turn 1 — Claude learns your name
await client.message(
    model="claude-opus-4-5",
    messages=[{"role": "user", "content": "My name is Abhiteja."}],
    session_id="u1",
    memory=mem,
)

# Turn 2 — Claude remembers, even after a Python restart
response = await client.message(
    model="claude-opus-4-5",
    messages=[{"role": "user", "content": "What's my name?"}],
    session_id="u1",
    memory=mem,
)
print(response.content)   # "Your name is Abhiteja."
```

## The Three Pillars

<CardGroup cols={3}>
  <Card title="Memory Engine" icon="brain" href="/guides/memory">
    Episodic, semantic, and working memory — all pluggable.
  </Card>
  <Card title="Agent Orchestrator" icon="diagram-project" href="/guides/agents">
    Sequential and parallel agent pipelines with built-in telemetry.
  </Card>
  <Card title="Safety & Audit" icon="shield-check" href="/guides/safety">
    Constitutional AI checker and behavioral drift detection.
  </Card>
</CardGroup>

## Why not LangChain?

LangChain is built for every LLM — which means it's optimised for none of them. Mnemo is built specifically for Claude's 200k context window, Constitutional AI values, and API architecture. It does less, and does it better.

[Read the full comparison →](/guides/quickstart#why-not-langchain)
