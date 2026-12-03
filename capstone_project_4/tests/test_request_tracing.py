import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
import structlog
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.logging_config import configure_logging
from app.main import app


REQUEST_ID = "X-Request-ID"
ROUTER = {
    "device_id": "RTR-401",
    "name": "Branch Router",
    "device_type": "router",
    "ip_address": "192.168.10.41",
    "status": "online",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "request-tests.db"
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))

    def override_get_session(request: Request):
        yield from database.get_session(request)

    app.dependency_overrides[database.get_session] = override_get_session
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def json_events(stdout):
    return [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]


def test_generates_a_new_request_id_per_response(client, capfd):
    first = client.get("/health")
    second = client.get("/health")

    assert first.json() == second.json() == {"status": "ok"}
    ids = [first.headers[REQUEST_ID], second.headers[REQUEST_ID]]
    assert ids[0] != ids[1]
    assert all(re.fullmatch(r"[0-9a-f]{32}", request_id) for request_id in ids)

    records = json_events(capfd.readouterr().out)
    assert [record["request_id"] for record in records] == ids
    for record in records:
        assert record["event"] == "request_completed"
        assert record["level"] == "info"
        assert record["method"] == "GET"
        assert record["path"] == "/health"
        assert record["status_code"] == 200
        assert record["duration_ms"] >= 0
        assert datetime.fromisoformat(record["timestamp"]).utcoffset() == timedelta(0)


@pytest.mark.parametrize("supplied", ["lab_trace-101", "a" * 64])
def test_echoes_a_valid_client_request_id(client, capfd, supplied):
    response = client.get("/health", headers={REQUEST_ID: supplied})

    assert response.headers.get_list(REQUEST_ID) == [supplied]
    [completion] = json_events(capfd.readouterr().out)
    assert completion["request_id"] == supplied


@pytest.mark.parametrize("supplied", ["", "invalid/example", "b" * 65])
def test_replaces_an_invalid_request_id(client, capfd, supplied):
    response = client.get("/health", headers={REQUEST_ID: supplied})

    request_id = response.headers[REQUEST_ID]
    assert re.fullmatch(r"[0-9a-f]{32}", request_id)
    raw = capfd.readouterr().out
    if supplied:
        assert supplied not in raw
    [completion] = json_events(raw)
    assert completion["request_id"] == request_id


def test_duplicate_header_values_are_replaced(client, capfd):
    response = client.get("/health", headers=[(REQUEST_ID, "first-id"), (REQUEST_ID, "second-id")])

    [request_id] = response.headers.get_list(REQUEST_ID)
    assert re.fullmatch(r"[0-9a-f]{32}", request_id)
    [completion] = json_events(capfd.readouterr().out)
    assert completion["request_id"] == request_id


def test_register_and_update_traces_include_one_persisted_alert(client, capfd):
    registration = client.post("/devices", json=ROUTER, headers={REQUEST_ID: "registration-401"})
    assert registration.status_code == 201
    assert registration.json() == ROUTER

    records = json_events(capfd.readouterr().out)
    assert [record["event"] for record in records] == [
        "device_registration_requested", "device_registered", "request_completed",
    ]
    assert all(record["request_id"] == "registration-401" for record in records)
    assert all(record["device_id"] == ROUTER["device_id"] for record in records[:2])

    path = "/devices/RTR-401/status"
    changed = client.patch(path, json={"status": "offline"}, headers={REQUEST_ID: "lab-trace-401"})
    assert changed.status_code == 200
    assert changed.headers[REQUEST_ID] == "lab-trace-401"
    assert changed.json()["status"] == "offline"

    records = json_events(capfd.readouterr().out)
    assert [record["event"] for record in records] == [
        "device_status_changed", "offline_alert_created", "request_completed",
    ]
    assert all(record["request_id"] == "lab-trace-401" for record in records)
    assert all(record["device_id"] == ROUTER["device_id"] for record in records[:2])
    assert records[-1]["path"] == "/devices/{device_id}/status"
    assert records[-1]["method"] == "PATCH"

    first_alerts = client.get("/alerts").json()
    assert len(first_alerts) == 1
    assert first_alerts[0]["device_id"] == ROUTER["device_id"]
    repeated = client.patch(path, json={"status": "offline"}, headers={REQUEST_ID: "repeat-401"})
    assert repeated.json() == changed.json()
    assert client.get("/alerts").json() == first_alerts
    assert client.get("/devices/RTR-401").json()["status"] == "offline"

    records = json_events(capfd.readouterr().out)
    repeat_records = [record for record in records if record["request_id"] == "repeat-401"]
    assert [record["event"] for record in repeat_records] == ["request_completed"]


