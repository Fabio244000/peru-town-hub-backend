from http import HTTPStatus
from typing import Any

from apps.core.constants import WWW_AUTHENTICATE_BEARER


class ApplicationError(Exception):
    status_code = HTTPStatus.BAD_REQUEST

    def __init__(self, message: str, code: str, detail: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.detail = detail

    @property
    def headers(self) -> dict[str, str]:
        """The headers the response carries besides the envelope."""
        return {}


class UnauthorizedError(ApplicationError):
    status_code = HTTPStatus.UNAUTHORIZED

    @property
    def headers(self) -> dict[str, str]:
        return {'WWW-Authenticate': WWW_AUTHENTICATE_BEARER}


class ConflictError(ApplicationError):
    status_code = HTTPStatus.CONFLICT


class TooManyRequestsError(ApplicationError):
    status_code = HTTPStatus.TOO_MANY_REQUESTS

    def __init__(self, message: str, code: str, *, retry_after: int) -> None:
        super().__init__(message, code)
        self.retry_after = retry_after

    @property
    def headers(self) -> dict[str, str]:
        return {'Retry-After': str(self.retry_after)}


class ServiceUnavailableError(ApplicationError):
    status_code = HTTPStatus.SERVICE_UNAVAILABLE
