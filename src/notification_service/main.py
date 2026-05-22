from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from notification_service.api.v1.router import router
from notification_service.config import Settings
from notification_service.infrastructure.repository.in_memory import (
    InMemoryRequestRepository,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    app.state.repository = InMemoryRequestRepository()
    # M11: start worker pool and httpx client here
    yield
    # M11: graceful shutdown here


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings()

    app = FastAPI(
        title="Notification Service",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.include_router(router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
