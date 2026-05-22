from typing import Protocol

from notification_service.domain.models import NotificationRequest, Status


class RequestRepository(Protocol):
    async def save(self, request: NotificationRequest) -> None: ...

    async def get(self, request_id: str) -> NotificationRequest: ...

    async def update_status(
        self, request_id: str, new_status: Status
    ) -> NotificationRequest: ...

    async def try_transition(
        self,
        request_id: str,
        from_status: Status,
        to_status: Status,
    ) -> NotificationRequest | None: ...


class ProviderClient(Protocol):
    async def notify(self, request: NotificationRequest) -> None: ...


class JobQueue(Protocol):
    async def enqueue(self, request_id: str) -> None: ...

    async def dequeue(self) -> str: ...
