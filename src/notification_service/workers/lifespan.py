import asyncio
import contextlib

from notification_service.domain.ports import (
    JobQueue,
    ProviderClient,
    RequestRepository,
)
from notification_service.workers.worker import Worker


def start_worker_pool(
    concurrency: int,
    queue: JobQueue,
    repository: RequestRepository,
    provider: ProviderClient,
) -> list[asyncio.Task[None]]:
    tasks = []
    for _ in range(concurrency):
        worker = Worker(queue, repository, provider)
        task = asyncio.create_task(worker.run())
        tasks.append(task)
    return tasks


async def stop_worker_pool(
    tasks: list[asyncio.Task[None]],
    timeout_seconds: float = 30.0,
) -> None:
    for task in tasks:
        task.cancel()
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(
            asyncio.gather(*tasks, return_exceptions=True),
            timeout=timeout_seconds,
        )
