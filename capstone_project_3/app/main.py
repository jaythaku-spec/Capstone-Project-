"""FastAPI application and HTTP routes."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.db.database import DatabaseSession, initialize_database
from app.devices import (
    AlertResponse,
    DeviceAlreadyExistsError,
    DeviceCreate,
    DeviceNotFoundError,
    DeviceProbeResponse,
    DeviceResponse,
    DeviceService,
    DeviceSummary,
    ErrorResponse,
    HealthResponse,
    StatusUpdate,
)
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.probe import simulate_device_probe


router = APIRouter()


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
    return service.register(device)


@router.get("/devices", tags=["Devices"], response_model=list[DeviceResponse])
def list_devices(service: Service) -> list[DeviceResponse]:
    return service.list()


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


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


app = FastAPI(
    title="NetPulse",
    version="1.2.0",
    description="Track devices and offline alerts in SQLite and simulate device probes.",
    lifespan=lifespan,
)
app.include_router(router)


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_duplicate_device(
    request: Request, error: DeviceAlreadyExistsError
) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)})


@app.exception_handler(DeviceNotFoundError)
async def handle_missing_device(request: Request, error: DeviceNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)})


@app.get("/health", tags=["Health"], response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")
