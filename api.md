---
title: API Overview
description: Complete reference for all Mnemo public classes and methods.
---

# API Reference

## Import Map

```python
from mnemo import Memory           # Unified memory facade
from mnemo import EpisodicMemory   # Pillar 1a
from mnemo import SemanticMemory   # Pillar 1b
from mnemo import WorkingMemory    # Pillar 1c
from mnemo import Agent            # Pillar 2a
from mnemo import Orchestrator     # Pillar 2b
from mnemo import AuditedClient    # Pillar 3
```

## Quick Class Reference

| Class | Pillar | Description |
|-------|--------|-------------|
| `Memory` | 1 | Unified facade — all three memory tiers in one object |
| `EpisodicMemory` | 1 | Conversation history storage and retrieval |
| `SemanticMemory` | 1 | Fact storage with keyword-based retrieval |
| `WorkingMemory` | 1 | Context window packing and token budget management |
| `Agent` | 2 | Role-scoped Claude invocation with telemetry |
| `Orchestrator` | 2 | Pipeline and parallel agent coordination |
| `AuditedClient` | 3 | Drop-in Claude client with logging and safety checks |

See individual reference pages for full method signatures.
