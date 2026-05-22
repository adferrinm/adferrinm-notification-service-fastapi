import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from notification_service.api.dependencies import get_repository
from notification_service.api.v1.schemas import (
    CreateRequestBody,
    CreateRequestResponse,
    StatusResponse,
)
from notification_service.domain.exceptions import NotFoundError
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


@router.get("/requests/{request_id}", response_model=StatusResponse)
async def get_request_status(
    request_id: str,
    repository: RequestRepository = Depends(get_repository),
) -> StatusResponse:
    try:
        request = await repository.get(request_id)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    return StatusResponse(id=request.id, status=request.status)
