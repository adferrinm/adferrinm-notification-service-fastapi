import asyncio
from collections import defaultdict

from notification_service.domain.exceptions import NotFoundError
from notification_service.domain.models import NotificationRequest, Status


class InMemoryRequestRepository:
    def __init__(self) -> None:
        self._store: dict[str, NotificationRequest] = {}
        self._locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def save(self, request: NotificationRequest) -> None:
        self._store[request.id] = request

    async def get(self, request_id: str) -> NotificationRequest:
        try:
            return self._store[request_id]
        except KeyError:
            raise NotFoundError(request_id) from None

    async def update_status(
        self, request_id: str, new_status: Status
    ) -> NotificationRequest:
        async with self._locks[request_id]:
            request = await self.get(request_id)
            updated = request.model_copy(update={"status": new_status})
            self._store[request_id] = updated
            return updated

    async def try_transition(
        self,
        request_id: str,
        from_status: Status,
        to_status: Status,
    ) -> NotificationRequest | None:
        async with self._locks[request_id]:
            try:
                request = await self.get(request_id)
            except NotFoundError:
                return None
            if request.status != from_status:
                return None
            updated = request.model_copy(update={"status": to_status})
            self._store[request_id] = updated
            return updated
