"""Implement the device repository contract with a SQLAlchemy session."""

from datetime import timezone

from sqlalchemy import literal_column, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.devices import AlertResponse, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self._session.add(DeviceRow(**device.model_dump(mode="json")))
        return device.model_copy()

    def list_devices(self) -> list[DeviceResponse]:
        # SQLite row IDs preserve the registration order of the in-memory list.
        rows = self._session.scalars(select(DeviceRow).order_by(literal_column("devices.rowid")))
        return [DeviceResponse.model_validate(row, from_attributes=True) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self._session.scalar(select(DeviceRow).where(DeviceRow.device_id == device_id))
        if row is None:
            return None
        return DeviceResponse.model_validate(row, from_attributes=True)

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        row = self._session.get(DeviceRow, device_id)
        if row is None:
            raise KeyError(device_id)
        row.status = status.value
        return DeviceResponse.model_validate(row, from_attributes=True)

    def save_alert(self, alert: AlertResponse) -> None:
        # SQLite's datetime representation has no timezone. Store UTC and restore it on reads.
        timestamp = alert.timestamp
        if timestamp.tzinfo is not None:
            timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
        self._session.add(
            AlertRow(device_id=alert.device_id, message=alert.message, timestamp=timestamp)
        )

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id))
        return [
            AlertResponse(
                device_id=row.device_id,
                message=row.message,
                timestamp=row.timestamp.replace(tzinfo=timezone.utc),
            )
            for row in rows
        ]
