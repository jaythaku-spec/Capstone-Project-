import sqlite3
from contextlib import closing

import pytest
from sqlalchemy import create_engine

from app.db import database
from scripts.seed_alerts import run_demo


def register_demo_devices(client):
    for device_id in ("RTR-103", "SW-201", "SRV-301"):
        response = client.post("/devices", json={
            "device_id": device_id, "name": f"Device {device_id}", "device_type": "router",
            "ip_address": "192.168.10.17",
        })
        assert response.status_code == 201


def test_first_demo_backup_precedes_writes_and_second_seed_is_idempotent(client):
    register_demo_devices(client)
    original = client.get("/devices").json()
    first = run_demo()
    assert (first.inserted, first.skipped, first.alert_ids) == (4, 0, [1, 2, 3, 4])
    with closing(sqlite3.connect(first.backup_path)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert connection.execute("SELECT count(*) FROM devices").fetchone() == (3,)
        assert connection.execute("SELECT count(*) FROM alerts").fetchone() == (0,)

    before_repeat = client.get("/analytics/devices").json()
    second = run_demo()
    assert (second.inserted, second.skipped, second.alert_ids) == (0, 4, first.alert_ids)
    assert second.backup_path != first.backup_path
    assert client.get("/analytics/devices").json() == before_repeat
    assert before_repeat["repeated_alert_devices"] == [
        {"device_id": "RTR-103", "device_name": "Device RTR-103", "alert_count": 2},
    ]
    assert client.get("/devices").json() == original


def test_demo_cleanup_removes_only_marked_alerts_and_preserves_devices(client):
    register_demo_devices(client)
    assert client.patch("/devices/SW-201/status", json={"status": "offline"}).status_code == 200
    original_alerts = client.get("/alerts").json()
    original_devices = client.get("/devices").json()
    seeded = run_demo()

    cleanup = run_demo(cleanup=True)
    assert cleanup.removed == 4
    assert cleanup.alert_ids == seeded.alert_ids
    with closing(sqlite3.connect(cleanup.backup_path)) as connection:
        assert connection.execute("SELECT count(*) FROM alerts").fetchone() == (5,)
    assert run_demo(cleanup=True).removed == 0
    assert client.get("/alerts").json() == original_alerts
    assert client.get("/devices").json() == original_devices


def test_seed_leaves_database_with_missing_alert_schema_alone(tmp_path, monkeypatch):
    path = tmp_path / "pre-analytics.db"
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TABLE devices (device_id TEXT PRIMARY KEY)")
    original_bytes = path.read_bytes()
    engine = create_engine(f"sqlite:///{path}")
    monkeypatch.setattr(database, "engine", engine)
    try:
        with pytest.raises(ValueError, match="devices and alerts tables"):
            run_demo()
        assert path.read_bytes() == original_bytes
        assert not (tmp_path / "backups").exists()
    finally:
        engine.dispose()
