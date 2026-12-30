from collections.abc import Iterator
from contextlib import contextmanager
from enum import StrEnum

from src.domain.errors import DomainError, EmailAlreadyUsedError, NotFoundError


class TraceId(StrEnum):
    """Error codes of the Go API, kept as they are (typo included) for its clients."""

    ROUTER = "middlware-001"
    JWT = "middlware-002"
    REQUEST = "middlware-003"
    INTERNAL = "middlware-500"
    REGISTER = "users-001"
    LOGIN = "users-002"
    REFRESH = "users-003"
    LOGOUT = "users-004"
    DATA = "error"


class ApiError(Exception):
    def __init__(self, status_code: int, trace_id: TraceId, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.trace_id = trace_id
        self.message = message


@contextmanager
def api_errors(trace_id: TraceId, status_code: int = 400) -> Iterator[None]:
    """Turns a domain error into an HTTP one. Anything else is a bug and stays a 500."""
    try:
        yield
    except EmailAlreadyUsedError as error:
        raise ApiError(409, trace_id, str(error)) from error
    except NotFoundError as error:
        raise ApiError(404, trace_id, str(error)) from error
    except DomainError as error:
        raise ApiError(status_code, trace_id, str(error)) from error
