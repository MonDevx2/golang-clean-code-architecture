from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.domain.entities.user import AuthenticatedUser
from src.interface.handlers.fastapi.errors import ApiError, TraceId, api_errors
from src.usecases.user import UserUsecase

bearer = HTTPBearer(auto_error=False)


def jwt_auth(users: UserUsecase) -> Callable[..., AuthenticatedUser]:
    def authenticate(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> AuthenticatedUser:
        if credentials is None:
            raise ApiError(401, TraceId.JWT, "bearer token is required")
        with api_errors(TraceId.JWT, 401):
            return users.authenticate(credentials.credentials)

    return authenticate
