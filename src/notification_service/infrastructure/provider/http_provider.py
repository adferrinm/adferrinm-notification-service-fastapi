import httpx
from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from notification_service.config import Settings
from notification_service.domain.exceptions import ProviderError
from notification_service.domain.models import NotificationRequest


class _RetryableError(Exception):
    pass


class HttpProviderClient:
    def __init__(self, client: httpx.AsyncClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    async def notify(self, request: NotificationRequest) -> None:
        try:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(self._settings.retry_max_attempts),
                wait=wait_exponential_jitter(
                    initial=self._settings.retry_initial_backoff_ms / 1000,
                ),
                retry=retry_if_exception_type((httpx.TransportError, _RetryableError)),
            ):
                with attempt:
                    await self._send(request)
        except RetryError as exc:
            raise ProviderError("Provider unreachable after retries") from exc

    async def _send(self, request: NotificationRequest) -> None:
        response = await self._client.post(
            "/v1/notify",
            json={
                "to": request.to,
                "message": request.message,
                "type": request.type,
            },
            headers={"X-API-Key": self._settings.provider_api_key},
            timeout=self._settings.provider_timeout_seconds,
        )
        if response.status_code >= 500:
            raise _RetryableError(f"Provider returned {response.status_code}")
        if response.status_code >= 400:
            raise ProviderError(f"Provider returned {response.status_code}")
