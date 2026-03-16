---
title: Backends
description: Configure storage backends for memory persistence.
---

# Storage Backends

## SQLite (Default)

Zero configuration. Data stored locally in `.mnemo/`. Best for development and single-server production.

```python
from mnemo import Memory

mem = Memory(backend="sqlite")          # default db_prefix is ".mnemo"
mem = Memory(backend="sqlite", db_prefix="/var/data/mnemo")  # custom path
```

Files created:
- `.mnemo/episodic.db` — conversation history
- `.mnemo/semantic.db` — user knowledge
- `.mnemo/audit.jsonl` — audit log

## Supabase (Coming in v0.2)

PostgreSQL + pgvector for production multi-server deployments.

```bash
pip install mnemo-ai[supabase]
```

```python
import os
os.environ["SUPABASE_URL"] = "https://your-project.supabase.co"
os.environ["SUPABASE_KEY"] = "your-anon-key"

mem = Memory(backend="supabase")
```

Required Supabase tables (SQL schema in `docs/assets/supabase-schema.sql`):
- `mnemo_episodes` — episodic memory
- `mnemo_facts` — semantic memory with vector column

## Pinecone (Coming in v0.3)

Pure vector semantic memory for large-scale knowledge bases.

```bash
pip install mnemo-ai[pinecone]
```

```python
import os
os.environ["PINECONE_API_KEY"] = "your-key"
os.environ["PINECONE_INDEX"]   = "mnemo-semantic"

mem = Memory(backend="pinecone")
# Note: episodic memory still uses SQLite; only semantic uses Pinecone
```

## Backend Roadmap

| Backend | Episodic | Semantic | Status |
|---------|----------|----------|--------|
| SQLite  | ✅ | ✅ | Available now |
| Supabase | ✅ | ✅ (pgvector) | v0.2 |
| Pinecone | — | ✅ | v0.3 |
| Redis   | ✅ (fast) | — | v0.3 |
