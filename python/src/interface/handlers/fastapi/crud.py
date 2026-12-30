from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from src.domain.entities.crud import DataListResult, DataResult
from src.domain.entities.user import AuthenticatedUser
from src.interface.handlers.fastapi.errors import TraceId, api_errors
from src.interface.handlers.fastapi.schemas import DataListResponse, DataResponse, ErrorResponse
from src.usecases.crud import DEFAULT_PAGE_SIZE, CrudUsecase


def crud_router(crud: CrudUsecase, authenticate: Callable[..., AuthenticatedUser]) -> APIRouter:
    router = APIRouter(
        prefix="/data",
        tags=["Data"],
        dependencies=[Depends(authenticate)],
        responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    )

    @router.get("/{entity_model_slug}/describe")
    def describe(entity_model_slug: str) -> dict[str, Any]:
        with api_errors(TraceId.DATA):
            return crud.describe(entity_model_slug)

    @router.get("/{entity_model_slug}", response_model=DataListResponse)
    def retrieve_list(
        entity_model_slug: str,
        page: Annotated[int, Query(alias="_page")] = 1,
        page_size: Annotated[int, Query(alias="_pageSize")] = DEFAULT_PAGE_SIZE,
    ) -> DataListResult:
        with api_errors(TraceId.DATA):
            return crud.retrieve_list(entity_model_slug, page, page_size)

    @router.get("/{entity_model_slug}/{entity_id}", response_model=DataResponse)
    def retrieve(entity_model_slug: str, entity_id: str) -> DataResult:
        with api_errors(TraceId.DATA):
            return crud.retrieve(entity_model_slug, entity_id)

    return router
