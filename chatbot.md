---
title: "Example: Persistent Chatbot"
description: Build a Claude chatbot that remembers users across sessions.
---

# Example: Persistent Chatbot

A production-grade Claude chatbot with full memory — episodic history, user knowledge, and audit logging.

```python
import asyncio
from mnemo import Memory, AuditedClient

mem    = Memory()
client = AuditedClient(constitutional_check=True)

SYSTEM = """You are a helpful personal assistant.
You remember users across conversations and personalise your responses.
Be concise and direct."""

async def chat(session_id: str, user_input: str) -> str:
    response = await client.message(
        model="claude-opus-4-5",
        system=SYSTEM,
        messages=[{"role": "user", "content": user_input}],
        session_id=session_id,
        memory=mem,
    )
    return response.content

async def main():
    session = "user_abhiteja"

    # Teach facts about this user upfront
    mem.semantic.learn(session, "User's name is Abhiteja, based in Hyderabad")
    mem.semantic.learn(session, "Prefers short answers, dislikes over-explanation")
    mem.semantic.learn(session, "Works in AI, building developer tools")

    # Simulate a conversation across two Python runs
    print(await chat(session, "Hey, who am I?"))
    print(await chat(session, "What project should I focus on today?"))
    print(await chat(session, "Remind me what we talked about last time."))

asyncio.run(main())
```

## Key points

- `session_id` scopes all memory to a single user
- `mem.semantic.learn()` facts persist indefinitely across sessions
- Episodic history is automatically stored and recalled
- Constitutional AI checks run on every response
