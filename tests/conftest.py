import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database, models
from app.main import app
from app.security import create_access_token, hash_password


@pytest.fixture
def anonymous_client(tmp_path, monkeypatch):
    url = URL.create("sqlite", database=str(tmp_path / "netpulse-test.db"))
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


@pytest.fixture(scope="session")
def test_password_hash():
    return hash_password("test-only-password")


@pytest.fixture
def client(anonymous_client, test_password_hash):
    with database.session_scope(write=True) as session:
        admin = models.UserRow(username="test-admin", role="admin", hashed_password=test_password_hash)
        session.add(admin)
        session.flush()
        token = create_access_token(admin.id)
    anonymous_client.headers["Authorization"] = f"Bearer {token}"
    return anonymous_client
