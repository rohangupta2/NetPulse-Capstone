import pytest

from scripts.seed_devices import DEMO_ROWS, seed_devices


ORIGINAL = {
    "device_id": "392b734e-d0d8-45b3-9847-cc055e2b1b88",
    "name": "Existing main router",
    "device_type": "router",
    "ip_address": "192.168.10.1",
    "status": "online",
}


@pytest.fixture
def populated(client):
    assert client.post("/devices", json=ORIGINAL).status_code == 201
    assert seed_devices() == (15, 0)
    return client


def test_seed_is_repeatable_and_preserves_original_record(populated):
    all_before = populated.get("/devices").json()
    assert seed_devices() == (0, 15)
    assert populated.get("/devices").json() == all_before
    assert len(all_before) == 16
    assert populated.get(f"/devices/{ORIGINAL['device_id']}").json() == ORIGINAL
    seeded_rows = {
        (d["name"], d["device_type"], d["ip_address"], d["status"])
        for d in all_before if d != ORIGINAL
    }
    assert seeded_rows == set(DEMO_ROWS)
    assert populated.get("/alerts").json() == []


def test_seed_handles_id_collisions_without_overwriting_devices(client):
    original = ORIGINAL | {"device_id": "DEMO-192-168-60-11"}
    assert client.post("/devices", json=original).status_code == 201
    assert seed_devices() == (15, 0)
    assert client.get("/devices/DEMO-192-168-60-11").json() == original
    assert client.get("/devices/DEMO-192-168-60-11-2").json()["name"] == "Cisco-Core-Router-01"
    assert seed_devices() == (0, 15)


def test_seed_skips_an_existing_demo_ip_and_preserves_its_fields(client):
    existing = ORIGINAL | {"ip_address": DEMO_ROWS[0][2], "status": "offline"}
    assert client.post("/devices", json=existing).status_code == 201
    assert seed_devices() == (14, 1)
    assert client.get(f"/devices/{existing['device_id']}").json() == existing
    assert seed_devices() == (0, 15)


def test_list_combines_filters_and_preserves_request_ids(populated):
    response = populated.get(
        "/devices", params={"status": "offline", "device_type": "router", "search": " rOuTeR "},
        headers={"X-Request-ID": "hands-on-5-filter"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "hands-on-5-filter"
    assert {device["name"] for device in response.json()} == {"Branch-Router-02", "Lab-Router-05"}
    cisco = populated.get("/devices", params={"search": "Cisco"}).json()
    assert {device["name"] for device in cisco} == {"Cisco-Core-Router-01", "Cisco-Edge-Switch-01"}


def test_list_sorts_before_pagination_and_uses_default_size_for_offset(populated):
    all_rows = populated.get("/devices").json()
    assert len(all_rows) == 16
    ids = [device["device_id"] for device in all_rows]
    assert ids == sorted(ids)
    assert populated.get("/devices?offset=0").json() == all_rows[:10]
    assert populated.get("/devices?offset=5").json() == all_rows[5:15]
    assert populated.get("/devices?limit=5&offset=5").json() == all_rows[5:10]
    assert populated.get("/devices?limit=3").json() == all_rows[:3]
    assert populated.get("/devices?offset=999").json() == []


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_list_rejects_invalid_pagination_values(client, query):
    response = client.get(f"/devices?{query}")
    assert response.status_code == 422
    assert response.headers["X-Request-ID"]
