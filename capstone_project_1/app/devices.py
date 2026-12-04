"""NetPulse device models, storage, alerts, and service rules."""

from datetime import datetime, timezone
from enum import Enum
from ipaddress import IPv4Address
from typing import Literal

import structlog
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.logging_config import stage_device_event
from app.repositories.contracts import DeviceRepository


logger = structlog.get_logger("netpulse.devices")
DEFAULT_PAGE_SIZE = 10


# Request and response models
class DeviceType(str, Enum):
    ROUTER = "router"
    SWITCH = "switch"
    SERVER = "server"


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class DeviceResponse(BaseModel):
    device_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus = DeviceStatus.ONLINE


class DeviceCreate(DeviceResponse):
    device_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=120)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "device_id": "RTR-101",
                    "name": "Branch Router",
                    "device_type": "router",
                    "ip_address": "192.168.10.1",
                    "status": "online",
                }
            ]
        }
    )

    @field_validator("device_id", "name", mode="before")
    @classmethod
    def validate_nonblank_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("device_id")
    @classmethod
    def validate_addressable_device_id(cls, value: str) -> str:
        if "/" in value or "\\" in value:
            raise ValueError("Device IDs cannot contain slashes.")
        if value in {".", "..", "summary"}:
            raise ValueError("This device ID is reserved. Choose a different ID.")
        return value

    @field_validator("ip_address", mode="before")
    @classmethod
    def validate_address_input(cls, value: object) -> str | IPv4Address:
        if not isinstance(value, (str, IPv4Address)):
            raise ValueError("Enter an IPv4 address in dotted-decimal format.")
        return value


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class DeviceProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: Literal[True]


class StatusUpdate(BaseModel):
    status: DeviceStatus

    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ErrorResponse(BaseModel):
    detail: str


# In-memory storage
class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self._devices[device.device_id] = device.model_copy()
        return device.model_copy()

    def list_devices(self) -> list[DeviceResponse]:
        return [device.model_copy() for device in self._devices.values()]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy() if device is not None else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        device = self._devices[device_id].model_copy(update={"status": status})
        self._devices[device_id] = device
        return device.model_copy()

    def save_alert(self, alert: AlertResponse) -> None:
        self._alerts.append(alert.model_copy())

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy() for alert in self._alerts]


# Offline alert event
def create_offline_alert(repository: DeviceRepository, device_id: str) -> None:
    repository.save_alert(
        AlertResponse(
            device_id=device_id,
            message=f"Device {device_id} went offline.",
            timestamp=datetime.now(timezone.utc),
        )
    )
    stage_device_event(logger, "offline_alert_created", device_id)


# Device service
class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} already exists.")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} was not found.")


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        registered = self._repository.add_device(DeviceResponse(**device.model_dump()))
        stage_device_event(logger, "device_registered", registered.device_id)
        return registered

    def list(
        self,
        *,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        devices = self._repository.list_devices()
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]

        term = search.strip().casefold() if search is not None else ""
        if term:
            devices = [
                device for device in devices
                if term in device.name.casefold()
                or term in device.device_id.casefold()
                or term in str(device.ip_address)
            ]

        if limit is None and offset is None:
            return devices

        start = offset or 0
        page_size = DEFAULT_PAGE_SIZE if limit is None else limit
        devices.sort(key=lambda device: device.device_id)
        return devices[start : start + page_size]

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        status_counts = dict.fromkeys(DeviceStatus, 0)
        device_types: set[DeviceType] = set()
        for device in devices:
            status_counts[device.status] += 1
            device_types.add(device.device_type)

        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts[DeviceStatus.ONLINE],
            offline_count=status_counts[DeviceStatus.OFFLINE],
            device_types=sorted(device_types),
        )

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def get(self, device_id: str) -> DeviceResponse:
        return self.get_device(device_id)

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get(device_id)
        updated = self._repository.update_status(device_id, status)
        if previous.status != updated.status:
            stage_device_event(logger, "device_status_changed", device_id)
        if previous.status == DeviceStatus.ONLINE and updated.status == DeviceStatus.OFFLINE:
            create_offline_alert(self._repository, device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()
