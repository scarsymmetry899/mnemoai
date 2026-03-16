---
title: Agent Orchestration
description: Build multi-agent Claude pipelines with built-in telemetry.
---

# Agent Orchestration

## The Agent Primitive

An `Agent` is a role-scoped Claude invocation with telemetry, memory attachment, and structured output support.

```python
from mnemo import Agent

writer = Agent(
    role="writer",
    prompt="You write clear, concise technical prose for a developer audience. No fluff.",
    model="claude-opus-4-5",
    max_tokens=1024,
    temperature=0.7,
)

result = await writer.run("Explain what working memory is in one paragraph.")
print(result.content)
print(f"Latency : {result.latency_ms:.0f}ms")
print(f"Tokens  : {result.total_tokens:,}")
print(f"Cost    : ${result.cost_usd:.4f}")
```

## Sequential Pipelines

Chain agents so each one's output becomes the next one's context:

```python
from mnemo import Agent, Orchestrator

researcher = Agent(
    role="researcher",
    prompt="You find and synthesise technical information. Be thorough.",
)
analyst = Agent(
    role="analyst",
    prompt="Given research, extract the 3 most important insights as bullet points.",
)
writer = Agent(
    role="writer",
    prompt="Turn analysis into a crisp 3-paragraph executive summary.",
)

orch   = Orchestrator(verbose=True)
result = await orch.run(
    task="The state of open-source LLM memory systems in 2025",
    pipeline=[researcher, analyst, writer],
)

print(result.output)           # Final writer output
print(result.total_tokens)     # Tokens across all agents
print(result.total_cost_usd)   # Total cost
```

## Parallel Execution

Run the same agent over multiple independent tasks simultaneously:

```python
topics = [
    "LangChain memory architecture",
    "LlamaIndex memory architecture",
    "Mem0 architecture",
]

# All three run concurrently — much faster than sequential
results = await orch.run_parallel(tasks=topics, agent=researcher)
for r in results:
    print(f"[{r.agent_role}] {r.content[:80]}...")
```

## The Debug Tree

After any pipeline run, print a full telemetry breakdown:

```python
orch.print_report()
```

```
╔══════════════════════════════════════════════════════════════╗
║  MNEMO PIPELINE REPORT                                       ║
╠══════════════════════════════════════════════════════════════╣
║  Task: The state of open-source LLM memory systems in 2025   ║
╚══════════════════════════════════════════════════════════════╝

[Orchestrator]  3 steps · 5,241 tokens · $0.0287 · 8.9s total
│
├── [researcher]  ████████████░░░░  Step 1/3
│   ├── API calls   : 1
│   ├── Tokens in   : 312
│   ├── Tokens out  : 2,104
│   ├── Latency     : 3,812ms
│   └── Cost        : $0.0182
│
├── [analyst]    ████░░░░░░░░░░░░  Step 2/3
│   ├── ...
│
└── [writer]     ████████░░░░░░░░  Step 3/3
    └── ...
```

## Agents with Memory

Attach memory to an agent for session-persistent conversations:

```python
from mnemo import Agent, Memory

mem   = Memory()
agent = Agent(
    role="assistant",
    prompt="You are a helpful assistant.",
    memory=mem,
)

# Each call stores history under the session_id
r1 = await agent.run("My name is Abhiteja", session_id="u1")
r2 = await agent.run("What's my name?",     session_id="u1")
# r2.content → "Your name is Abhiteja."
```

## Structured JSON Output

Force an agent to respond with structured data:

```python
import json

extractor = Agent(
    role="extractor",
    prompt='Extract named entities from text.',
    output_json=True,
)

result = await extractor.run(
    "Abhiteja is building Mnemo in Hyderabad for the Claude developer ecosystem."
)

data = json.loads(result.content)
# {"people": ["Abhiteja"], "products": ["Mnemo"], "places": ["Hyderabad"], ...}
```
