"""FastAPI application and HTTP routes."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse, PlainTextResponse

from app.analytics import DeviceAnalytics
from app.db.database import DatabaseSession, initialize_database
from app.devices import (
    AlertResponse,
    DeviceAlreadyExistsError,
    DeviceCreate,
    DeviceNotFoundError,
    DeviceProbeResponse,
    DeviceResponse,
    DeviceService,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
    ErrorResponse,
    HealthResponse,
    StatusUpdate,
)
from app.logging_config import configure_logging, safe_device_id
from app.middleware.request_id import REQUEST_ID_HEADER, RequestIDMiddleware
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.repositories.sqlite_analytics import get_device_analytics
from app.services.probe import simulate_device_probe


router = APIRouter()
logger = structlog.get_logger("netpulse.routes")


def get_device_service(session: DatabaseSession) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


Service = Annotated[DeviceService, Depends(get_device_service)]
NOT_FOUND_RESPONSE = {404: {"model": ErrorResponse, "description": "Device ID was not found."}}


@router.post(
    "/devices",
    tags=["Devices"],
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Device ID already exists."}},
)
def register_device(device: DeviceCreate, service: Service) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=safe_device_id(device.device_id))
    return service.register(device)


@router.get("/devices", tags=["Devices"], response_model=list[DeviceResponse])
def list_devices(
    service: Service,
    status: DeviceStatus | None = None,
    device_type: DeviceType | None = None,
    search: Annotated[str | None, Query(description="Search device names, IDs, or IP addresses.")] = None,
    limit: Annotated[int | None, Query(ge=1, le=100)] = None,
    offset: Annotated[int | None, Query(ge=0)] = None,
) -> list[DeviceResponse]:
    return service.list(
        status=status, device_type=device_type, search=search, limit=limit, offset=offset,
    )


@router.get("/devices/summary", tags=["Devices"], response_model=DeviceSummary)
def get_device_summary(service: Service) -> DeviceSummary:
    return service.get_device_summary()


@router.get(
    "/devices/{device_id}",
    tags=["Devices"],
    response_model=DeviceResponse,
    responses=NOT_FOUND_RESPONSE,
)
def get_device(device_id: str, service: Service) -> DeviceResponse:
    return service.get_device(device_id)


@router.patch(
    "/devices/{device_id}/status",
    tags=["Devices"],
    response_model=DeviceResponse,
    responses=NOT_FOUND_RESPONSE,
)
def update_device_status(
    device_id: str, update: StatusUpdate, service: Service
) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get(
    "/devices/{device_id}/probe",
    tags=["Devices"],
    response_model=DeviceProbeResponse,
    responses=NOT_FOUND_RESPONSE,
)
async def probe_device(
    device: Annotated[DeviceResponse, Depends(get_device)],
) -> dict[str, str | bool]:
    return await simulate_device_probe(device.device_id)


@router.get("/alerts", tags=["Alerts"], response_model=list[AlertResponse])
def list_alerts(service: Service) -> list[AlertResponse]:
    return service.list_alerts()


@router.get("/analytics/devices", tags=["Analytics"], response_model=DeviceAnalytics)
def read_device_analytics(session: DatabaseSession) -> DeviceAnalytics:
    return get_device_analytics(session)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    initialize_database()
    yield


app = FastAPI(
    title="NetPulse",
    version="1.5.0",
    description="Browse device inventory and analyze device health and alerts in SQLite.",
    lifespan=lifespan,
)
app.include_router(router)
app.add_middleware(RequestIDMiddleware)


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_duplicate_device(
    request: Request, error: DeviceAlreadyExistsError
) -> JSONResponse:
    logger.warning(
        "device_already_exists",
        error_type=type(error).__name__,
        device_id=safe_device_id(error.device_id),
    )
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)})


@app.exception_handler(DeviceNotFoundError)
async def handle_missing_device(request: Request, error: DeviceNotFoundError) -> JSONResponse:
    logger.warning(
        "device_not_found",
        error_type=type(error).__name__,
        device_id=safe_device_id(error.device_id),
    )
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)})


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, error: Exception) -> PlainTextResponse:
    # Starlette creates unhandled 500 responses outside the request-ID middleware.
    request_id = getattr(request.state, "request_id", None)
    headers = {REQUEST_ID_HEADER: request_id} if request_id is not None else None
    return PlainTextResponse("Internal Server Error", status_code=500, headers=headers)


@app.get("/health", tags=["Health"], response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")
