import asyncio

import httpx
import pytest
import respx
from httpx import ASGITransport, AsyncClient

from notification_service.config import Settings
from notification_service.domain.models import (
    NotificationRequest,
    NotificationType,
    Status,
)
from notification_service.infrastructure.provider.http_provider import (
    HttpProviderClient,
)
from notification_service.infrastructure.queue.asyncio_queue import AsyncIOJobQueue
from notification_service.infrastructure.repository.in_memory import (
    InMemoryRequestRepository,
)
from notification_service.main import create_app
from notification_service.workers.lifespan import start_worker_pool, stop_worker_pool


@pytest.fixture
def app():
    application = create_app()
    application.state.repository = InMemoryRequestRepository()
    application.state.queue = AsyncIOJobQueue()
    return application


@pytest.fixture
async def full_app(app):
    with respx.mock:
        respx.post("http://provider:3001/v1/notify").mock(
            return_value=httpx.Response(200)
        )
        settings = Settings()
        client = httpx.AsyncClient(base_url="http://provider:3001")
        provider = HttpProviderClient(client, settings)
        app.state.provider = provider

        tasks = start_worker_pool(
            concurrency=2,
            queue=app.state.queue,
            repository=app.state.repository,
            provider=provider,
        )
        yield app
        await stop_worker_pool(tasks)
        await client.aclose()


def make_request(request_id: str, status: Status) -> NotificationRequest:
    return NotificationRequest(
        id=request_id,
        to="user@example.com",
        message="hello",
        type=NotificationType.EMAIL,
        status=status,
    )


async def test_create_request_returns_201_with_id(app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/v1/requests",
            json={"to": "user@example.com", "message": "hello", "type": "email"},
        )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert len(data["id"]) > 0


async def test_create_request_invalid_type_returns_422(app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/v1/requests",
            json={"to": "user@example.com", "message": "hello", "type": "invalid"},
        )
    assert response.status_code == 422


async def test_get_status_returns_queued_after_create(app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        create = await client.post(
            "/v1/requests",
            json={"to": "user@example.com", "message": "hello", "type": "sms"},
        )
        request_id = create.json()["id"]
        response = await client.get(f"/v1/requests/{request_id}")
    assert response.status_code == 200
    assert response.json()["status"] == "queued"


async def test_get_status_unknown_id_returns_404(app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/v1/requests/does-not-exist")
    assert response.status_code == 404


async def test_process_unknown_id_returns_404(app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/v1/requests/does-not-exist/process")
    assert response.status_code == 404


async def test_process_queued_returns_202(app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        create = await client.post(
            "/v1/requests",
            json={"to": "user@example.com", "message": "hello", "type": "push"},
        )
        request_id = create.json()["id"]
        response = await client.post(f"/v1/requests/{request_id}/process")
    assert response.status_code == 202


async def test_process_sent_returns_200(app) -> None:
    await app.state.repository.save(make_request("sent-id", Status.SENT))
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/v1/requests/sent-id/process")
    assert response.status_code == 200


async def test_process_processing_returns_202(app) -> None:
    await app.state.repository.save(make_request("proc-id", Status.PROCESSING))
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/v1/requests/proc-id/process")
    assert response.status_code == 202


async def test_full_lifecycle_queued_to_sent(full_app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=full_app), base_url="http://test"
    ) as client:
        create = await client.post(
            "/v1/requests",
            json={"to": "user@example.com", "message": "hello", "type": "email"},
        )
        request_id = create.json()["id"]
        await client.post(f"/v1/requests/{request_id}/process")

        final_status = "queued"
        for _ in range(20):
            await asyncio.sleep(0.1)
            response = await client.get(f"/v1/requests/{request_id}")
            final_status = response.json()["status"]
            if final_status == "sent":
                break

    assert final_status == "sent"
