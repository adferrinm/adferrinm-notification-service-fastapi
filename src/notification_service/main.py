from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from notification_service.api.v1.router import router
from notification_service.config import Settings
from notification_service.infrastructure.provider.http_provider import (
    HttpProviderClient,
)
from notification_service.infrastructure.queue.asyncio_queue import AsyncIOJobQueue
from notification_service.infrastructure.repository.in_memory import (
    InMemoryRequestRepository,
)
from notification_service.workers.lifespan import start_worker_pool, stop_worker_pool


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings: Settings = app.state.settings

    app.state.repository = InMemoryRequestRepository()
    app.state.queue = AsyncIOJobQueue()

    app.state.http_client = httpx.AsyncClient(
        base_url=settings.provider_base_url,
        timeout=settings.provider_timeout_seconds,
    )
    app.state.provider = HttpProviderClient(app.state.http_client, settings)

    app.state.worker_tasks = start_worker_pool(
        concurrency=settings.worker_concurrency,
        queue=app.state.queue,
        repository=app.state.repository,
        provider=app.state.provider,
    )

    yield

    await stop_worker_pool(app.state.worker_tasks)
    await app.state.http_client.aclose()


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings()

    app = FastAPI(
        title="Notification Service",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings

    app.include_router(router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
