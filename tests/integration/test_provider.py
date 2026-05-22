import httpx
import pytest
import respx

from notification_service.config import Settings
from notification_service.domain.exceptions import ProviderError
from notification_service.domain.models import (
    NotificationRequest,
    NotificationType,
    Status,
)
from notification_service.infrastructure.provider.http_provider import (
    HttpProviderClient,
)

PROVIDER_BASE_URL = "http://provider:3001"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        provider_base_url=PROVIDER_BASE_URL,
        retry_max_attempts=3,
        retry_initial_backoff_ms=10,
    )


def make_request() -> NotificationRequest:
    return NotificationRequest(
        id="test-id",
        to="user@example.com",
        message="hello",
        type=NotificationType.EMAIL,
        status=Status.QUEUED,
    )


@respx.mock
async def test_notify_success(settings: Settings) -> None:
    respx.post(f"{PROVIDER_BASE_URL}/v1/notify").mock(return_value=httpx.Response(200))
    async with httpx.AsyncClient(base_url=PROVIDER_BASE_URL) as client:
        provider = HttpProviderClient(client, settings)
        await provider.notify(make_request())


@respx.mock
async def test_notify_retries_on_503_then_succeeds(settings: Settings) -> None:
    respx.post(f"{PROVIDER_BASE_URL}/v1/notify").mock(
        side_effect=[
            httpx.Response(503),
            httpx.Response(503),
            httpx.Response(200),
        ]
    )
    async with httpx.AsyncClient(base_url=PROVIDER_BASE_URL) as client:
        provider = HttpProviderClient(client, settings)
        await provider.notify(make_request())


@respx.mock
async def test_notify_raises_provider_error_after_exhausted_retries(
    settings: Settings,
) -> None:
    respx.post(f"{PROVIDER_BASE_URL}/v1/notify").mock(return_value=httpx.Response(503))
    async with httpx.AsyncClient(base_url=PROVIDER_BASE_URL) as client:
        provider = HttpProviderClient(client, settings)
        with pytest.raises(ProviderError):
            await provider.notify(make_request())


@respx.mock
async def test_notify_does_not_retry_on_4xx(settings: Settings) -> None:
    route = respx.post(f"{PROVIDER_BASE_URL}/v1/notify").mock(
        return_value=httpx.Response(400)
    )
    async with httpx.AsyncClient(base_url=PROVIDER_BASE_URL) as client:
        provider = HttpProviderClient(client, settings)
        with pytest.raises(ProviderError):
            await provider.notify(make_request())
    assert route.call_count == 1
