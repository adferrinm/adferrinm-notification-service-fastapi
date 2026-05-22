import asyncio


class AsyncIOJobQueue:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[str] = asyncio.Queue()

    async def enqueue(self, request_id: str) -> None:
        await self._queue.put(request_id)

    async def dequeue(self) -> str:
        return await self._queue.get()
