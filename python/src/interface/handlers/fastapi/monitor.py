from fastapi import APIRouter

from src.domain.entities.monitor import Monitor
from src.interface.handlers.fastapi.schemas import MonitorResponse


def monitor_router(monitor: Monitor) -> APIRouter:
    router = APIRouter(tags=["Monitor"])

    @router.get("/", response_model=MonitorResponse, summary="Name and version of the server")
    def health_check() -> Monitor:
        return monitor

    return router
