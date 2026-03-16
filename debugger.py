"""
DebugTree — Visual telemetry tree for pipeline runs.

Prints a clean, readable breakdown of every agent's performance,
token usage, and cost — like a profiler for your agent pipelines.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mnemo.orchestrator.orchestrator import PipelineResult


class DebugTree:
    """
    Renders a visual telemetry report for a completed pipeline run.

    Example output:
    ╔══════════════════════════════════════════════════════════╗
    ║  MNEMO PIPELINE REPORT                                  ║
    ╠══════════════════════════════════════════════════════════╣
    ║  Task: Write a market analysis of AI infrastructure     ║
    ╚══════════════════════════════════════════════════════════╝

    [Orchestrator]  3 steps · 4,821 tokens · $0.0234 · 9.4s
    │
    ├── [researcher]  ████████████░░░░  Step 1/3
    │   ├── API calls   : 1
    │   ├── Tokens in   : 312
    │   ├── Tokens out  : 1,847
    │   ├── Latency     : 3,241ms
    │   └── Cost        : $0.0142
    │
    ├── [analyst]    ████░░░░░░░░░░░░  Step 2/3
    │   ├── ...
    │
    └── [writer]     ████████░░░░░░░░  Step 3/3
        └── ...
    """

    WIDTH = 62

    def __init__(self, result: "PipelineResult"):
        self.result = result

    def print(self):
        r = self.result
        w = self.WIDTH

        print(f"\n╔{'═' * (w - 2)}╗")
        print(f"║  MNEMO PIPELINE REPORT{' ' * (w - 24)}║")
        print(f"╠{'═' * (w - 2)}╣")
        task_display = r.task[:w - 10]
        print(f"║  Task: {task_display}{' ' * (w - 10 - len(task_display))}║")
        print(f"╚{'═' * (w - 2)}╝")

        # Summary line
        print(
            f"\n[Orchestrator]  "
            f"{r.total_api_calls} steps · "
            f"{r.total_tokens:,} tokens · "
            f"${r.total_cost_usd:.4f} · "
            f"{r.total_latency_ms / 1000:.1f}s total"
        )
        print("│")

        n = len(r.steps)
        for i, step in enumerate(r.steps):
            is_last = i == n - 1
            connector = "└──" if is_last else "├──"
            child_prefix = "    " if is_last else "│   "

            # Progress bar for this step's share of total tokens
            share = step.total_tokens / max(1, r.total_tokens)
            bar_filled = int(share * 16)
            bar = "█" * bar_filled + "░" * (16 - bar_filled)

            print(
                f"{connector} [{step.agent_role}]  "
                f"{bar}  "
                f"Step {i + 1}/{n}"
            )

            rows = [
                ("API calls",  str(step.call_number)),
                ("Tokens in",  f"{step.input_tokens:,}"),
                ("Tokens out", f"{step.output_tokens:,}"),
                ("Latency",    f"{step.latency_ms:.0f}ms"),
                ("Cost",       f"${step.cost_usd:.4f}"),
            ]

            for j, (label, value) in enumerate(rows):
                row_connector = "└──" if j == len(rows) - 1 else "├──"
                print(f"{child_prefix}{row_connector} {label:<12}: {value}")

            if not is_last:
                print("│")

        print()
        print("─" * w)
        print(
            f"  Final output: {len(r.output):,} chars · "
            f"{r.output.count(chr(10)) + 1} lines"
        )
        print("─" * w)
