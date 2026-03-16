---
title: "Example: Research Pipeline"
description: A three-agent pipeline that researches, analyses, and writes.
---

# Example: Research Pipeline

Three agents collaborate sequentially — each one's output feeds the next.

```python
import asyncio
from mnemo import Agent, Orchestrator

async def main():
    researcher = Agent(
        role="researcher",
        prompt=(
            "You are a technical researcher. Produce a structured summary covering: "
            "key players, technical landscape, recent developments, and open problems."
        ),
    )
    analyst = Agent(
        role="analyst",
        prompt=(
            "You are a strategic analyst. Extract: "
            "the 3 most important insights, key competitive dynamics, "
            "and the single biggest opportunity. Bullet points only."
        ),
        max_tokens=512,
    )
    writer = Agent(
        role="writer",
        prompt=(
            "You write for a developer audience. "
            "Given the analysis, write a crisp 3-paragraph executive summary. "
            "Lead with the most important thing. No filler."
        ),
        max_tokens=512,
    )

    orch   = Orchestrator(name="research-pipeline", verbose=True)
    result = await orch.run(
        task="The state of open-source memory systems for LLMs in 2025",
        pipeline=[researcher, analyst, writer],
    )

    print("=" * 60)
    print("FINAL REPORT")
    print("=" * 60)
    print(result.output)

    # Print the full telemetry tree
    orch.print_report()

asyncio.run(main())
```

## Running it in parallel

Run research on multiple topics simultaneously:

```python
topics = [
    "LangChain memory architecture and limitations",
    "Mem0 architecture and use cases",
    "LlamaIndex memory modules",
]

summaries = await orch.run_parallel(tasks=topics, agent=researcher)
combined  = "\n\n".join(r.content for r in summaries)

# Feed all three summaries to analyst and writer
final = await orch.run(
    task="Comparative analysis of LLM memory libraries",
    pipeline=[analyst, writer],
    initial_context=combined,
)
print(final.output)
```
