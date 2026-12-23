import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client: TestClient):
    resp = client.get("/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_fleet_list_has_expected_device_count(client: TestClient):
    resp = client.get("/v1/fleet")
    assert resp.status_code == 200
    devices = resp.json()
    assert len(devices) == settings.fleet_size
    for d in devices:
        assert d["status"] in ("green", "amber", "red")


def test_device_detail_for_known_device(client: TestClient):
    devices = client.get("/v1/fleet").json()
    device_id = devices[0]["device_id"]

    resp = client.get(f"/v1/fleet/{device_id}")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["device_id"] == device_id
    assert detail["source_trajectory"] in settings.battery_ids
    assert len(detail["projected_trend"]) > 0


def test_device_detail_unknown_returns_404(client: TestClient):
    resp = client.get("/v1/fleet/LP-9999")
    assert resp.status_code == 404


def test_simulator_tick_advances_fleet(client: TestClient):
    before = {d["device_id"]: d["cycle_count"] for d in client.get("/v1/fleet").json()}

    resp = client.post("/v1/simulator/tick")
    assert resp.status_code == 200
    body = resp.json()
    assert body["devices_updated"] == settings.fleet_size
    assert set(body["status_counts"].keys()) == {"green", "amber", "red"}

    after = {d["device_id"]: d["cycle_count"] for d in client.get("/v1/fleet").json()}
    for device_id, before_cycle in before.items():
        assert after[device_id] > before_cycle


def test_tick_number_increments_across_calls(client: TestClient):
    first = client.post("/v1/simulator/tick").json()["tick_number"]
    second = client.post("/v1/simulator/tick").json()["tick_number"]
    assert second == first + 1


def test_many_ticks_eventually_produce_tickets_and_ack_works(client: TestClient):
    new_tickets = []
    for _ in range(60):
        result = client.post("/v1/simulator/tick").json()
        new_tickets.extend(result["new_tickets"])
    assert len(new_tickets) >= 1, "expected at least one ticket after 60 ticks"

    all_open = client.get("/v1/tickets", params={"status": "open"}).json()
    assert len(all_open) >= 1

    ticket_id = all_open[0]["ticket_id"]
    ack_resp = client.post(f"/v1/tickets/{ticket_id}/ack")
    assert ack_resp.status_code == 200
    assert ack_resp.json()["status"] == "acknowledged"

    all_acked = client.get("/v1/tickets", params={"status": "acknowledged"}).json()
    assert any(t["ticket_id"] == ticket_id for t in all_acked)


def test_ack_unknown_ticket_returns_404(client: TestClient):
    resp = client.post("/v1/tickets/svc_doesnotexist/ack")
    assert resp.status_code == 404
