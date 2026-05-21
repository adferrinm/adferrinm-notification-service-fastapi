# Notification Service

## Overview

An async notification service that mediates between clients and an external provider.
Clients register notification requests and trigger their processing independently;
the service queues jobs, dispatches them to workers, and tracks status through a
simple state machine. Built with FastAPI and a hexagonal architecture designed for
resilience under load.

## Tech Stack

| Concern | Choice | Justification |
|---|---|---|
| Language | Python 3.12 | Modern syntax, performance, broad async support |
| Web framework | FastAPI | Async-native, Pydantic v2 integration, automatic OpenAPI, top-tier perf for I/O-bound work |
| ASGI server | uvicorn | Standard pairing for FastAPI; production-grade async server |
| Validation | Pydantic v2 | Built into FastAPI; strict typing, fast, zero boilerplate |
| HTTP client | httpx (async) | Async, supports timeouts and connection pooling; pairs naturally with FastAPI's test client |
| Retry / backoff | tenacity | Declarative, battle-tested, composes cleanly with async |
| Queue | asyncio.Queue (in-process) | Zero infra cost; native to Python; sufficient for a single-process service |
| State store | In-memory dict + asyncio.Lock | Sufficient for the evaluation scope; architecture makes the swap to persistence trivial |
| Logging | structlog | Structured JSON logs with correlation IDs; plays well with async contexts |
| Configuration | pydantic-settings | Env-driven, validated, typed |
| Package manager | uv | Single tool replacing pip + venv + pip-tools; 10-100x faster; reproducible lockfile |
| Test runner | pytest + pytest-asyncio + httpx | Standard async-testing stack |
| Provider mocking | respx | httpx-aware request mocking; clean syntax |
| Lint + format | ruff | One tool replacing flake8 + isort + pyupgrade + black |
| Type checker | mypy (strict) | Catches contract errors at development time |
| Container | Docker (multi-stage) | Required by the exercise; production-grade slim runtime image |
| CI | GitHub Actions | Lint + types + tests on every push and PR |

## Getting Started

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) — install with `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Docker + Docker Compose (for the full stack and load tests)

### Install

```bash
uv sync --extra dev
```

### Available commands

```bash
make install     # install all dependencies (app + dev)
make dev         # run the service locally with hot reload on port 5000
make lint        # ruff check
make format      # ruff format --check
make typecheck   # mypy strict
make test        # pytest
```

### Run with Docker Compose

```bash
# Start external infrastructure (provider, InfluxDB, Grafana)
docker-compose up -d provider influxdb grafana

# Build and start the service
docker-compose up -d --build app
```

## API

<!-- TODO: add after M8/M9/M12 -->

## Architecture

<!-- TODO: add Mermaid diagrams and folder structure after M11 -->

## Resilience

<!-- TODO: add timeout policy, retry policy, graceful shutdown after M14 -->

## Configuration

<!-- TODO: add env vars table after M7 -->

## Testing

<!-- TODO: add testing strategy and how to run after M9 -->

## Load Testing

<!-- TODO: add k6 instructions and Grafana scorecard after M17 -->

## CI

<!-- TODO: add CI description after M16 -->

## Decisions / Trade-offs

### Why `asyncio.Queue` over Redis / Celery / RabbitMQ

The exercise runs as a single containerized service — multi-process scaling is out of scope.
`asyncio.Queue` + a pool of async workers in the same process is the simplest design that
satisfies the contract: receive → enqueue → process → update status. No external infrastructure
means fewer moving parts to fail under load.

**Acknowledged trade-off:** queue and state do not survive a process restart. In production,
swap `asyncio.Queue` for Redis Streams or RabbitMQ. The architecture uses Ports & Adapters
precisely for this: only `infrastructure/queue/` and `infrastructure/repository/` change.
Nothing in the domain or API layer needs to know.

### Why an in-memory repository

Same reasoning as the queue. The evaluation does not require durability. The `RequestRepository`
Protocol in `domain/ports.py` is the only interface the rest of the system sees — swapping to
a PostgreSQL-backed implementation is a self-contained change in `infrastructure/repository/`.

### Why a single uvicorn process

The in-memory queue and state are bound to one process. Running multiple uvicorn workers would
give each its own isolated queue and state — requests submitted to worker A would be invisible
to worker B. Concurrency is achieved through async workers within the single process, controlled
by `WORKER_CONCURRENCY`.

### Why FastAPI over Flask / Django REST Framework

The load test punishes blocking code. FastAPI is async-native: every request handler runs in
the event loop and yields control during I/O, allowing a single process to handle many
concurrent requests. Flask and DRF are synchronous by default — blocking on the provider call
would stall the entire thread.

Additional benefits: Pydantic v2 validation with no boilerplate, automatic OpenAPI at `/docs`,
and first-class `httpx` integration for testing without a running server.
