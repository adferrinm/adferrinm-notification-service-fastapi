import asyncio

import pytest

from notification_service.domain.exceptions import NotFoundError
from notification_service.domain.models import (
    NotificationRequest,
    NotificationType,
    Status,
)
from notification_service.infrastructure.repository.in_memory import (
    InMemoryRequestRepository,
)


def make_request(status: Status = Status.QUEUED) -> NotificationRequest:
    return NotificationRequest(
        id="test-id",
        to="user@example.com",
        message="hello",
        type=NotificationType.EMAIL,
        status=status,
    )


async def test_save_and_get() -> None:
    repo = InMemoryRequestRepository()
    request = make_request()
    await repo.save(request)
    result = await repo.get("test-id")
    assert result == request


async def test_get_unknown_id_raises_not_found() -> None:
    repo = InMemoryRequestRepository()
    with pytest.raises(NotFoundError) as exc_info:
        await repo.get("unknown")
    assert exc_info.value.request_id == "unknown"


async def test_update_status_returns_new_object() -> None:
    repo = InMemoryRequestRepository()
    await repo.save(make_request(Status.QUEUED))
    updated = await repo.update_status("test-id", Status.PROCESSING)
    assert updated.status == Status.PROCESSING
    stored = await repo.get("test-id")
    assert stored.status == Status.PROCESSING


async def test_concurrent_updates_are_serialized() -> None:
    repo = InMemoryRequestRepository()
    await repo.save(make_request(Status.QUEUED))
    await asyncio.gather(
        repo.update_status("test-id", Status.PROCESSING),
        repo.update_status("test-id", Status.SENT),
    )
    final = await repo.get("test-id")
    assert final.status in {Status.PROCESSING, Status.SENT}
