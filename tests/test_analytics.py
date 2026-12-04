from contextlib import closing
from datetime import datetime, timedelta
from hashlib import sha256
import sqlite3

import pytest

from app.db.database import session_scope
from app.db.models import AlertRow
from scripts.seed_demo_alerts import backup_database, cleanup_demo_alerts, seed_demo_alerts


def register(client, device_id, kind, ip, status="online"):
    response = client.post("/devices", json={
        "device_id": device_id,
        "name": f"Device {device_id}",
        "device_type": kind,
        "ip_address": ip,
        "status": status,
    })
    assert response.status_code == 201


def add_alerts(*rows):
    with session_scope(write=True) as session:
        alerts = [
            AlertRow(device_id=device_id, message=message, timestamp=timestamp)
            for device_id, message, timestamp in rows
        ]
        session.add_all(alerts)
        session.flush()
        return [alert.id for alert in alerts]


def test_empty_analytics_returns_zero_counts_and_request_id(client):
    response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-empty"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-empty"
    assert response.json() == {
        "total_devices": 0, "online_count": 0, "offline_count": 0,
        "counts_by_status": {"online": 0, "offline": 0},
        "counts_by_type": [
            {"device_type": kind, "online": 0, "offline": 0, "total": 0}
            for kind in ["router", "switch", "server"]
        ],
        "total_alerts": 0,
        "alert_counts_by_device": [],
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }


def test_grouping_and_joins_keep_zero_alert_devices(client, tmp_path):
    register(client, "R-1", "router", "192.168.60.11", "offline")
    register(client, "R-2", "router", "192.168.60.12")
    register(client, "SW-1", "switch", "10.20.60.21")
    at = datetime(2026, 12, 4, 8)
    old, first, second, orphan = add_alerts(
        ("R-1", "Older router alert", at),
        ("SW-1", "Switch alert", at + timedelta(minutes=1)),
        ("R-1", "Newest router alert", at + timedelta(minutes=1)),
        ("NO-DEVICE", "Historical alert for a missing device", at - timedelta(minutes=1)),
    )
    database = tmp_path / "netpulse-test.db"
    before = sha256(database.read_bytes()).hexdigest()
    result = client.get("/analytics/devices").json()
    assert sha256(database.read_bytes()).hexdigest() == before

    assert result["total_devices"] == 3
    assert result["counts_by_status"] == {"online": 2, "offline": 1}
    assert result["counts_by_type"] == [
        {"device_type": "router", "online": 1, "offline": 1, "total": 2},
        {"device_type": "switch", "online": 1, "offline": 0, "total": 1},
        {"device_type": "server", "online": 0, "offline": 0, "total": 0},
    ]
    assert result["total_alerts"] == 4
    assert [(row["device_id"], row["alert_count"]) for row in result["alert_counts_by_device"]] == [
        ("R-1", 2), ("SW-1", 1), ("R-2", 0),
    ]
    assert result["repeated_alert_devices"] == [{
        "device_id": "R-1", "device_name": "Device R-1", "device_type": "router", "alert_count": 2,
    }]
    assert [row["alert_id"] for row in result["latest_alerts"]] == [second, first, old, orphan]
    assert result["latest_alerts"][0]["device_name"] == "Device R-1"
    assert result["latest_alerts"][0]["timestamp"].endswith("Z")
    assert result["latest_alerts"][-1]["device_name"] is None


def test_latest_alerts_are_limited_and_have_a_stable_tie_breaker(client):
    register(client, "R-1", "router", "192.168.60.11")
    at = datetime(2026, 12, 4, 8)
    ids = add_alerts(*[("R-1", f"Alert {number}", at) for number in range(7)])

    result = client.get("/analytics/devices").json()
    assert result["total_alerts"] == 7
    assert result["repeated_alert_devices"][0]["alert_count"] == 7
    assert [alert["alert_id"] for alert in result["latest_alerts"]] == ids[::-1][:5]


def test_backup_demo_seed_repeat_and_cleanup_are_scoped(client, tmp_path):
    register(client, "R-1", "router", "192.168.60.11", "offline")
    register(client, "SW-1", "switch", "10.20.60.21", "offline")
    register(client, "S-1", "server", "172.16.60.31")
    register(client, "R-2", "router", "192.168.60.12")
    (real_id,) = add_alerts(("R-2", "[NetPulse H7 DEMO 01] unrelated alert", datetime(2026, 12, 4)))
    devices = client.get("/devices").json()
    database = tmp_path / "netpulse-test.db"
    backup = backup_database(database, tmp_path / "backups")

    with session_scope(write=True) as session:
        inserted, skipped = seed_demo_alerts(session)
    assert len(inserted) == 4 and skipped == []
    with session_scope(write=True) as session:
        assert seed_demo_alerts(session) == ([], inserted)

    analytics = client.get("/analytics/devices").json()
    assert analytics["total_alerts"] == 5
    assert [(row["device_id"], row["alert_count"]) for row in analytics["repeated_alert_devices"]] == [
        ("R-1", 2), ("R-2", 2),
    ]
    with closing(sqlite3.connect(backup)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert connection.execute("SELECT id FROM alerts").fetchall() == [(real_id,)]

    with session_scope(write=True) as session:
        assert cleanup_demo_alerts(session) == inserted
    with session_scope(write=True) as session:
        assert cleanup_demo_alerts(session) == []
    assert client.get("/devices").json() == devices
    remaining = client.get("/analytics/devices").json()
    assert [row["alert_id"] for row in remaining["latest_alerts"]] == [real_id]


def test_backup_refuses_database_with_missing_alert_schema(tmp_path):
    source = tmp_path / "old.db"
    directory = tmp_path / "backups"
    with closing(sqlite3.connect(source)) as connection:
        connection.execute("CREATE TABLE devices (device_id TEXT, status TEXT, device_type TEXT)")

    before = source.read_bytes()
    with pytest.raises(ValueError, match="missing required alerts columns"):
        backup_database(source, directory)
    assert source.read_bytes() == before
    assert not directory.exists()
