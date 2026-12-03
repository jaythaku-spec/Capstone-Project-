from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from threading import Barrier

import pytest
from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.devices import (
    DeviceAlreadyExistsError,
    DeviceCreate,
    DeviceNotFoundError,
    DeviceService,
    DeviceStatus,
)
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


@pytest.fixture
def transaction(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
    database.Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))

    @contextmanager
    def open_service(method="GET"):
        request = Request({"type": "http", "method": method})
        with contextmanager(database.get_session)(request) as session:
            yield DeviceService(SQLAlchemyDeviceRepository(session))

    try:
        yield open_service
    finally:
        engine.dispose()


@pytest.fixture
def router() -> DeviceCreate:
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_devices_and_summary_persist_across_sessions(transaction, router):
    switch = DeviceCreate(
        device_id="SW-102",
        name="Floor Switch",
        device_type="switch",
        ip_address="192.168.10.2",
    )
    with transaction("POST") as service:
        service.register(switch)
        saved_router = service.register(router)

    with transaction() as service:
        assert service.get_device(router.device_id) == saved_router
        assert [device.device_id for device in service.list()] == ["SW-102", "RTR-101"]

    with transaction("PATCH") as service:
        service.update_status(router.device_id, DeviceStatus.OFFLINE)

    with transaction() as service:
        assert service.get_device(router.device_id).status == DeviceStatus.OFFLINE
        assert service.get_device_summary().model_dump(mode="json") == {
            "total_devices": 2,
            "online_count": 1,
            "offline_count": 1,
            "device_types": ["router", "switch"],
        }


def test_duplicate_and_missing_ids_raise_domain_errors(transaction, router):
    with transaction("POST") as service:
        service.register(router)

    with pytest.raises(DeviceAlreadyExistsError, match="RTR-101"):
        with transaction("POST") as service:
            service.register(router.model_copy(update={"name": "Duplicate Router"}))

    with pytest.raises(DeviceNotFoundError, match="MISSING"):
        with transaction() as service:
            service.get_device("MISSING")

    with pytest.raises(DeviceNotFoundError, match="MISSING"):
        with transaction("PATCH") as service:
            service.update_status("MISSING", DeviceStatus.OFFLINE)

    with transaction() as service:
        assert service.get_device(router.device_id).name == router.name
        assert service.list_alerts() == []


def test_repeat_offline_update_retains_one_utc_alert(transaction, router):
    with transaction("POST") as service:
        service.register(router)

    with transaction("PATCH") as service:
        service.update_status(router.device_id, DeviceStatus.OFFLINE)

    with transaction() as service:
        [first_alert] = service.list_alerts()
        assert first_alert.device_id == router.device_id
        assert first_alert.message == "Device RTR-101 went offline."
        assert first_alert.timestamp.utcoffset() == timedelta(0)

    with transaction("PATCH") as service:
        service.update_status(router.device_id, DeviceStatus.OFFLINE)

    with transaction() as service:
        assert service.list_alerts() == [first_alert]


def test_failure_rolls_back_status_and_alert_together(transaction, router):
    with transaction("POST") as service:
        service.register(router)

    with pytest.raises(RuntimeError, match="failure before commit"):
        with transaction("PATCH") as service:
            service.update_status(router.device_id, DeviceStatus.OFFLINE)
            # The alert query autoflushes the staged status and alert before the failure.
            [staged_alert] = service.list_alerts()
            assert staged_alert.device_id == router.device_id
            assert service.get_device(router.device_id).status == DeviceStatus.OFFLINE
            raise RuntimeError("failure before commit")

    with transaction() as service:
        assert service.get_device(router.device_id).status == DeviceStatus.ONLINE
        assert service.list_alerts() == []


def test_concurrent_offline_updates_create_only_one_alert(transaction, router):
    with transaction("POST") as service:
        service.register(router)

    workers = 4
    ready = Barrier(workers, timeout=5)

    def mark_offline():
        ready.wait()
        with transaction("PATCH") as service:
            return service.update_status(router.device_id, DeviceStatus.OFFLINE)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        updates = [pool.submit(mark_offline) for _ in range(workers)]
        assert all(update.result().status == DeviceStatus.OFFLINE for update in updates)

    with transaction() as service:
        [alert] = service.list_alerts()
        assert alert.device_id == router.device_id
