import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager

import httpx
import structlog
from fastapi import FastAPI, Request, Response

from notification_service.api.v1.router import router
from notification_service.config import Settings
from notification_service.infrastructure.logging.setup import configure_logging
from notification_service.infrastructure.provider.http_provider import (
    HttpProviderClient,
)
from notification_service.infrastructure.queue.asyncio_queue import AsyncIOJobQueue
from notification_service.infrastructure.repository.in_memory import (
    InMemoryRequestRepository,
)
from notification_service.workers.lifespan import start_worker_pool, stop_worker_pool

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings: Settings = app.state.settings
    configure_logging(settings.log_level, settings.log_format)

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

    logger.info("startup_complete", worker_concurrency=settings.worker_concurrency)
    yield

    await stop_worker_pool(app.state.worker_tasks)
    await app.state.http_client.aclose()
    logger.info("shutdown_complete")


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings()

    app = FastAPI(
        title="Notification Service",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings

    @app.middleware("http")
    async def correlation_id_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(correlation_id=correlation_id)
        response: Response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response

    app.include_router(router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
