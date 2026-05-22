.PHONY: install dev lint format typecheck test fix check

install:
	uv sync --extra dev

dev:
	uv run uvicorn notification_service.main:app --reload --host 0.0.0.0 --port 5000

lint:
	uv run ruff check src/ tests/

format:
	uv run ruff format --check src/ tests/

typecheck:
	uv run mypy src/

test:
	uv run pytest

fix:
	uv run ruff check --fix src/ tests/
	uv run ruff format src/ tests/

check: fix lint format typecheck test
