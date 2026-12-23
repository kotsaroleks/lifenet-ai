import time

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


def test_start_run_and_get_status(client: TestClient):
    resp = client.post("/v1/runs/start", json={"scenario": "STEMI"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["run_id"].startswith("run_")

    status_resp = client.get(f"/v1/runs/{body['run_id']}")
    assert status_resp.status_code == 200
    assert status_resp.json()["scenario"] == "STEMI"


def test_get_run_not_found(client: TestClient):
    resp = client.get("/v1/runs/does-not-exist")
    assert resp.status_code == 404


def test_alert_not_found_before_generation(client: TestClient):
    resp = client.post("/v1/runs/start", json={"scenario": "Neither"})
    run_id = resp.json()["run_id"]
    alert_resp = client.get(f"/v1/alerts/{run_id}")
    assert alert_resp.status_code == 404


def test_run_stream_delivers_frames(client: TestClient):
    resp = client.post("/v1/runs/start", json={"scenario": "STEMI"})
    run_id = resp.json()["run_id"]
    with client.websocket_connect(f"/v1/runs/{run_id}/stream") as ws:
        message = ws.receive_json()
        assert message["run_id"] == run_id
        assert len(message["ecg_lead_ii_mv"]) == 100
        assert "heart_rate_bpm" in message["vitals"]


def test_dashboard_stream_receives_stemi_alert(client: TestClient):
    resp = client.post("/v1/runs/start", json={"scenario": "STEMI"})
    run_id = resp.json()["run_id"]
    with client.websocket_connect("/v1/dashboard/stream") as ws:
        found = False
        for _ in range(100):  # generous cap; each STEMI run fires well under 5s
            message = ws.receive_json()
            if message.get("run_id") == run_id:
                assert message["suspected_condition"] == "STEMI"
                found = True
                break
        assert found


def test_review_workflow_accept(client: TestClient):
    resp = client.post("/v1/runs/start", json={"scenario": "STEMI"})
    run_id = resp.json()["run_id"]

    alert = None
    for _ in range(50):
        alert_resp = client.get(f"/v1/alerts/{run_id}")
        if alert_resp.status_code == 200:
            alert = alert_resp.json()
            break
        time.sleep(0.2)
    assert alert is not None, "alert was never drafted"

    review_resp = client.post(
        f"/v1/alerts/{alert['alert_id']}/review",
        json={"action": "accept", "notes": "confirmed by reviewer"},
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["reviewer_status"] == "accepted"


def test_review_workflow_reject(client: TestClient):
    resp = client.post("/v1/runs/start", json={"scenario": "STEMI"})
    run_id = resp.json()["run_id"]

    alert = None
    for _ in range(50):
        alert_resp = client.get(f"/v1/alerts/{run_id}")
        if alert_resp.status_code == 200:
            alert = alert_resp.json()
            break
        time.sleep(0.2)
    assert alert is not None

    review_resp = client.post(f"/v1/alerts/{alert['alert_id']}/review", json={"action": "reject"})
    assert review_resp.status_code == 200
    assert review_resp.json()["reviewer_status"] == "rejected"


def test_review_unknown_alert_returns_404(client: TestClient):
    resp = client.post("/v1/alerts/al_doesnotexist/review", json={"action": "accept"})
    assert resp.status_code == 404
