from fastapi import Request

from notification_service.domain.ports import JobQueue, RequestRepository


def get_repository(request: Request) -> RequestRepository:
    repository: RequestRepository = request.app.state.repository
    return repository


def get_queue(request: Request) -> JobQueue:
    queue: JobQueue = request.app.state.queue
    return queue
