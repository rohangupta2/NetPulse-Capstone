from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe

import jwt
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError

from app import config
from app.db import database
from app.db import models
from app.db.models import AlertRow, DeviceRow, UserRow
from app.security import create_access_token, verify_password
from scripts.seed_users import seed_users


PASSWORD = "test-only-password"
DEVICE = {
    "device_id": "RTR-AUTH", "name": "Lab Router", "device_type": "router", "ip_address": "192.0.2.6",
}


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def users(anonymous_client, test_password_hash):
    with database.session_scope(write=True) as session:
        rows = [
            UserRow(username="admin", role="admin", hashed_password=test_password_hash),
            UserRow(username="viewer", role="viewer", hashed_password=test_password_hash),
            UserRow(username="inactive", role="viewer", hashed_password=test_password_hash, is_active=False),
            UserRow(username="corrupt", role="viewer", hashed_password="not-a-password-hash"),
            UserRow(username="unreadable", role="viewer", hashed_password="$argon2id$malformed"),
        ]
        session.add_all(rows)
        session.flush()
        return {row.username: row.id for row in rows}


def assert_unauthorized(response):
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Invalid credentials"}


@pytest.mark.parametrize("role", ["admin", "viewer"])
def test_login_and_safe_profile(anonymous_client, users, role):
    login = anonymous_client.post("/auth/login", json={"username": role, "password": PASSWORD})
    assert login.status_code == 200
    assert login.headers["Cache-Control"] == "no-store"
    payload = login.json()
    assert payload.keys() == {"access_token", "token_type"}
    assert payload["token_type"] == "bearer"
    claims = jwt.decode(payload["access_token"], config.JWT_SECRET_KEY, algorithms=["HS256"])
    assert claims == {"sub": users[role], "iat": claims["iat"], "exp": claims["exp"]}
    assert claims["exp"] - claims["iat"] == 30 * 60
    profile = anonymous_client.get("/auth/me", headers=bearer(payload["access_token"]))
    assert profile.status_code == 200
    assert profile.json() == {"username": role, "role": role, "is_active": True}


@pytest.mark.parametrize("username,password", [
    ("admin", "wrong-test-password"), ("unknown", PASSWORD), ("inactive", PASSWORD),
    ("corrupt", PASSWORD), ("unreadable", PASSWORD),
])
def test_login_failures_are_generic(anonymous_client, users, username, password):
    response = anonymous_client.post("/auth/login", json={"username": username, "password": password})
    assert_unauthorized(response)


def test_login_validation_and_logs_do_not_echo_secrets(anonymous_client, users, capfd):
    marker = "test-only-input-marker"
    response = anonymous_client.post("/auth/login", json={"username": "admin", "password": [marker]})
    assert response.status_code == 422
    assert response.json() == {"detail": "Invalid login request"}
    assert marker not in response.text
    assert_unauthorized(anonymous_client.post("/auth/login", json={"username": "admin", "password": marker}))
    assert_unauthorized(anonymous_client.get("/auth/me", headers=bearer(marker)))
    assert marker not in capfd.readouterr().err


def test_public_and_protected_routes_without_token(anonymous_client):
    for path in ("/health", "/docs", "/openapi.json"):
        assert anonymous_client.get(path).status_code == 200
    for path in ("/auth/me", "/devices", "/devices/summary", "/devices/RTR-AUTH", "/devices/RTR-AUTH/probe",
                 "/alerts", "/analytics/devices"):
        assert_unauthorized(anonymous_client.get(path))
    assert_unauthorized(anonymous_client.post("/devices", json=DEVICE))
    assert_unauthorized(anonymous_client.patch("/devices/RTR-AUTH/status", json={"status": "offline"}))


@pytest.mark.parametrize("case", ["expired", "incorrect-signature", "missing-exp", "missing-iat", "missing-sub", "malformed"])
def test_invalid_tokens_are_rejected(anonymous_client, users, case):
    now = datetime.now(timezone.utc)
    claims = {"sub": users["admin"], "iat": now - timedelta(minutes=1), "exp": now + timedelta(minutes=1)}
    secret = config.JWT_SECRET_KEY
    if case == "expired":
        claims["exp"] = now - timedelta(seconds=1)
    elif case == "incorrect-signature":
        secret = token_urlsafe(48)
    elif case.startswith("missing-"):
        del claims[case.removeprefix("missing-")]
    token = "invalid-test-token" if case == "malformed" else jwt.encode(claims, secret, algorithm="HS256")
    assert_unauthorized(anonymous_client.get("/devices", headers=bearer(token)))


@pytest.mark.parametrize("change", ["disable", "delete", "demote"])
def test_current_database_account_controls_existing_tokens(anonymous_client, users, change):
    headers = bearer(create_access_token(users["admin"]))
    assert anonymous_client.get("/auth/me", headers=headers).status_code == 200
    with database.session_scope(write=True) as session:
        admin = session.get(UserRow, users["admin"])
        if change == "disable":
            admin.is_active = False
        elif change == "delete":
            session.delete(admin)
            session.flush()
            session.add(UserRow(username="admin", role="admin", hashed_password=admin.hashed_password))
        else:
            admin.role = "viewer"

    profile = anonymous_client.get("/auth/me", headers=headers)
    if change == "demote":
        assert profile.json()["role"] == "viewer"
        assert anonymous_client.post("/devices", json=DEVICE, headers=headers).status_code == 403
    else:
        assert_unauthorized(profile)


