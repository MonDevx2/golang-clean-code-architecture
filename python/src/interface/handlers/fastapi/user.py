from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends

from src.domain.entities.user import AuthenticatedUser, User, UserSession
from src.interface.handlers.fastapi.errors import TraceId, api_errors
from src.interface.handlers.fastapi.schemas import (
    ErrorResponse,
    UserLoginRequest,
    UserLoginResponse,
    UserRefreshTokenRequest,
    UserRegisterRequest,
    UserResponse,
)
from src.usecases.user import UserUsecase

BAD_REQUEST = {400: {"model": ErrorResponse}}


def user_router(users: UserUsecase, authenticate: Callable[..., AuthenticatedUser]) -> APIRouter:
    router = APIRouter(prefix="/users", tags=["User"])

    @router.post(
        "/register",
        status_code=201,
        response_model=UserResponse,
        responses={**BAD_REQUEST, 409: {"model": ErrorResponse}},
    )
    def register(request: UserRegisterRequest) -> User:
        with api_errors(TraceId.REGISTER):
            return users.register(
                email=request.email,
                password=request.password,
                first_name=request.first_name,
                last_name=request.last_name,
            )

    @router.post("/login", response_model=UserLoginResponse, responses=BAD_REQUEST)
    def login(request: UserLoginRequest) -> UserSession:
        with api_errors(TraceId.LOGIN):
            return users.login(request.email, request.password)

    @router.post("/logout", responses=BAD_REQUEST)
    def logout(request: UserRefreshTokenRequest) -> None:
        with api_errors(TraceId.LOGOUT):
            users.logout(request.refresh_token)

    @router.post("/refresh-token", response_model=UserLoginResponse, responses=BAD_REQUEST)
    def refresh_token(request: UserRefreshTokenRequest) -> UserSession:
        with api_errors(TraceId.REFRESH):
            return users.refresh(request.refresh_token)

    # The Go API routes POST but documents GET, so both work here.
    @router.post("/profile", response_model=UserResponse, responses={401: {"model": ErrorResponse}})
    @router.get("/profile", response_model=UserResponse, responses={401: {"model": ErrorResponse}})
    def profile(current: Annotated[AuthenticatedUser, Depends(authenticate)]) -> User:
        return current.user

    return router
