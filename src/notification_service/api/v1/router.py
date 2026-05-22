import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status

from notification_service.api.dependencies import get_queue, get_repository
from notification_service.api.v1.schemas import (
    CreateRequestBody,
    CreateRequestResponse,
    StatusResponse,
)
from notification_service.domain.exceptions import NotFoundError
from notification_service.domain.models import NotificationRequest, Status
from notification_service.domain.ports import JobQueue, RequestRepository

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


@router.post("/requests/{request_id}/process")
async def process_request(
    request_id: str,
    repository: RequestRepository = Depends(get_repository),
    queue: JobQueue = Depends(get_queue),
) -> Response:
    try:
        request = await repository.get(request_id)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None

    if request.status == Status.SENT:
        return Response(status_code=status.HTTP_200_OK)

    if request.status == Status.PROCESSING:
        return Response(status_code=status.HTTP_202_ACCEPTED)

    if request.status == Status.FAILED:
        transitioned = await repository.try_transition(
            request_id, Status.FAILED, Status.QUEUED
        )
        if transitioned is not None:
            await queue.enqueue(request_id)
        return Response(status_code=status.HTTP_202_ACCEPTED)

    await queue.enqueue(request_id)
    return Response(status_code=status.HTTP_202_ACCEPTED)
