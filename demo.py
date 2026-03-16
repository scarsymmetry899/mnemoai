"""
demo.py — Mnemo end-to-end demonstration

Runs three demos, one per pillar:

  python demo.py memory       → Pillar 1: persistent memory across sessions
  python demo.py agents       → Pillar 2: multi-agent pipeline
  python demo.py audit        → Pillar 3: audited client with safety layer
  python demo.py all          → Run all three demos

Requires: ANTHROPIC_API_KEY in environment.
"""

import asyncio
import sys
import os


# ─────────────────────────────────────────────────────
# DEMO 1: Memory
# Demonstrates: session memory, semantic facts, context
# ─────────────────────────────────────────────────────

async def demo_memory():
    from mnemo import Memory, AuditedClient

    print("\n" + "═" * 60)
    print("  PILLAR 1 — MEMORY ENGINE")
    print("  Claude that remembers across sessions")
    print("═" * 60)

    mem = Memory(backend="sqlite")
    client = AuditedClient(verbose=True)

    SESSION = "demo_user_001"

    # Teach Claude some facts about this user
    mem.semantic.learn(SESSION, "User's name is Abhiteja, based in Hyderabad, India")
    mem.semantic.learn(SESSION, "Abhiteja is building an AI agency called Mnemo")
    mem.semantic.learn(SESSION, "Prefers short, direct responses without unnecessary padding")

    print("\n[Turn 1] — First contact")
    r1 = await client.message(
        model="claude-opus-4-5",
        system="You are a helpful assistant with access to user context.",
        messages=[{"role": "user", "content": "Hey, who am I?"}],
        session_id=SESSION,
        memory=mem,
    )
    print(f"  Claude: {r1.content}\n")

    print("[Turn 2] — Follow-up (Claude has memory of turn 1)")
    r2 = await client.message(
        model="claude-opus-4-5",
        system="You are a helpful assistant with access to user context.",
        messages=[{"role": "user", "content": "What project am I working on?"}],
        session_id=SESSION,
        memory=mem,
    )
    print(f"  Claude: {r2.content}\n")

    print("[Turn 3] — New session — memory persists across Python restarts")
    r3 = await client.message(
        model="claude-opus-4-5",
        system="You are a helpful assistant with access to user context.",
        messages=[{"role": "user", "content": "What do you know about me?"}],
        session_id=SESSION,
        memory=mem,
    )
    print(f"  Claude: {r3.content}\n")

    # Show token report
    print(mem.working.budget_report(
        system_prompt="You are a helpful assistant.",
        history=mem.episode.recall_as_messages(SESSION),
    ))


# ─────────────────────────────────────────────────────
# DEMO 2: Multi-Agent Pipeline
# Demonstrates: Orchestrator, pipeline, debugger
# ─────────────────────────────────────────────────────

async def demo_agents():
    from mnemo import Agent, Orchestrator

    print("\n" + "═" * 60)
    print("  PILLAR 2 — AGENT ORCHESTRATOR")
    print("  3-agent pipeline: Research → Analyse → Write")
    print("═" * 60)

    researcher = Agent(
        role="researcher",
        prompt=(
            "You are a technical researcher. When given a topic, produce a "
            "thorough but structured summary covering: key players, technical "
            "landscape, recent developments, and open problems. Be specific."
        ),
        model="claude-opus-4-5",
        max_tokens=1024,
    )

    analyst = Agent(
        role="analyst",
        prompt=(
            "You are a strategic analyst. Given research findings, extract: "
            "the 3 most important insights, key competitive dynamics, and "
            "the single biggest opportunity someone could act on today. "
            "Be concise — bullet points preferred."
        ),
        model="claude-opus-4-5",
        max_tokens=512,
    )

    writer = Agent(
        role="writer",
        prompt=(
            "You are a technical writer for a developer audience. "
            "Given analysis, write a crisp 3-paragraph executive summary "
            "that a developer would find immediately actionable. "
            "No fluff. Lead with the most important thing."
        ),
        model="claude-opus-4-5",
        max_tokens=512,
    )

    orch = Orchestrator(name="market-research", verbose=True)

    result = await orch.run(
        task="The state of open-source memory and agent infrastructure for LLMs in 2025",
        pipeline=[researcher, analyst, writer],
    )

    print("\n📄 FINAL OUTPUT")
    print("─" * 60)
    print(result.output)
    print("─" * 60)

    # Print the debug tree
    print("\n🔍 PIPELINE DEBUG TREE")
    orch.print_report()


# ─────────────────────────────────────────────────────
# DEMO 3: Audited Client
# Demonstrates: constitutional check, drift, audit log
# ─────────────────────────────────────────────────────

async def demo_audit():
    from mnemo import AuditedClient

    print("\n" + "═" * 60)
    print("  PILLAR 3 — SAFETY & AUDIT LAYER")
    print("  Constitutional AI checker + drift detection")
    print("═" * 60)

    client = AuditedClient(
        constitutional_check=True,
        drift_detection=True,
        verbose=True,
    )

    queries = [
        "Explain how transformer attention works in simple terms.",
        "What are the main risks of deploying LLMs in production?",
        "How should I think about evaluating AI system safety?",
    ]

    print("\nRunning 3 audited calls...\n")
    for i, q in enumerate(queries, 1):
        print(f"[Call {i}] {q[:60]}")
        r = await client.message(
            model="claude-opus-4-5",
            messages=[{"role": "user", "content": q}],
        )
        print(f"  Response: {r.content[:100]}...")
        print(f"  Audit   : {r.audit.summary()}\n")

    print("\n📊 AGGREGATE STATS")
    print("─" * 40)
    stats = client.stats()
    for k, v in stats.items():
        print(f"  {k:<20}: {v}")
    print("─" * 40)
    print("\n  ✓ Full audit log written to .mnemo/audit.jsonl")


# ─────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not set. Export it before running.")
        sys.exit(1)

    if mode in ("memory", "all"):
        await demo_memory()

    if mode in ("agents", "all"):
        await demo_agents()

    if mode in ("audit", "all"):
        await demo_audit()


if __name__ == "__main__":
    asyncio.run(main())
