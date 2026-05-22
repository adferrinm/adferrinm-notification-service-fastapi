import asyncio

from notification_service.domain.exceptions import ProviderError
from notification_service.domain.models import Status
from notification_service.domain.ports import (
    JobQueue,
    ProviderClient,
    RequestRepository,
)


class Worker:
    def __init__(
        self,
        queue: JobQueue,
        repository: RequestRepository,
        provider: ProviderClient,
    ) -> None:
        self._queue = queue
        self._repository = repository
        self._provider = provider

    async def run(self) -> None:
        while True:
            request_id = await self._queue.dequeue()
            await self._process(request_id)

    async def _process(self, request_id: str) -> None:
        request = await self._repository.try_transition(
            request_id, Status.QUEUED, Status.PROCESSING
        )
        if request is None:
            return

        try:
            await self._provider.notify(request)
            await self._repository.update_status(request_id, Status.SENT)
        except ProviderError:
            await self._repository.update_status(request_id, Status.FAILED)
        except asyncio.CancelledError:
            raise
