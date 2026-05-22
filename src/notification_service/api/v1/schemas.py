from pydantic import BaseModel

from notification_service.domain.models import NotificationType, Status


class CreateRequestBody(BaseModel):
    to: str
    message: str
    type: NotificationType


class CreateRequestResponse(BaseModel):
    id: str


class StatusResponse(BaseModel):
    id: str
    status: Status
