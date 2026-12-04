"""Insert the 15 Hands-on 5 demo devices into the configured SQLite database."""

import sys
from contextlib import contextmanager
from pathlib import Path

# Allow the lab's direct invocation, python scripts/seed_devices.py.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import Request

from app.db.database import get_session, initialize_database
from app.devices import DeviceCreate, DeviceService
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


DEMO_DEVICES = (
    ("RTR-501", "Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("RTR-502", "Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("RTR-503", "Office-Router-03", "router", "192.168.60.13", "online"),
    ("RTR-504", "Edge-Router-04", "router", "192.168.60.14", "online"),
    ("RTR-505", "Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("SW-501", "Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("SW-502", "Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("SW-503", "Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("SW-504", "Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("SW-505", "Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("SRV-501", "App-Server-01", "server", "172.16.60.31", "online"),
    ("SRV-502", "Database-Server-02", "server", "172.16.60.32", "online"),
    ("SRV-503", "Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("SRV-504", "File-Server-04", "server", "172.16.60.34", "online"),
    ("SRV-505", "Monitoring-Server-05", "server", "172.16.60.35", "online"),
)


def seed_devices() -> tuple[int, int]:
    # Use the same write transaction and commit boundary as device registration.
    request = Request({"type": "http", "method": "POST"})
    with contextmanager(get_session)(request) as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        existing = service.list()
        used_ips = {str(device.ip_address) for device in existing}
        used_ids = {device.device_id for device in existing}
        inserted = 0

        for base_id, name, device_type, ip_address, status in DEMO_DEVICES:
            if ip_address in used_ips:
                continue

            device_id = base_id
            suffix = 2
            while device_id in used_ids:
                device_id = f"{base_id}-{suffix}"
                suffix += 1

            service.register(DeviceCreate(
                device_id=device_id,
                name=name,
                device_type=device_type,
                ip_address=ip_address,
                status=status,
            ))
            used_ips.add(ip_address)
            used_ids.add(device_id)
            inserted += 1

    return inserted, len(DEMO_DEVICES) - inserted


def main() -> None:
    initialize_database()
    inserted, skipped = seed_devices()
    print(f"Inserted: {inserted}")
    print(f"Skipped: {skipped}")


if __name__ == "__main__":
    main()