def test_errors_keep_responses_and_log_only_safe_fields(client, capfd):
    client.post("/devices", json=ROUTER)
    capfd.readouterr()

    duplicate = client.post("/devices", json=ROUTER, headers={REQUEST_ID: "trace-409"})
    missing = client.get(
        "/devices/unknown@example?token=QUERY-DEMO", headers={REQUEST_ID: "trace-404"},
    )
    invalid = client.patch(
        "/devices/RTR-401/status", json={"status": "invalid-body-example"},
        headers={REQUEST_ID: "trace-422"},
    )

    assert duplicate.json() == {"detail": "Device RTR-401 already exists."}
    assert missing.json() == {"detail": "Device unknown@example was not found."}
    assert invalid.json()["detail"][0]["loc"] == ["body", "status"]
    assert [response.status_code for response in (duplicate, missing, invalid)] == [409, 404, 422]
    assert [response.headers[REQUEST_ID] for response in (duplicate, missing, invalid)] == [
        "trace-409", "trace-404", "trace-422",
    ]

    raw = capfd.readouterr().out
    assert "QUERY-DEMO" not in raw
    assert "unknown@example" not in raw
    assert "invalid-body-example" not in raw
    records = json_events(raw)
    duplicate_warning, missing_warning = [record for record in records if record["level"] == "warning"]
    assert duplicate_warning["event"] == "device_already_exists"
    assert duplicate_warning["error_type"] == "DeviceAlreadyExistsError"
    assert duplicate_warning["device_id"] == "RTR-401"
    assert missing_warning["event"] == "device_not_found"
    assert missing_warning["error_type"] == "DeviceNotFoundError"
    assert missing_warning["device_id"] == "***"
    completes = [record for record in records if record["event"] == "request_completed"]
    assert [record["status_code"] for record in completes] == [409, 404, 422]


def test_commit_failure_keeps_the_id_and_logs_a_safe_stack(client, capfd, monkeypatch):
    client.post("/devices", json=ROUTER)
    capfd.readouterr()
    session_factory = database.SessionLocal

    def fail_commit(session):
        session.flush()
        raise RuntimeError("UNSAFE-DB-ERROR-EXAMPLE")

    def failing_session():
        session = session_factory()
        event.listen(session, "before_commit", fail_commit, once=True)
        return session

    with monkeypatch.context() as patch:
        patch.setattr(database, "SessionLocal", failing_session)
        response = client.patch(
            "/devices/RTR-401/status", json={"status": "offline"},
            headers={REQUEST_ID: "failed-commit"},
        )

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert response.headers[REQUEST_ID] == "failed-commit"
    raw = capfd.readouterr().out
    assert "UNSAFE-DB-ERROR-EXAMPLE" not in raw
    failed, completed = json_events(raw)
    assert failed["event"] == "request_failed"
    assert failed["level"] == "error"
    assert failed["error_type"] == "RuntimeError"
    assert any(frame["function"] == "fail_commit" for frame in failed["exception"])
    assert completed["event"] == "request_completed"
    assert completed["status_code"] == 500
    assert failed["request_id"] == completed["request_id"] == "failed-commit"
    assert client.get("/devices/RTR-401").json()["status"] == "online"
    assert client.get("/alerts").json() == []


def test_concurrent_requests_keep_separate_ids(client, capfd):
    client.post("/devices", json=ROUTER)
    capfd.readouterr()

    def probe(request_id):
        return client.get("/devices/RTR-401/probe", headers={REQUEST_ID: request_id})

    ids = ["parallel-1", "parallel-2"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(probe, ids))

    assert [response.headers[REQUEST_ID] for response in responses] == ids
    assert all(response.json()["simulated"] is True for response in responses)
    records = json_events(capfd.readouterr().out)
    assert sorted(record["request_id"] for record in records) == ids
    assert all(record["event"] == "request_completed" for record in records)


def test_rendered_json_masks_sensitive_fields(capfd):
    configure_logging()
    fake_fields = dict.fromkeys(
        ("ToKeN", "PASSWORD", "api_key", "Authorization", "secret"), "DEMO-DO-NOT-USE",
    )
    structlog.get_logger("netpulse.test").info("redaction_demo", device_id="RTR-TEST", **fake_fields)

    output = capfd.readouterr().out
    assert "DEMO-DO-NOT-USE" not in output
    [record] = json_events(output)
    assert record["event"] == "redaction_demo"
    assert record["device_id"] == "RTR-TEST"
    assert all(record[key] == "***" for key in fake_fields)
    print(output, end="")
