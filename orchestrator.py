"""
Orchestrator — Coordinates multiple Agents in sequential or parallel pipelines.

The core abstraction is the Pipeline: an ordered list of Agents where each
agent's output becomes the next agent's context.

Usage:
    orch = Orchestrator()
    result = await orch.run(
        task="Analyse the state of AI infrastructure tooling",
        pipeline=[researcher, analyst, writer],  # sequential
    )
    orch.print_report()
"""

import asyncio
import time
from typing import List, Optional, Dict, Any
from mnemo.orchestrator.agent import Agent, AgentResult
from mnemo.orchestrator.debugger import DebugTree


class PipelineResult:
    """The complete output of an orchestrated pipeline run."""

    def __init__(
        self,
        task: str,
        steps: List[AgentResult],
        total_latency_ms: float,
    ):
        self.task = task
        self.steps = steps
        self.total_latency_ms = total_latency_ms

        # The final step's output is the pipeline output
        self.output = steps[-1].content if steps else ""

    @property
    def total_tokens(self) -> int:
        return sum(s.total_tokens for s in self.steps)

    @property
    def total_cost_usd(self) -> float:
        return sum(s.cost_usd for s in self.steps)

    @property
    def total_api_calls(self) -> int:
        return len(self.steps)

    def __str__(self) -> str:
        return self.output


class Orchestrator:
    """
    Coordinates a pipeline of Agents to complete a complex task.

    Each agent in the pipeline receives the previous agent's output
    as context, building progressively richer results.

    Args:
        name:       Label for this orchestrator instance (for logging).
        verbose:    Print progress to console during execution.

    Example:
        # Build a research + writing pipeline
        researcher = Agent(
            role="researcher",
            prompt="You find and synthesize technical information. Be exhaustive.",
        )
        analyst = Agent(
            role="analyst",
            prompt="You identify key insights and competitive dynamics from research.",
        )
        writer = Agent(
            role="writer",
            prompt="You write clear, compelling prose for a technical audience.",
        )

        orch = Orchestrator(verbose=True)
        result = await orch.run(
            task="Write a market analysis of AI infrastructure tooling",
            pipeline=[researcher, analyst, writer],
        )
        print(result.output)
        orch.print_report()
    """

    def __init__(self, name: str = "default", verbose: bool = True):
        self.name = name
        self.verbose = verbose
        self._runs: List[PipelineResult] = []

    async def run(
        self,
        task: str,
        pipeline: List[Agent],
        session_id: Optional[str] = None,
        initial_context: Optional[str] = None,
    ) -> PipelineResult:
        """
        Execute a sequential pipeline of agents.

        Args:
            task:               The top-level task to complete.
            pipeline:           Ordered list of Agent objects.
            session_id:         Optional memory session ID.
            initial_context:    Optional context to pass to the first agent.

        Returns:
            PipelineResult with output, steps, and telemetry.
        """
        if not pipeline:
            raise ValueError("Pipeline must contain at least one Agent.")

        steps: List[AgentResult] = []
        current_context = initial_context
        t0 = time.time()

        if self.verbose:
            self._print_header(task, pipeline)

        for i, agent in enumerate(pipeline):
            step_num = i + 1

            if self.verbose:
                print(f"\n  ⟳ Step {step_num}/{len(pipeline)} → [{agent.role.upper()}]")

            result = await agent.run(
                task=task,
                context=current_context,
                session_id=session_id,
            )

            steps.append(result)

            if self.verbose:
                self._print_step_result(result, step_num, len(pipeline))

            # This agent's output becomes the next agent's context
            current_context = result.content

        total_latency_ms = (time.time() - t0) * 1000
        pipeline_result = PipelineResult(
            task=task,
            steps=steps,
            total_latency_ms=total_latency_ms,
        )
        self._runs.append(pipeline_result)

        if self.verbose:
            self._print_footer(pipeline_result)

        return pipeline_result

    async def run_parallel(
        self,
        tasks: List[str],
        agent: Agent,
        session_id: Optional[str] = None,
    ) -> List[AgentResult]:
        """
        Run multiple independent tasks with the same agent in parallel.

        Useful for: batch summarisation, parallel research, multi-query retrieval.

        Args:
            tasks:      List of task strings to run concurrently.
            agent:      The agent to use for all tasks.
            session_id: Optional shared session ID.

        Returns:
            List of AgentResults in same order as input tasks.
        """
        if self.verbose:
            print(f"\n  ⚡ Running {len(tasks)} tasks in parallel with [{agent.role.upper()}]")

        coroutines = [
            agent.run(task=task, session_id=session_id)
            for task in tasks
        ]
        results = await asyncio.gather(*coroutines)

        if self.verbose:
            total_tokens = sum(r.total_tokens for r in results)
            total_cost = sum(r.cost_usd for r in results)
            print(f"     ✓ Done · {total_tokens:,} tokens · ${total_cost:.4f}")

        return list(results)

    def print_report(self):
        """Print a full telemetry tree for the most recent pipeline run."""
        if not self._runs:
            print("No runs recorded yet.")
            return

        run = self._runs[-1]
        tree = DebugTree(run)
        tree.print()

    # ──────────────────────────────────────────
    # Internal print helpers
    # ──────────────────────────────────────────

    def _print_header(self, task: str, pipeline: List[Agent]):
        width = 60
        print(f"\n{'═' * width}")
        print(f"  MNEMO ORCHESTRATOR  ·  {self.name}")
        print(f"{'═' * width}")
        print(f"  Task    : {task[:50]}{'...' if len(task) > 50 else ''}")
        pipeline_str = " → ".join(f"[{a.role}]" for a in pipeline)
        print(f"  Pipeline: {pipeline_str}")
        print(f"{'─' * width}")

    def _print_step_result(self, result: AgentResult, step: int, total: int):
        print(f"     ✓ {result.latency_ms:.0f}ms · "
              f"{result.total_tokens:,} tokens · "
              f"${result.cost_usd:.4f}")
        # Preview first 120 chars of output
        preview = result.content.replace("\n", " ")[:120]
        print(f"     ↳ {preview}{'...' if len(result.content) > 120 else ''}")

    def _print_footer(self, result: PipelineResult):
        width = 60
        print(f"\n{'─' * width}")
        print(f"  ✅ Pipeline complete")
        print(f"     {result.total_api_calls} API calls · "
              f"{result.total_tokens:,} tokens · "
              f"${result.total_cost_usd:.4f} · "
              f"{result.total_latency_ms:.0f}ms total")
        print(f"{'═' * width}\n")
