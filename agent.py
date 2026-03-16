"""
Agent — The fundamental building block of Mnemo's orchestration layer.

Each Agent wraps a Claude model invocation with:
- A defined role and system prompt
- Optional memory attachment
- Telemetry (latency, token cost, call count)
- Structured output support
"""

import time
import uuid
import json
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field


@dataclass
class AgentResult:
    """The output of a single agent invocation."""
    agent_id: str
    agent_role: str
    content: str                        # The actual text response
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    call_number: int = 1
    cost_usd: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def __str__(self) -> str:
        return self.content


# Claude pricing per million tokens (as of 2025)
PRICING = {
    "claude-opus-4-5":          {"input": 15.0,  "output": 75.0},
    "claude-sonnet-4-20250514": {"input": 3.0,   "output": 15.0},
    "claude-haiku-4-5-20251001":{"input": 0.8,   "output": 4.0},
    "default":                  {"input": 3.0,   "output": 15.0},
}


def _estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = PRICING.get(model, PRICING["default"])
    return (
        input_tokens  / 1_000_000 * pricing["input"] +
        output_tokens / 1_000_000 * pricing["output"]
    )


class Agent:
    """
    A role-scoped Claude agent.

    Args:
        role:           Short label for this agent (e.g. "researcher", "writer")
        prompt:         System prompt defining the agent's behavior and scope.
        model:          Claude model to use.
        memory:         Optional Memory object for session persistence.
        max_tokens:     Max output tokens.
        temperature:    Sampling temperature (0.0 = deterministic).
        output_json:    If True, instruct the agent to respond in JSON only.

    Usage:
        researcher = Agent(
            role="researcher",
            prompt="You are a research analyst. Be thorough and cite sources.",
        )
        result = await researcher.run("What are the top AI infrastructure companies?")
        print(result.content)
        print(f"Cost: ${result.cost_usd:.4f} | Latency: {result.latency_ms:.0f}ms")
    """

    def __init__(
        self,
        role: str,
        prompt: str,
        model: str = "claude-opus-4-5",
        memory=None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        output_json: bool = False,
    ):
        self.id = str(uuid.uuid4())[:8]
        self.role = role
        self.prompt = prompt
        self.model = model
        self.memory = memory
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.output_json = output_json

        # Telemetry
        self._call_count = 0
        self._total_input_tokens = 0
        self._total_output_tokens = 0
        self._total_latency_ms = 0.0
        self._results: List[AgentResult] = []

    def _build_system(self, extra_context: Optional[str] = None) -> str:
        """Assemble the full system prompt."""
        parts = [self.prompt]
        if extra_context:
            parts.append(extra_context)
        if self.output_json:
            parts.append(
                "IMPORTANT: You must respond ONLY with valid JSON. "
                "No preamble, no explanation, no markdown fences. Raw JSON only."
            )
        return "\n\n".join(parts)

    async def run(
        self,
        task: str,
        context: Optional[str] = None,
        session_id: Optional[str] = None,
        extra_messages: Optional[List[Dict[str, str]]] = None,
    ) -> AgentResult:
        """
        Execute a task and return a structured result.

        Args:
            task:           The instruction or question for this agent.
            context:        Optional additional context to prepend (e.g. from another agent).
            session_id:     If provided and memory is attached, loads + saves history.
            extra_messages: Additional messages to include before the task.
        """
        import anthropic
        client = anthropic.Anthropic()

        # Build system prompt
        semantic_ctx = None
        if self.memory and session_id:
            semantic_ctx = self.memory.semantic.build_context(session_id)

        system = self._build_system(extra_context=semantic_ctx)

        # Build messages array
        messages: List[Dict[str, str]] = []

        # Load history if memory + session are provided
        if self.memory and session_id:
            messages = self.memory.episode.recall_as_messages(session_id, limit=20)

        # Prepend extra messages
        if extra_messages:
            messages.extend(extra_messages)

        # Build the user message (optionally prepend context from another agent)
        if context:
            user_content = f"## Context from previous step\n\n{context}\n\n---\n\n## Your task\n\n{task}"
        else:
            user_content = task

        messages.append({"role": "user", "content": user_content})

        # Call the API with telemetry
        t0 = time.time()
        self._call_count += 1

        response = client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=messages,
        )

        latency_ms = (time.time() - t0) * 1000
        content = response.content[0].text
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost = _estimate_cost(self.model, input_tokens, output_tokens)

        # Update telemetry
        self._total_input_tokens += input_tokens
        self._total_output_tokens += output_tokens
        self._total_latency_ms += latency_ms

        # Store in memory if session provided
        if self.memory and session_id:
            self.memory.episode.store(session_id, "user", user_content)
            self.memory.episode.store(session_id, "assistant", content)

        result = AgentResult(
            agent_id=self.id,
            agent_role=self.role,
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            call_number=self._call_count,
            cost_usd=cost,
        )
        self._results.append(result)
        return result

    def telemetry(self) -> Dict[str, Any]:
        """Return cumulative telemetry for this agent."""
        return {
            "agent_id": self.id,
            "role": self.role,
            "model": self.model,
            "total_calls": self._call_count,
            "total_input_tokens": self._total_input_tokens,
            "total_output_tokens": self._total_output_tokens,
            "total_tokens": self._total_input_tokens + self._total_output_tokens,
            "total_latency_ms": round(self._total_latency_ms, 1),
            "avg_latency_ms": round(
                self._total_latency_ms / max(1, self._call_count), 1
            ),
            "total_cost_usd": round(
                _estimate_cost(
                    self.model,
                    self._total_input_tokens,
                    self._total_output_tokens,
                ),
                6,
            ),
        }

    def reset_telemetry(self):
        """Reset all telemetry counters."""
        self._call_count = 0
        self._total_input_tokens = 0
        self._total_output_tokens = 0
        self._total_latency_ms = 0.0
        self._results = []

    def __repr__(self) -> str:
        return f"Agent(role={self.role!r}, model={self.model!r}, calls={self._call_count})"
