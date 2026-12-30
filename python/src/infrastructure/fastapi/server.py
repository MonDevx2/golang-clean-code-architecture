import logging

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.domain.entities.monitor import Monitor
from src.interface.handlers.fastapi.auth import jwt_auth
from src.interface.handlers.fastapi.crud import crud_router
from src.interface.handlers.fastapi.errors import ApiError, TraceId
from src.interface.handlers.fastapi.monitor import monitor_router
from src.interface.handlers.fastapi.user import user_router
from src.usecases.crud import CrudUsecase
from src.usecases.user import UserUsecase

logger = logging.getLogger(__name__)


def create_server(monitor: Monitor, users: UserUsecase, crud: CrudUsecase) -> FastAPI:
    app = FastAPI(title=monitor.name, version=monitor.version, docs_url="/swagger")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "HEAD", "PUT", "DELETE", "PATCH"],
        allow_headers=["*"],
    )

    authenticate = jwt_auth(users)
    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(monitor_router(monitor))
    api_v1.include_router(user_router(users, authenticate))
    api_v1.include_router(crud_router(crud, authenticate))
    app.include_router(api_v1)

    _add_error_handlers(app)
    return app


def _error(status_code: int, trace_id: TraceId, message: str) -> JSONResponse:
    return JSONResponse({"trace_id": trace_id, "message": message}, status_code)


def _add_error_handlers(app: FastAPI) -> None:
    """Every error leaves the API as {"trace_id", "message"}."""

    @app.exception_handler(ApiError)
    def handle_api_error(_: Request, error: ApiError) -> JSONResponse:
        return _error(error.status_code, error.trace_id, error.message)

    @app.exception_handler(RequestValidationError)
    def handle_invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
        details = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in error.errors()
        )
        return _error(400, TraceId.REQUEST, details)

    @app.exception_handler(HTTPException)
    def handle_http_error(_: Request, error: HTTPException) -> JSONResponse:
        if error.status_code in (404, 405):
            return _error(404, TraceId.ROUTER, "router not found")
        return _error(error.status_code, TraceId.REQUEST, str(error.detail))

    @app.exception_handler(Exception)
    def handle_unexpected_error(_: Request, error: Exception) -> JSONResponse:
        logger.error("unhandled error", exc_info=error)
        return _error(500, TraceId.INTERNAL, "internal server error")
