import uuid

from fastapi import APIRouter, Depends, status

from notification_service.api.dependencies import get_repository
from notification_service.api.v1.schemas import CreateRequestBody, CreateRequestResponse
from notification_service.domain.models import NotificationRequest, Status
from notification_service.domain.ports import RequestRepository

router = APIRouter(prefix="/v1")


@router.post(
    "/requests",
    response_model=CreateRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_request(
    body: CreateRequestBody,
    repository: RequestRepository = Depends(get_repository),
) -> CreateRequestResponse:
    request = NotificationRequest(
        id=str(uuid.uuid4()),
        to=body.to,
        message=body.message,
        type=body.type,
        status=Status.QUEUED,
    )
    await repository.save(request)
    return CreateRequestResponse(id=request.id)
