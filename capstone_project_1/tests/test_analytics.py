from datetime import datetime

from app.db import database
from app.db.models import AlertRow
from app.repositories.sqlite_analytics import LATEST_ALERT_LIMIT


def register(client, device_id, device_type="router", status="online"):
    response = client.post("/devices", json={
        "device_id": device_id, "name": f"Device {device_id}", "device_type": device_type,
        "ip_address": "192.168.1.10", "status": status,
    })
    assert response.status_code == 201


def test_empty_analytics_endpoint_returns_zero_counts_and_request_id(client):
    response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-empty"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-empty"
    assert response.json() == {
        "total_devices": 0, "online_count": 0, "offline_count": 0,
        "devices_by_type": [
            {"device_type": device_type, "online_count": 0, "offline_count": 0}
            for device_type in ("router", "switch", "server")
        ],
        "total_alerts": 0, "alerts_by_device": [], "repeated_alert_devices": [], "latest_alerts": [],
    }


def test_sql_groups_each_device_type_by_status(client):
    register(client, "RTR-1")
    register(client, "RTR-2", status="offline")
    register(client, "SW-1", device_type="switch")
    register(client, "SRV-1", device_type="server", status="offline")

    data = client.get("/analytics/devices").json()
    assert (data["total_devices"], data["online_count"], data["offline_count"]) == (4, 2, 2)
    assert data["devices_by_type"] == [
        {"device_type": "router", "online_count": 1, "offline_count": 1},
        {"device_type": "switch", "online_count": 1, "offline_count": 0},
        {"device_type": "server", "online_count": 0, "offline_count": 1},
    ]
    assert data["total_alerts"] == 0
    assert len(data["alerts_by_device"]) == 4
    assert all(row["alert_count"] == 0 for row in data["alerts_by_device"])


def test_left_join_counts_zero_and_inner_join_having_counts_repeated_alerts(client):
    for device_id in ("RTR-1", "RTR-2", "RTR-3"):
        register(client, device_id)
    for device_id, status in (("RTR-1", "offline"), ("RTR-2", "offline"), ("RTR-1", "online"), ("RTR-1", "offline")):
        assert client.patch(f"/devices/{device_id}/status", json={"status": status}).status_code == 200

    data = client.get("/analytics/devices").json()
    assert data["total_alerts"] == 3
    counts = [
        {"device_id": device_id, "device_name": f"Device {device_id}", "alert_count": count}
        for device_id, count in (("RTR-1", 2), ("RTR-2", 1), ("RTR-3", 0))
    ]
    assert data["alerts_by_device"] == counts
    assert data["repeated_alert_devices"] == counts[:1]
    assert data["latest_alerts"][0]["device_name"] == "Device RTR-1"


def test_latest_alerts_obey_global_limit_and_break_timestamp_ties(client):
    register(client, "RTR-1")
    with database.SessionLocal.begin() as session:
        for _ in range(LATEST_ALERT_LIMIT + 1):
            session.add(AlertRow(device_id="RTR-1", message="Status alert", timestamp=datetime(2026, 1, 1)))
        # A higher primary key with an older timestamp must not be treated as newer.
        session.add(AlertRow(device_id="RTR-1", message="Earlier alert", timestamp=datetime(2025, 1, 1)))

    data = client.get("/analytics/devices").json()
    assert data["total_alerts"] == LATEST_ALERT_LIMIT + 2
    assert [item["alert_id"] for item in data["latest_alerts"]] == list(range(LATEST_ALERT_LIMIT + 1, 1, -1))
    assert all(item["timestamp"] == "2026-01-01T00:00:00Z" for item in data["latest_alerts"])


def test_legacy_alert_without_a_registered_device_remains_visible(client):
    register(client, "RTR-1")
    with database.SessionLocal.begin() as session:
        for _ in range(2):
            session.add(AlertRow(device_id="legacy-missing", message="Legacy alert", timestamp=datetime(2026, 1, 1)))

    data = client.get("/analytics/devices").json()
    assert data["total_alerts"] == 2
    assert data["alerts_by_device"][0]["alert_count"] == 0
    assert data["repeated_alert_devices"] == []
    assert all(alert["device_name"] is None for alert in data["latest_alerts"])
