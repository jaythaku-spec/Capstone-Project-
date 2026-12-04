from urllib.parse import quote

import pytest


REGISTRATION = {
    "device_id": "RTR-106",
    "name": "Chennai-Edge-Router",
    "device_type": "router",
    "ip_address": "192.168.80.10",
}


def test_registration_schema_and_saved_device_match_the_dashboard(client):
    schema = client.get("/openapi.json").json()["components"]["schemas"]["DeviceCreate"]
    assert set(schema["required"]) == set(REGISTRATION)
    assert schema["properties"]["status"]["default"] == "online"

    response = client.post("/devices", json=REGISTRATION, headers={"X-Request-ID": "hands-on-6"})
    expected = {**REGISTRATION, "status": "online"}
    assert response.status_code == 201
    assert response.headers["X-Request-ID"] == "hands-on-6"
    assert response.json() == expected
    assert client.get("/devices/RTR-106").json() == expected

    duplicate = client.post("/devices", json={**REGISTRATION, "name": "Duplicate"})
    assert duplicate.status_code == 409
    assert duplicate.json() == {"detail": "Device RTR-106 already exists."}
    assert client.get("/devices").json() == [expected]


@pytest.mark.parametrize("field", tuple(REGISTRATION))
def test_registration_requires_each_form_field(client, field):
    response = client.post("/devices", json={key: value for key, value in REGISTRATION.items() if key != field})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert client.get("/devices").json() == []


@pytest.mark.parametrize(("field", "value"), [
    ("name", ""), ("device_type", "firewall"), ("ip_address", "192.168.80.256"),
])
def test_registration_validates_name_type_and_ipv4(client, field, value):
    response = client.post("/devices", json={**REGISTRATION, field: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert client.get("/devices").json() == []


def test_registration_requires_an_addressable_device_id(client):
    for device_id in ("site/router", r"site\router", ".", "..", "summary"):
        response = client.post("/devices", json={**REGISTRATION, "device_id": device_id})
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["body", "device_id"]
    assert client.get("/devices").json() == []

    valid_id = "Edge Router #1"
    assert client.post("/devices", json={**REGISTRATION, "device_id": valid_id}).status_code == 201
    path = f"/devices/{quote(valid_id, safe='')}"
    assert client.get(path).json()["device_id"] == valid_id
    assert client.patch(f"{path}/status", json={"status": "offline"}).status_code == 200
