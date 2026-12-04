import pytest

from app.devices import DEFAULT_PAGE_SIZE
from scripts.seed_devices import seed_devices


EXISTING_DEVICE = {
    "device_id": "95d48e3c-7846-4f48-bc14-ca1bba899a3b",
    "name": "Existing Core Router",
    "device_type": "router",
    "ip_address": "192.168.10.2",
    "status": "online",
}


@pytest.fixture
def inventory(client):
    assert client.post("/devices", json=EXISTING_DEVICE).status_code == 201
    assert seed_devices() == (15, 0)
    response = client.get("/devices")
    assert response.status_code == 200
    return response.json()


def test_seeding_is_repeatable_and_preserves_existing_device(client, inventory):
    assert len(inventory) == 16
    assert inventory[0] == EXISTING_DEVICE
    assert len({device["ip_address"] for device in inventory}) == 16
    assert seed_devices() == (0, 15)
    assert client.get("/devices").json() == inventory
    assert client.get("/devices/summary").json() == {
        "total_devices": 16,
        "online_count": 12,
        "offline_count": 4,
        "device_types": ["router", "server", "switch"],
    }
    assert client.get("/alerts").json() == []


def test_seed_skips_existing_demo_ip_and_avoids_device_id_collision(client):
    existing_ip = {**EXISTING_DEVICE, "ip_address": "192.168.60.11"}
    existing_id = {
        **EXISTING_DEVICE, "device_id": "RTR-502", "ip_address": "192.168.10.3",
    }
    assert client.post("/devices", json=existing_ip).status_code == 201
    assert client.post("/devices", json=existing_id).status_code == 201

    assert seed_devices() == (14, 1)
    assert seed_devices() == (0, 15)

    devices = client.get("/devices").json()
    assert len(devices) == 16
    assert devices[:2] == [existing_ip, existing_id]
    [added] = [device for device in devices if device["ip_address"] == "192.168.60.12"]
    assert added["device_id"] == "RTR-502-2"
    assert added["status"] == "offline"


def test_filters_and_search_can_be_combined(client, inventory):
    assert client.get("/devices", params={"status": "offline"}).json() == [
        device for device in inventory if device["status"] == "offline"
    ]
    assert client.get("/devices", params={"device_type": "router"}).json() == [
        device for device in inventory if device["device_type"] == "router"
    ]
    response = client.get("/devices", params={"search": "  cIsCo  "})
    assert [device["name"] for device in response.json()] == [
        "Cisco-Core-Router-01", "Cisco-Edge-Switch-01",
    ]
    combined = client.get("/devices", params={
        "status": "online", "device_type": "switch", "search": "cisco",
    })
    assert [device["device_id"] for device in combined.json()] == ["SW-501"]
    assert client.get("/devices", params={"search": "172.16.60.33"}).json()[0]["name"] == "Backup-Server-03"
    assert client.get("/devices", params={"search": "95D48E3C"}).json() == [EXISTING_DEVICE]
    assert client.get("/devices", params={"search": "no match"}).json() == []


def test_pagination_sorts_matches_by_device_id_and_uses_default_size(client, inventory):
    ordered = sorted(inventory, key=lambda device: device["device_id"])
    page = client.get("/devices", params={"limit": 5, "offset": 5}, headers={"X-Request-ID": "inventory-page"})
    assert page.status_code == 200
    assert page.headers["X-Request-ID"] == "inventory-page"
    assert page.json() == ordered[5:10]
    assert client.get("/devices", params={"limit": 5}).json() == ordered[:5]
    assert client.get("/devices", params={"offset": 3}).json() == ordered[3 : 3 + DEFAULT_PAGE_SIZE]
    assert client.get("/devices", params={"offset": 99}).json() == []
    expected_switches = [device for device in ordered if device["device_type"] == "switch"]
    assert client.get("/devices", params={"device_type": "switch", "limit": 2, "offset": 1}).json() == expected_switches[1:3]


@pytest.mark.parametrize(("parameter", "value"), [
    ("limit", 0), ("limit", 101), ("offset", -1), ("status", "unknown"), ("device_type", "unknown"),
])
def test_invalid_inventory_query_returns_422(client, parameter, value):
    response = client.get("/devices", params={parameter: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", parameter]
    assert response.headers["X-Request-ID"]
