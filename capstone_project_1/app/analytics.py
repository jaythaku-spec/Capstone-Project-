"""Public response models for the device analytics endpoint."""

from datetime import datetime

from pydantic import BaseModel

from app.devices import DeviceType


class DeviceTypeCounts(BaseModel):
    device_type: DeviceType
    online_count: int
    offline_count: int


class DeviceAlertCount(BaseModel):
    device_id: str
    device_name: str
    alert_count: int


class LatestAlert(BaseModel):
    alert_id: int
    device_id: str
    device_name: str | None
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    devices_by_type: list[DeviceTypeCounts]
    total_alerts: int
    alerts_by_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestAlert]
