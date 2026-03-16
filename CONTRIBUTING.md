# Contributing to Mnemo

Thank you for helping build the standard memory layer for Claude. Every contribution makes the Claude developer ecosystem better.

## Getting Started

```bash
git clone https://github.com/mnemo-ai/mnemo
cd mnemo
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest tests/ -v
```

All tests pass without an API key — we mock external calls in the test suite.

## Good First Issues

Look for issues labelled `good first issue` on GitHub. Current open ones:

- Add Redis backend for working memory
- TypeScript/JS port of the memory module  
- Write integration tests for the Orchestrator
- Add cost tracking to the agent debugger output
- Improve constitutional checker keyword coverage
- Add Pinecone backend for semantic memory

## Code Style

We use `black` for formatting and `ruff` for linting:

```bash
black mnemo/
ruff check mnemo/
```

## Pull Request Guidelines

1. Fork the repo and create a branch: `git checkout -b feat/redis-backend`
2. Write tests for new functionality
3. Ensure `pytest tests/` passes
4. Open a PR with a clear description of what you changed and why

## Project Structure

```
mnemo/
├── memory/          ← Three-tier memory system
├── orchestrator/    ← Agent and pipeline primitives
├── audit/           ← Constitutional AI + observability
└── utils/           ← Token counting, cost tracking (coming soon)

tests/               ← Unit tests (no API key required)
demo.py              ← End-to-end demonstration
```

## Philosophy

Mnemo does less than LangChain — on purpose. We build one thing deeply rather than many things broadly. Every PR should make Mnemo more reliable, more observable, or more specifically suited to Claude's unique capabilities.

## License

By contributing, you agree your code is licensed under MIT.
