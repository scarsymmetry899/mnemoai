.PHONY: install test lint format clean demo

install:
	pip install -e ".[dev]"

test:
	pytest tests/unit -v

test-all:
	pytest tests/ -v

lint:
	ruff check mnemo/
	mypy mnemo/

format:
	black mnemo/ tests/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .mnemo/ dist/ build/

demo:
	python demo.py all

demo-memory:
	python demo.py memory

demo-agents:
	python demo.py agents

demo-audit:
	python demo.py audit
