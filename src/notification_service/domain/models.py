from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class NotificationType(StrEnum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"


class Status(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    SENT = "sent"
    FAILED = "failed"


class NotificationRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    to: str
    message: str
    type: NotificationType
    status: Status
