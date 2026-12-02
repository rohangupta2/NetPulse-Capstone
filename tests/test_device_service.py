from datetime import timedelta

import pytest

from app.models import DeviceCreate, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def repository():
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository):
    return DeviceService(repository)


@pytest.fixture
def device():
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_register_device(service, device):
    registered = service.register(device)

    assert registered.model_dump() == device.model_dump()
    assert registered.status == "online"
    assert service.get(device.device_id) == registered
    assert service.list() == [registered]


def test_duplicate_device_id_is_rejected(service, device):
    registered = service.register(device)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device.model_copy(update={"name": "Duplicate Router"}))

    assert service.list() == [registered]


def test_get_missing_device(service):
    with pytest.raises(DeviceNotFoundError):
        service.get("MISSING")


def test_update_missing_device(service, repository):
    with pytest.raises(DeviceNotFoundError):
        service.update_status("MISSING", StatusUpdate(status="offline"))

    assert repository.list_alerts() == []


def test_registering_offline_device_creates_no_alert(service, repository, device):
    registered = service.register(device.model_copy(update={"status": "offline"}))

    assert registered.status == "offline"
    assert repository.list_alerts() == []


def test_device_going_offline_creates_one_alert(service, repository, device):
    service.register(device)

    updated = service.update_status(device.device_id, StatusUpdate(status="offline"))

    assert updated.status == "offline"
    (alert,) = repository.list_alerts()
    assert alert.device_id == device.device_id
    assert "offline" in alert.message
    assert alert.timestamp.utcoffset() == timedelta(0)


def test_repeating_offline_status_does_not_duplicate_alert(service, repository, device):
    service.register(device)
    update = StatusUpdate(status="offline")

    service.update_status(device.device_id, update)
    (first_alert,) = repository.list_alerts()
    service.update_status(device.device_id, update)

    assert repository.list_alerts() == [first_alert]


def test_empty_device_summary(service):
    assert service.get_device_summary().model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_device_summary_counts_statuses_and_sorts_unique_types(service, device):
    service.register(device.model_copy(update={"device_id": "SW-102", "device_type": "switch"}))
    service.register(device)
    service.register(device.model_copy(update={"device_id": "RTR-103"}))
    service.update_status(device.device_id, StatusUpdate(status="offline"))

    assert service.get_device_summary().model_dump() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }
