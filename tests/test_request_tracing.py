from contextlib import contextmanager
from datetime import datetime
import json
import re

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import sessionmaker
import structlog

from app.db import database, models
from app.main import app


DEVICE = {
    "device_id": "RTR-401",
    "name": "Branch Router",
    "device_type": "router",
    "ip_address": "192.168.10.41",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = URL.create("sqlite", database=str(tmp_path / "tracing.db"))
    engine = create_engine(url, connect_args={"check_same_thread": False})
    monkeypatch.setattr(models, "engine", engine)
    monkeypatch.setattr("app.main.engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))

    def override_get_session(request: Request):
        yield from database.get_session(request)

    app.dependency_overrides[database.get_session] = override_get_session
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(database.get_session, None)
        engine.dispose()


def read_logs(capfd):
    return [
        json.loads(line)
        for line in capfd.readouterr().err.splitlines()
        if line.startswith("{")
    ]


def test_request_ids_are_valid_and_isolated(client, capfd):
    provided = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    generated = client.get("/health")
    invalid = client.get("/health", headers={"X-Request-ID": "unsafe value!"})
    too_long = client.get("/health", headers={"X-Request-ID": "x" * 65})
    for response in [provided, generated, invalid, too_long]:
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
    ids = [response.headers["X-Request-ID"] for response in [provided, generated, invalid, too_long]]
    assert ids[0] == "lab-trace-101"
    assert all(re.fullmatch(r"[0-9a-f]{32}", value) for value in ids[1:])
    assert len(set(ids)) == 4
    records = read_logs(capfd)
    assert [record["request_id"] for record in records] == ids
    assert {record["event"] for record in records} == {"request_completed"}


def test_offline_workflow_correlates_logs_and_persists_once(client, capfd):
    registered = client.post("/devices", json=DEVICE, headers={"X-Request-ID": "registration-401"})
    assert registered.status_code == 201
    registration = read_logs(capfd)
    assert [record["event"] for record in registration] == [
        "device_registration_requested", "device_registered", "request_completed"
    ]
    assert all(record["request_id"] == "registration-401" for record in registration)
    assert registration[1]["device_id"] == DEVICE["device_id"]

    response = client.patch(
        "/devices/RTR-401/status", json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-401"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-401"
    assert response.json()["status"] == "offline"
    records = read_logs(capfd)
    assert [record["event"] for record in records] == [
        "device_status_changed", "offline_alert_created", "request_completed"
    ]
    for record in records:
        assert record["request_id"] == "lab-trace-401"
        assert record["level"] == "info"
        assert datetime.fromisoformat(record["timestamp"]).utcoffset() is not None
    assert records[-1]["path"] == "/devices/{device_id}/status"
    assert records[-1]["method"] == "PATCH"
    assert records[-1]["status_code"] == 200
    assert records[-1]["duration_ms"] >= 0

    assert client.patch("/devices/RTR-401/status", json={"status": "offline"}).status_code == 200
    assert [record["event"] for record in read_logs(capfd)] == ["request_completed"]
    (alert,) = client.get("/alerts").json()
    assert alert["device_id"] == DEVICE["device_id"]


def test_domain_errors_log_once_without_query_or_raw_unsafe_id(client, capfd):
    missing = client.get(
        "/devices/unsafe%20id?token=HIDDEN-QUERY",
        headers={"X-Request-ID": "lab-trace-404"},
    )
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Device 'unsafe id' was not found"}
    records = read_logs(capfd)
    assert [record["event"] for record in records] == ["device_not_found", "request_completed"]
    assert records[0]["level"] == "warning"
    assert records[0]["error_type"] == "DeviceNotFoundError"
    assert records[0]["device_id"] is None
    assert records[1]["path"] == "/devices/{device_id}"
    assert records[1]["status_code"] == 404
    assert "HIDDEN-QUERY" not in str(records)
    assert "unsafe id" not in str(records)
    assert all(record["request_id"] == "lab-trace-404" for record in records)

    assert client.post("/devices", json=DEVICE).status_code == 201
    read_logs(capfd)
    duplicate = client.post("/devices", json=DEVICE)
    assert duplicate.status_code == 409
    assert duplicate.json() == {"detail": "Device 'RTR-401' is already registered"}
    warnings = [record for record in read_logs(capfd) if record["level"] == "warning"]
    assert [record["error_type"] for record in warnings] == ["DeviceAlreadyExistsError"]
    invalid = client.patch("/devices/RTR-401/status", json={"status": "unknown"})
    assert invalid.status_code == 422
    assert invalid.headers["X-Request-ID"]


def test_redaction_masks_rendered_fields(client, capfd):
    structlog.get_logger("netpulse.test").info(
        "redaction_demo", token="DEMO-DO-NOT-USE", Authorization="DEMO-DO-NOT-USE",
        device_id="RTR-TEST",
    )
    output = capfd.readouterr().err
    assert "DEMO-DO-NOT-USE" not in output
    record = json.loads(output)
    assert record["event"] == "redaction_demo"
    assert record["token"] == record["Authorization"] == "***"
    assert record["device_id"] == "RTR-TEST"


def test_500_is_correlated_and_omits_uncommitted_events_and_exception_text(client, capfd):
    assert client.post("/devices", json=DEVICE).status_code == 201
    read_logs(capfd)
    previous = app.dependency_overrides[database.get_session]

    def fail_commit(_session):
        raise RuntimeError("DEMO-PRIVATE-EXCEPTION-TEXT")

    def failing_session(request: Request):
        with contextmanager(database.get_session)(request) as session:
            # Inject the failure after the service has staged the status and alert.
            event.listen(session, "before_commit", fail_commit, once=True)
            yield session

    app.dependency_overrides[database.get_session] = failing_session
    try:
        response = client.patch(
            "/devices/RTR-401/status", json={"status": "offline"},
            headers={"X-Request-ID": "rollback-401"},
        )
    finally:
        app.dependency_overrides[database.get_session] = previous

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert response.headers["X-Request-ID"] == "rollback-401"
    records = read_logs(capfd)
    assert [record["event"] for record in records] == ["request_failed", "request_completed"]
    assert all(record["request_id"] == "rollback-401" for record in records)
    assert records[0]["level"] == "error"
    assert records[0]["error_type"] == "RuntimeError"
    assert any(frame["function"] == "fail_commit" for frame in records[0]["stack_trace"])
    assert "DEMO-PRIVATE-EXCEPTION-TEXT" not in str(records)
    assert records[1]["status_code"] == 500
    assert client.get("/devices/RTR-401").json()["status"] == "online"
    assert client.get("/alerts").json() == []
