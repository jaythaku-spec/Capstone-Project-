"""FastAPI application and HTTP routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status

from app.devices import (
    AlertResponse,
    DeviceAlreadyExistsError,
    DeviceCreate,
    DeviceNotFoundError,
    DeviceResponse,
    DeviceService,
    ErrorResponse,
    HealthResponse,
    InMemoryDeviceRepository,
    StatusUpdate,
)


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
    try:
        return service.register(device)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get("/devices", tags=["Devices"], response_model=list[DeviceResponse])
async def list_devices(service: Service) -> list[DeviceResponse]:
    return service.list()


@router.get(
    "/devices/{device_id}",
    tags=["Devices"],
    response_model=DeviceResponse,
    responses=NOT_FOUND_RESPONSE,
)
async def get_device(device_id: str, service: Service) -> DeviceResponse:
    try:
        return service.get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.patch(
    "/devices/{device_id}/status",
    tags=["Devices"],
    response_model=DeviceResponse,
    responses=NOT_FOUND_RESPONSE,
)
async def update_device_status(
    device_id: str, update: StatusUpdate, service: Service
) -> DeviceResponse:
    try:
        return service.update_status(device_id, update.status)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.get("/alerts", tags=["Alerts"], response_model=list[AlertResponse])
async def list_alerts(service: Service) -> list[AlertResponse]:
    return service.list_alerts()


app = FastAPI(
    title="NetPulse",
    version="1.0.0",
    description="Register network devices, update their status, and review offline alerts.",
)
app.state.device_service = DeviceService(InMemoryDeviceRepository())
app.include_router(router)


@app.get("/health", tags=["Health"], response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")
