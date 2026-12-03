from datetime import timedelta

import pytest

from app.devices import (
    DeviceAlreadyExistsError,
    DeviceCreate,
    DeviceNotFoundError,
    DeviceService,
    DeviceStatus,
    InMemoryDeviceRepository,
)


@pytest.fixture
def service() -> DeviceService:
    return DeviceService(InMemoryDeviceRepository())


@pytest.fixture
def router() -> DeviceCreate:
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_registration(service: DeviceService, router: DeviceCreate) -> None:
    registered = service.register(router)

    assert registered.model_dump() == router.model_dump()
    assert registered.status == DeviceStatus.ONLINE
    assert service.get(router.device_id) == registered
    assert service.list() == [registered]


def test_empty_device_summary(service: DeviceService) -> None:
    assert service.get_device_summary().model_dump(mode="json") == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_device_summary_counts_and_sorts_unique_types(
    service: DeviceService, router: DeviceCreate
) -> None:
    service.register(
        DeviceCreate(
            device_id="SW-102",
            name="Floor Switch",
            device_type="switch",
            ip_address="192.168.10.2",
        )
    )
    service.register(router)
    service.register(router.model_copy(update={"device_id": "RTR-103"}))
    service.update_status(router.device_id, DeviceStatus.OFFLINE)

    assert service.get_device_summary().model_dump(mode="json") == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_duplicate_id_is_rejected(service: DeviceService, router: DeviceCreate) -> None:
    service.register(router)

    with pytest.raises(DeviceAlreadyExistsError, match="RTR-101"):
        service.register(router.model_copy(update={"name": "Other Router"}))

    assert service.get(router.device_id).name == "Branch Router"


def test_get_missing_device_raises(service: DeviceService) -> None:
    with pytest.raises(DeviceNotFoundError, match="RTR-999"):
        service.get("RTR-999")


def test_update_missing_device_raises(service: DeviceService) -> None:
    with pytest.raises(DeviceNotFoundError, match="RTR-999"):
        service.update_status("RTR-999", DeviceStatus.OFFLINE)

    assert service.list_alerts() == []


def test_initially_offline_device_has_no_alert(service: DeviceService, router: DeviceCreate) -> None:
    registered = service.register(router.model_copy(update={"status": DeviceStatus.OFFLINE}))

    assert registered.status == DeviceStatus.OFFLINE
    assert service.list_alerts() == []


def test_online_to_offline_creates_utc_alert(service: DeviceService, router: DeviceCreate) -> None:
    service.register(router)

    updated = service.update_status(router.device_id, DeviceStatus.OFFLINE)

    assert updated.status == DeviceStatus.OFFLINE
    assert service.get(router.device_id).status == DeviceStatus.OFFLINE
    [alert] = service.list_alerts()
    assert alert.device_id == router.device_id
    assert alert.message == "Device RTR-101 went offline."
    assert alert.timestamp.utcoffset() == timedelta(0)


def test_repeated_offline_update_keeps_one_alert(service: DeviceService, router: DeviceCreate) -> None:
    service.register(router)
    service.update_status(router.device_id, DeviceStatus.OFFLINE)
    original_alerts = service.list_alerts()

    service.update_status(router.device_id, DeviceStatus.OFFLINE)

    assert len(original_alerts) == 1
    assert service.list_alerts() == original_alerts


def test_new_outage_creates_a_second_alert(service: DeviceService, router: DeviceCreate) -> None:
    service.register(router)
    service.update_status(router.device_id, DeviceStatus.OFFLINE)
    service.update_status(router.device_id, DeviceStatus.ONLINE)
    assert len(service.list_alerts()) == 1

    service.update_status(router.device_id, DeviceStatus.OFFLINE)

    assert len(service.list_alerts()) == 2


def test_returned_models_do_not_mutate_storage(service: DeviceService, router: DeviceCreate) -> None:
    registered = service.register(router)
    registered.name = "Changed"
    service.list()[0].name = "Also changed"
    service.get(router.device_id).name = "Changed again"
    assert service.get(router.device_id).name == "Branch Router"

    updated = service.update_status(router.device_id, DeviceStatus.OFFLINE)
    updated.status = DeviceStatus.ONLINE
    service.list_alerts()[0].message = "Changed"
    assert service.get(router.device_id).status == DeviceStatus.OFFLINE
    assert service.list_alerts()[0].message == "Device RTR-101 went offline."
