import pytest
from pydantic import ValidationError

from notification_service.domain.models import (
    NotificationRequest,
    NotificationType,
    Status,
)


def test_notification_type_values() -> None:
    assert NotificationType.EMAIL == "email"
    assert NotificationType.SMS == "sms"
    assert NotificationType.PUSH == "push"


def test_status_values() -> None:
    assert Status.QUEUED == "queued"
    assert Status.PROCESSING == "processing"
    assert Status.SENT == "sent"
    assert Status.FAILED == "failed"


def test_notification_request_is_immutable() -> None:
    request = NotificationRequest(
        id="123",
        to="test@example.com",
        message="hello",
        type=NotificationType.EMAIL,
        status=Status.QUEUED,
    )
    with pytest.raises(ValidationError):
        request.status = Status.SENT  # type: ignore[misc]
