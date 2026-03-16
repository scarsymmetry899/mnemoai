---
title: Agent API
description: Full reference for Agent and Orchestrator.
---

# Agent API Reference

## Agent

```python
Agent(
    role: str,
    prompt: str,
    model: str = "claude-opus-4-5",
    memory = None,
    max_tokens: int = 2048,
    temperature: float = 0.7,
    output_json: bool = False,
)
```

### `await agent.run(task, context, session_id, extra_messages) → AgentResult`

Execute the agent on a task.

| Param | Type | Description |
|-------|------|-------------|
| `task` | `str` | The instruction or question |
| `context` | `Optional[str]` | Prior agent's output (injected as context block) |
| `session_id` | `Optional[str]` | Memory session for history persistence |
| `extra_messages` | `Optional[list]` | Additional messages to include |

### `agent.telemetry() → dict`

Returns cumulative stats: `total_calls`, `total_tokens`, `avg_latency_ms`, `total_cost_usd`.

---

## AgentResult

```python
@dataclass
class AgentResult:
    agent_id: str
    agent_role: str
    content: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    call_number: int
    cost_usd: float
```

---

## Orchestrator

```python
Orchestrator(name: str = "default", verbose: bool = True)
```

### `await orch.run(task, pipeline, session_id, initial_context) → PipelineResult`

Run a sequential pipeline of agents.

### `await orch.run_parallel(tasks, agent, session_id) → List[AgentResult]`

Run multiple independent tasks with the same agent concurrently.

### `orch.print_report()`

Print the debug tree for the most recent run.

---

## PipelineResult

```python
result.output          # str — final agent's content
result.steps           # List[AgentResult]
result.total_tokens    # int
result.total_cost_usd  # float
result.total_api_calls # int
result.total_latency_ms# float
```
