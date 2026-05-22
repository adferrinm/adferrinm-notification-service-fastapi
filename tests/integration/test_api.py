import pytest
from httpx import ASGITransport, AsyncClient

from notification_service.infrastructure.repository.in_memory import (
    InMemoryRequestRepository,
)
from notification_service.main import create_app


@pytest.fixture
def app():
    application = create_app()
    application.state.repository = InMemoryRequestRepository()
    return application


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
