import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client: TestClient):
    resp = client.get("/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_telemetry_stream_delivers_flow_messages(client: TestClient):
    with client.websocket_connect("/v1/telemetry/stream") as ws:
        message = ws.receive_json()
        assert message["type"] in ("flow", "incident")
        if message["type"] == "flow":
            data = message["data"]
            assert "flow_id" in data
            assert "anomaly_score" in data
            assert 0.0 <= data["anomaly_score"] <= 1.0
            assert data["dst_endpoint"] == "server.lifenet-demo.local"


def test_incidents_list_initially_reachable(client: TestClient):
    resp = client.get("/v1/incidents")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_incident_unknown_404(client: TestClient):
    resp = client.get("/v1/incidents/inc_doesnotexist")
    assert resp.status_code == 404


def test_ack_unknown_incident_404(client: TestClient):
    resp = client.post("/v1/incidents/inc_doesnotexist/ack")
    assert resp.status_code == 404


def test_inject_attack_invalid_category_422(client: TestClient):
    resp = client.post("/v1/simulator/inject-attack", json={"category": "infiltration"})
    assert resp.status_code == 422


def test_inject_attack_valid_category_accepted(client: TestClient):
    resp = client.post("/v1/simulator/inject-attack", json={"category": "dos"})
    assert resp.status_code == 202
    assert resp.json()["category"] == "dos"


def test_injected_attack_eventually_escalates_to_a_real_incident(client: TestClient):
    resp = client.post("/v1/simulator/inject-attack", json={"category": "dos"})
    assert resp.status_code == 202

    incident_id = None
    with client.websocket_connect("/v1/telemetry/stream") as ws:
        for _ in range(400):  # generous cap: burst runs ~18 ticks * 0.25s + margin
            message = ws.receive_json()
            if message["type"] == "incident":
                incident_id = message["data"]["incident_id"]
                break

    assert incident_id is not None, "expected an escalated incident from the injected DoS burst"

    detail = client.get(f"/v1/incidents/{incident_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["status"] == "open"
    assert body["evidence"]["anomalous_flows"] > 0
    assert len(body["audit_trail"]) >= 2

    acked = client.post(f"/v1/incidents/{incident_id}/ack")
    assert acked.status_code == 200
    assert acked.json()["status"] == "acknowledged"
