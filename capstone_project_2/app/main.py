"""FastAPI application and HTTP routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse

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
    InMemoryDeviceRepository,
    StatusUpdate,
)
from app.services.probe import simulate_device_probe


router = APIRouter()


async def get_device_service(request: Request) -> DeviceService:
    return request.app.state.device_service


Service = Annotated[DeviceService, Depends(get_device_service)]
NOT_FOUND_RESPONSE = {404: {"model": ErrorResponse, "description": "Device ID was not found."}}


@router.post(
    "/devices",
    tags=["Devices"],
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Device ID already exists."}},
)
async def register_device(device: DeviceCreate, service: Service) -> DeviceResponse:
    return service.register(device)


@router.get("/devices", tags=["Devices"], response_model=list[DeviceResponse])
async def list_devices(service: Service) -> list[DeviceResponse]:
    return service.list()


@router.get("/devices/summary", tags=["Devices"], response_model=DeviceSummary)
async def get_device_summary(service: Service) -> DeviceSummary:
    return service.get_device_summary()


@router.get(
    "/devices/{device_id}",
    tags=["Devices"],
    response_model=DeviceResponse,
    responses=NOT_FOUND_RESPONSE,
)
async def get_device(device_id: str, service: Service) -> DeviceResponse:
    return service.get_device(device_id)


@router.patch(
    "/devices/{device_id}/status",
    tags=["Devices"],
    response_model=DeviceResponse,
    responses=NOT_FOUND_RESPONSE,
)
async def update_device_status(
    device_id: str, update: StatusUpdate, service: Service
) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get(
    "/devices/{device_id}/probe",
    tags=["Devices"],
    response_model=DeviceProbeResponse,
    responses=NOT_FOUND_RESPONSE,
)
async def probe_device(device_id: str, service: Service) -> dict[str, str | bool]:
    service.get_device(device_id)
    return await simulate_device_probe(device_id)


@router.get("/alerts", tags=["Alerts"], response_model=list[AlertResponse])
async def list_alerts(service: Service) -> list[AlertResponse]:
    return service.list_alerts()


app = FastAPI(
    title="NetPulse",
    version="1.1.0",
    description="Register devices, track status and offline alerts, and simulate device probes.",
)
app.state.device_service = DeviceService(InMemoryDeviceRepository())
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
