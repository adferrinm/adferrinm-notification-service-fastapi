class DomainError(Exception):
    pass


class NotFoundError(DomainError):
    def __init__(self, request_id: str) -> None:
        super().__init__(f"Request {request_id} not found")
        self.request_id = request_id


class ProviderError(DomainError):
    def __init__(self, message: str) -> None:
        super().__init__(message)
