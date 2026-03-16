<div align="center">

<img src="https://img.shields.io/badge/status-active development-brightgreen?style=for-the-badge" />
<img src="https://img.shields.io/badge/built_for-Claude API-blueviolet?style=for-the-badge&logo=anthropic" />
<img src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge" />
<img src="https://img.shields.io/badge/python-3.10+-yellow?style=for-the-badge&logo=python" />

<br />
<br />

```
███╗   ███╗███╗   ██╗███████╗███╗   ███╗ ██████╗
████╗ ████║████╗  ██║██╔════╝████╗ ████║██╔═══██╗
██╔████╔██║██╔██╗ ██║█████╗  ██╔████╔██║██║   ██║
██║╚██╔╝██║██║╚██╗██║██╔══╝  ██║╚██╔╝██║██║   ██║
██║ ╚═╝ ██║██║ ╚████║███████╗██║ ╚═╝ ██║╚██████╔╝
╚═╝     ╚═╝╚═╝  ╚═══╝╚══════╝╚═╝     ╚═╝ ╚═════╝
```

### **The Missing Infrastructure Layer for Claude**
*Persistent Memory · Multi-Agent Orchestration · Safety-First Audit*

[**Quickstart**](#quickstart) · [**Architecture**](#architecture) · [**Docs**](#documentation) · [**Roadmap**](#roadmap) · [**Contributing**](#contributing)

</div>

---

## The Problem

Every developer building a production application on Claude hits the same three walls:

| Wall | Reality |
|------|---------|
| 🧠 **No memory** | Claude forgets everything between API calls. You reinvent episodic storage every time. |
| 🤖 **No standard agent protocol** | Multi-agent orchestration has no reference implementation. Everyone builds bespoke spaghetti. |
| 🔍 **No observability** | When Claude behaves unexpectedly, you have zero insight into why. |

There are generic solutions — LangChain, LlamaIndex, AutoGen — but **nothing built specifically and deeply for Claude's architecture, capabilities, and values.**

Mnemo is that thing.

---

## What Mnemo Is

```
┌─────────────────────────────────────────────────────────────┐
│                        Your Application                     │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                          MNEMO                              │
│                                                             │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│   │    Memory    │  │    Agent     │  │  Safety & Audit  │ │
│   │    Engine    │  │ Orchestrator │  │      Layer       │ │
│   └──────────────┘  └──────────────┘  └──────────────────┘ │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                       Claude API                            │
└─────────────────────────────────────────────────────────────┘
```

Mnemo sits between your application and the Claude API — a thin, powerful, standards-defining middleware layer with three pillars:

---

## The Three Pillars

### 🧠 Pillar 1 — Memory Engine

A pluggable, production-grade memory system with three distinct memory types that mirror how human cognition actually works:

**Episodic Memory** — What happened?
```python
from mnemo import Memory

mem = Memory(backend="supabase")

# Automatically store conversation turns
mem.episode.store(session_id="user_123", messages=conversation)

# Retrieve relevant past context
past = mem.episode.recall(session_id="user_123", limit=5)
```

**Semantic Memory** — What do we know?
```python
# Store facts about a user as vector embeddings
mem.semantic.learn("user_123", "User prefers concise responses and works in fintech")

# Retrieve relevant knowledge before prompting Claude
context = mem.semantic.query("user_123", "What does this user care about?")
```

**Working Memory** — What fits right now?
```python
# Intelligently compress context to fit Claude's window
compressed = mem.working.pack(
    system_prompt=system,
    history=full_history,
    target_tokens=180_000  # claude-3-5-sonnet context limit
)
```

**Supported Backends:**
- 🟢 SQLite (zero-config local dev)
- 🟢 Supabase (production PostgreSQL + vectors)
- 🟡 Pinecone (pure vector, coming soon)
- 🟡 Redis (high-speed working memory, coming soon)

---

### 🤖 Pillar 2 — Agent Orchestrator

A clean, composable protocol for spawning and coordinating Claude agents. No more bespoke glue code.

```python
from mnemo import Orchestrator, Agent

orch = Orchestrator()

# Define agents with roles
researcher = Agent(
    role="researcher",
    prompt="You find and synthesize information.",
    memory=mem
)

writer = Agent(
    role="writer",
    prompt="You turn research into polished prose.",
    memory=mem
)

# Delegate and coordinate
orch.add(researcher, writer)
result = await orch.run(
    task="Write a market analysis of AI infrastructure tooling",
    pipeline=[researcher >> writer]  # researcher feeds writer
)
```

**Agent Swarm Visualization** (built-in debugger):
```
[Orchestrator]
├── [Researcher Agent]    ← 3 API calls, 4.2s
│   ├── retrieved 12 memory chunks
│   └── produced 847 tokens of research
└── [Writer Agent]        ← 2 API calls, 3.1s
    ├── received researcher context
    └── produced final 1,203 token output
Total: 5 API calls · 7.3s · $0.0041
```

**Features:**
- Parent → child agent delegation
- Shared memory across agent swarms
- Parallel and sequential pipeline modes
- Automatic retry + fallback on agent failure
- Cost and latency telemetry per agent

---

### 🔍 Pillar 3 — Safety & Audit Layer

This is where Mnemo directly serves Anthropic's mission.

Every Claude decision routed through Mnemo is logged with full reasoning traceability:

```python
from mnemo import AuditedClient

client = AuditedClient(
    constitutional_check=True,   # Validate against Anthropic's principles
    drift_detection=True,        # Alert when behavior deviates from baseline
    log_backend="supabase"
)

response = await client.message(
    model="claude-opus-4-5",
    messages=[{"role": "user", "content": user_input}]
)

# Every call produces an audit record
print(response.audit)
# {
#   "call_id": "mnm_a1b2c3",
#   "timestamp": "2024-03-17T08:23:11Z",
#   "constitutional_flags": [],
#   "drift_score": 0.04,          ← how far from baseline behavior
#   "reasoning_chain": [...],
#   "input_tokens": 312,
#   "output_tokens": 847,
#   "latency_ms": 1243
# }
```

**Constitutional AI Checker:**
Validates Claude's responses against Anthropic's published Constitutional AI principles before returning them to your app. Flags potential issues before they reach users.

**Drift Detection:**
Establishes a behavioral baseline for your Claude deployment. Alerts you when outputs start deviating — catching prompt injection, jailbreaks, or unexpected model behavior before they become incidents.

---

## Quickstart

```bash
pip install mnemo-ai
```

```python
from mnemo import Memory, Orchestrator, AuditedClient
import anthropic

# Drop-in replacement for anthropic.Anthropic()
client = AuditedClient()
mem = Memory(backend="sqlite")  # zero config

# First conversation
response = await client.message(
    model="claude-opus-4-5",
    session_id="demo_user",
    memory=mem,
    messages=[{"role": "user", "content": "My name is Abhiteja and I work in AI."}]
)

# Second conversation — Claude now remembers
response = await client.message(
    model="claude-opus-4-5",
    session_id="demo_user",
    memory=mem,
    messages=[{"role": "user", "content": "What do you know about me?"}]
)

# Claude correctly responds with context from the first conversation
print(response.content)
# "You mentioned your name is Abhiteja and that you work in AI."
```

That's it. One import. Claude now has memory.

---

## Architecture

```
mnemo/
├── memory/
│   ├── episodic.py          # Conversation history storage + retrieval
│   ├── semantic.py          # Vector-based knowledge storage
│   ├── working.py           # Context window packing + compression
│   └── backends/
│       ├── sqlite.py
│       ├── supabase.py
│       └── pinecone.py      # coming soon
├── orchestrator/
│   ├── agent.py             # Agent primitive + role system
│   ├── orchestrator.py      # Pipeline coordination
│   ├── delegation.py        # Parent → child task passing
│   └── debugger.py          # Visual agent tree + telemetry
├── audit/
│   ├── client.py            # Audited wrapper around Anthropic SDK
│   ├── constitutional.py    # Constitutional AI compliance checker
│   ├── drift.py             # Behavioral baseline + drift detection
│   └── logger.py            # Pluggable audit log backends
└── utils/
    ├── tokenizer.py         # Accurate Claude token counting
    └── cost.py              # Real-time cost tracking
```

---

## Why Not LangChain?

| | LangChain | Mnemo |
|--|-----------|-------|
| **Designed for** | All LLMs (lowest common denominator) | Claude specifically |
| **Memory model** | Bolted-on, inconsistent | First-class, three-tier |
| **Agent protocol** | Complex, verbose | Clean, composable |
| **Safety layer** | None | Constitutional AI built-in |
| **Claude context window** | Generic | Optimized for 200k token window |
| **Audit trail** | None | Every call logged + traceable |
| **Bundle size** | Enormous | Minimal, zero unnecessary deps |

Mnemo does less than LangChain — and that's the point. It does one thing: make Claude production-ready.

---

## Roadmap

### v0.1 — Foundation *(current)*
- [x] SQLite episodic memory backend
- [x] Basic semantic memory with local embeddings
- [x] Working memory context packer
- [x] Single-agent audited client
- [x] Constitutional AI flag checker

### v0.2 — Agent Orchestration *(next)*
- [ ] Multi-agent pipeline protocol
- [ ] Shared memory across agent swarms
- [ ] Visual agent debugger (terminal UI)
- [ ] Supabase backend

### v0.3 — Production Hardening
- [ ] Pinecone + Redis backends
- [ ] Drift detection system
- [ ] Mnemo dashboard (web UI for audit logs)
- [ ] `npm` package for JS/TS developers

### v1.0 — The Standard
- [ ] Mnemo Memory Protocol (MMP) specification
- [ ] Official framework integrations
- [ ] Hosted cloud option (Mnemo Cloud)

---

## Documentation

Full docs at **[mnemo-ai.github.io/mnemo](https://mnemo-ai.github.io/mnemo)** *(coming soon)*

- [Quickstart Guide](docs/quickstart.md)
- [Memory Engine Deep Dive](docs/memory.md)
- [Agent Orchestration Guide](docs/agents.md)
- [Safety & Audit Reference](docs/safety.md)
- [Backend Configuration](docs/backends.md)
- [API Reference](docs/api.md)

---

## Contributing

Mnemo is built for the Claude developer community, by the Claude developer community.

**Good first issues:**
- [ ] Add Redis backend for working memory
- [ ] Write unit tests for episodic memory retrieval
- [ ] Add cost tracking to agent debugger output
- [ ] TypeScript/JS port of memory module
- [ ] Improve constitutional checker coverage

```bash
git clone https://github.com/mnemo-ai/mnemo
cd mnemo
pip install -e ".[dev]"
pytest tests/
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Philosophy

Claude is the most thoughtfully designed AI system available. It deserves infrastructure that matches that thoughtfulness.

Mnemo is not a wrapper. It's not a framework. It's the layer that was always missing — one that takes Claude's unique architecture, context window, and values seriously, and gives developers a standard way to build on top of them.

The goal is for Mnemo to be to Claude what Rails was to Ruby: the canonical, opinionated way to build production systems — so every developer stops reinventing the same wheel and starts actually building.

---

## License

MIT © [Abhiteja](https://github.com/abhiteja) · Built with ☕ and Claude API

---

<div align="center">

**If Mnemo saves you hours, give it a ⭐**

*Built for the Claude ecosystem. Not affiliated with Anthropic.*

</div>
