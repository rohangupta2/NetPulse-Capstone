import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database, models
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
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
