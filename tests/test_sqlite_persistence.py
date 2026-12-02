from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta

import pytest
from fastapi import Request
from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.models import AlertRow
from app.models import DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def unit_of_work(tmp_path, monkeypatch):
    url = URL.create("sqlite", database=str(tmp_path / "test.db"))
    engine = create_engine(url, connect_args={"check_same_thread": False})
    database.Base.metadata.create_all(engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    transaction = contextmanager(database.get_session)

    @contextmanager
    def start(method="GET"):
        with transaction(Request({"type": "http", "method": method})) as session:
            repository = SQLAlchemyDeviceRepository(session)
            yield session, repository, DeviceService(repository)

    try:
        yield start
    finally:
        engine.dispose()


@pytest.fixture
def router():
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_devices_and_summary_survive_separate_sessions(unit_of_work, router):
    switch = DeviceCreate(
        device_id="SW-102",
        name="Floor Switch",
        device_type="switch",
        ip_address="192.168.10.2",
    )
    with unit_of_work("POST") as (_, _, service):
        service.register(switch)
        service.register(router)

    with unit_of_work("PATCH") as (_, _, service):
        assert service.get(router.device_id).status == "online"
        service.update_status(router.device_id, StatusUpdate(status="offline"))

    with unit_of_work() as (_, _, service):
        assert [device.device_id for device in service.list()] == [
            switch.device_id,
            router.device_id,
        ]
        assert service.get(router.device_id).status == "offline"
        assert service.get_device_summary().model_dump() == {
            "total_devices": 2,
            "online_count": 1,
            "offline_count": 1,
            "device_types": ["router", "switch"],
        }


def test_duplicate_and_missing_errors_use_persisted_data(unit_of_work, router):
    with unit_of_work("POST") as (_, _, service):
        service.register(router)

    with pytest.raises(DeviceAlreadyExistsError), unit_of_work("POST") as (_, _, service):
        service.register(router)

    with pytest.raises(DeviceNotFoundError), unit_of_work() as (_, _, service):
        service.get("MISSING")

    with pytest.raises(DeviceNotFoundError), unit_of_work("PATCH") as (_, _, service):
        service.update_status("MISSING", StatusUpdate(status="offline"))

    with unit_of_work() as (_, repository, service):
        assert len(service.list()) == 1
        assert repository.list_alerts() == []


def test_offline_alert_persists_and_does_not_duplicate(unit_of_work, router):
    with unit_of_work("POST") as (_, _, service):
        service.register(router)

    for _ in range(2):
        with unit_of_work("PATCH") as (_, _, service):
            service.update_status(router.device_id, StatusUpdate(status="offline"))

    with unit_of_work() as (_, repository, service):
        assert service.get(router.device_id).status == "offline"
        (alert,) = repository.list_alerts()
        assert alert.device_id == router.device_id
        assert alert.timestamp.utcoffset() == timedelta(0)


def test_rollback_reverts_a_flushed_status_and_alert(unit_of_work, router):
    with unit_of_work("POST") as (_, _, service):
        service.register(router)

    with pytest.raises(RuntimeError, match="rollback example"):
        with unit_of_work("PATCH") as (session, repository, service):
            service.update_status(router.device_id, StatusUpdate(status="offline"))
            session.flush()
            assert service.get(router.device_id).status == "offline"
            assert len(repository.list_alerts()) == 1
            raise RuntimeError("rollback example")

    with unit_of_work() as (_, repository, service):
        assert service.get(router.device_id).status == "online"
        assert repository.list_alerts() == []


def test_failed_commit_rolls_back_status_and_alert(unit_of_work, router):
    def fail_commit(_session):
        raise RuntimeError("commit example")

    with unit_of_work("POST") as (_, _, service):
        service.register(router)

    with pytest.raises(RuntimeError, match="commit example"):
        with unit_of_work("PATCH") as (session, _, service):
            service.update_status(router.device_id, StatusUpdate(status="offline"))
            session.flush()
            assert session.get(AlertRow, 1) is not None
            event.listen(session, "before_commit", fail_commit, once=True)

    with unit_of_work() as (_, repository, service):
        assert service.get(router.device_id).status == "online"
        assert repository.list_alerts() == []


def test_concurrent_offline_updates_create_only_one_alert(unit_of_work, router):
    with unit_of_work("POST") as (_, _, service):
        service.register(router)

    def go_offline():
        with unit_of_work("PATCH") as (_, _, service):
            return service.update_status(router.device_id, StatusUpdate(status="offline"))

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(go_offline)
        second = pool.submit(go_offline)
        assert first.result().status == second.result().status == "offline"

    with unit_of_work() as (_, repository, _):
        assert len(repository.list_alerts()) == 1
