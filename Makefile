.PHONY: install dev lint format typecheck test fix check infra up down load-test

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

infra:
	docker-compose up -d provider influxdb grafana

up:
	docker-compose up -d --build app

down:
	docker-compose down

load-test:
	docker-compose run --rm load-test
