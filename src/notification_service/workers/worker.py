import asyncio

import structlog

from notification_service.domain.exceptions import ProviderError
from notification_service.domain.models import Status
from notification_service.domain.ports import (
    JobQueue,
    ProviderClient,
    RequestRepository,
)

logger = structlog.get_logger(__name__)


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
            logger.warning("job_skipped", request_id=request_id)
            return

        logger.info("job_processing", request_id=request_id)

        try:
            await self._provider.notify(request)
            await self._repository.update_status(request_id, Status.SENT)
            logger.info("job_sent", request_id=request_id)
        except ProviderError as exc:
            await self._repository.update_status(request_id, Status.FAILED)
            logger.error("job_failed", request_id=request_id, reason=str(exc))
        except asyncio.CancelledError:
            raise
