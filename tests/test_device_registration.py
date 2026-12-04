import pytest


DEVICE = {
    "device_id": "RTR-106",
    "name": "Chennai-Edge-Router",
    "device_type": "router",
    "ip_address": "192.168.80.10",
}


def test_register_device_with_dashboard_fields(client):
    response = client.post("/devices", json=DEVICE, headers={"X-Request-ID": "h6-register"})
    assert response.status_code == 201
    assert response.headers["X-Request-ID"] == "h6-register"
    registered = DEVICE | {"status": "online"}
    assert response.json() == registered
    assert client.get("/devices/RTR-106").json() == registered
    assert client.get("/devices?search=Chennai&status=online&device_type=router").json() == [
        registered,
    ]
    assert client.get("/devices?search=Chennai&status=offline").json() == []
    assert client.get("/devices/summary").json()["total_devices"] == 1

    duplicate = client.post("/devices", json=DEVICE | {"name": "Duplicate"})
    assert duplicate.status_code == 409
    assert duplicate.json() == {"detail": "Device 'RTR-106' is already registered"}
    assert client.get("/devices").json() == [registered]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("device_id", ""),
        ("name", " \t "),
        ("device_type", "firewall"),
        ("ip_address", "192.168.80.256"),
        ("ip_address", "2001:db8::1"),
    ],
)
def test_invalid_registration_returns_field_error_without_saving(client, field, value):
    response = client.post("/devices", json=DEVICE | {field: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert response.headers["X-Request-ID"]
    assert client.get("/devices").json() == []