def test_viewer_reads_and_probe_are_read_only_while_admin_can_write(anonymous_client, users):
    admin = bearer(create_access_token(users["admin"]))
    viewer = bearer(create_access_token(users["viewer"]))
    assert anonymous_client.post("/devices", json=DEVICE, headers=viewer).status_code == 403
    assert anonymous_client.post("/devices", json=DEVICE, headers=admin).status_code == 201
    assert anonymous_client.patch("/devices/RTR-AUTH/status", json={"status": "offline"}, headers=viewer).status_code == 403
    for path in ("/devices", "/devices/summary", "/devices/RTR-AUTH", "/alerts", "/analytics/devices"):
        assert anonymous_client.get(path, headers=viewer).status_code == 200
    assert anonymous_client.get("/devices/RTR-AUTH/probe", headers=viewer).json()["simulated"] is True
    assert anonymous_client.get("/devices/RTR-AUTH", headers=viewer).json()["status"] == "online"
    assert anonymous_client.get("/alerts", headers=viewer).json() == []
    updated = anonymous_client.patch("/devices/RTR-AUTH/status", json={"status": "offline"}, headers=admin)
    assert updated.status_code == 200 and updated.json()["status"] == "offline"
    assert len(anonymous_client.get("/alerts", headers=viewer).json()) == 1


@pytest.mark.parametrize("field,max_length", [("device_id", 64), ("name", 120)])
def test_device_validation_keeps_safe_field_errors(client, field, max_length):
    value = "x" * (max_length + 1)
    response = client.post("/devices", json=DEVICE | {field: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert value not in response.text


@pytest.mark.parametrize("origin,accepted", [
    ("http://localhost:5173", True), ("http://127.0.0.1:5173", True), ("http://127.0.0.1:5174", False),
])
def test_cors_and_response_headers(anonymous_client, origin, accepted):
    response = anonymous_client.options("/devices/RTR-AUTH/status", headers={
        "Origin": origin, "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "Authorization, Content-Type",
    })
    assert response.status_code == (200 if accepted else 400)
    assert response.headers.get("Access-Control-Allow-Origin") == (origin if accepted else None)
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


@pytest.mark.parametrize("username,role", [("admin", "viewer"), ("other", "invalid")])
def test_user_constraints(anonymous_client, users, test_password_hash, username, role):
    with pytest.raises(IntegrityError), database.session_scope(write=True) as session:
        session.add(UserRow(username=username, role=role, hashed_password=test_password_hash))


def test_create_schema_adds_users_without_replacing_existing_tables(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'existing.db'}")
    monkeypatch.setattr(models, "engine", engine)
    try:
        with engine.begin() as connection:
            DeviceRow.__table__.create(connection)
            AlertRow.__table__.create(connection)
            connection.execute(DeviceRow.__table__.insert(), DEVICE | {"status": "offline"})
            connection.execute(AlertRow.__table__.insert(), {
                "device_id": DEVICE["device_id"], "message": "Previous alert",
                "timestamp": datetime(2026, 1, 1),
            })
        models.create_schema()
        with engine.connect() as connection:
            assert connection.execute(select(UserRow)).all() == []
            assert connection.execute(select(DeviceRow.name, DeviceRow.status)).one() == ("Lab Router", "offline")
            assert connection.execute(select(AlertRow.message)).scalar_one() == "Previous alert"
    finally:
        engine.dispose()


def test_seed_users_is_idempotent(anonymous_client, monkeypatch):
    first_password = token_urlsafe(24)
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", first_password)
    monkeypatch.setenv("DEMO_VIEWER_PASSWORD", token_urlsafe(24))
    with database.session_scope(write=True) as session:
        assert seed_users(session) == (["admin", "viewer"], [])

    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", token_urlsafe(24))
    with database.session_scope(write=True) as session:
        assert seed_users(session) == ([], ["admin", "viewer"])
        rows = list(session.scalars(select(UserRow).order_by(UserRow.username)))
        admin, viewer = rows
        assert (admin.username, admin.role, admin.is_active) == ("admin", "admin", True)
        assert (viewer.username, viewer.role, viewer.is_active) == ("viewer", "viewer", True)
        assert admin.hashed_password.startswith("$argon2id$")
        assert verify_password(first_password, admin.hashed_password)


def test_seed_requires_both_passwords_before_adding_users(anonymous_client, monkeypatch):
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", token_urlsafe(24))
    monkeypatch.delenv("DEMO_VIEWER_PASSWORD", raising=False)
    with pytest.raises(ValueError, match="DEMO_VIEWER_PASSWORD"), database.session_scope(write=True) as session:
        seed_users(session)
    with database.session_scope() as session:
        assert session.scalars(select(UserRow)).all() == []
