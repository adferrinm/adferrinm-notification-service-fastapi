from fastapi import Request

from notification_service.domain.ports import RequestRepository


def get_repository(request: Request) -> RequestRepository:
    repository: RequestRepository = request.app.state.repository
    return repository
