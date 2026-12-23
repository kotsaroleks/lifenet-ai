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


def test_fee_schedule_known_code(client: TestClient):
    resp = client.get("/v1/fee-schedule/A0427")
    assert resp.status_code == 200
    body = resp.json()
    assert body["allowed_amount_usd"] == 576.18
    assert body["fee_schedule_year"] == 2026


def test_fee_schedule_unknown_code_404(client: TestClient):
    resp = client.get("/v1/fee-schedule/A9999")
    assert resp.status_code == 404


def test_claim_from_call_new_generates_synthetic_priced_claim(client: TestClient):
    resp = client.post("/v1/claims/from-call/new")
    assert resp.status_code == 200
    body = resp.json()
    assert body["pcr_source"] == "synthetic"
    assert body["call_id"].startswith("bill_synth_")
    assert len(body["line_items"]) == 2
    assert body["total_allowed_usd"] > 0
    # mileage-estimate disclosure always fires in this PoC
    assert any(f["carc_category"].startswith("CARC 151") for f in body["denial_risk_flags"])
    assert body["status"] == "ready_for_review"


def test_claim_from_call_bogus_id_falls_back_to_synthetic(client: TestClient):
    # Agent 02 isn't running in this test environment -- any explicit call_id
    # must gracefully fall back, never error.
    resp = client.post("/v1/claims/from-call/call_definitely_not_real")
    assert resp.status_code == 200
    body = resp.json()
    assert body["pcr_source"] == "synthetic"
    assert body["requested_call_id"] == "call_definitely_not_real"


def test_get_claim_round_trip(client: TestClient):
    created = client.post("/v1/claims/from-call/new").json()
    resp = client.get(f"/v1/claims/{created['claim_id']}")
    assert resp.status_code == 200
    assert resp.json()["claim_id"] == created["claim_id"]


def test_get_claim_unknown_404(client: TestClient):
    resp = client.get("/v1/claims/claim_doesnotexist")
    assert resp.status_code == 404


def test_review_approve_flow(client: TestClient):
    created = client.post("/v1/claims/from-call/new").json()
    resp = client.post(f"/v1/claims/{created['claim_id']}/review", json={"action": "approve"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"


def test_review_hold_flow_with_notes(client: TestClient):
    created = client.post("/v1/claims/from-call/new").json()
    resp = client.post(
        f"/v1/claims/{created['claim_id']}/review", json={"action": "hold", "notes": "need physician cert"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "needs_documentation"
    assert body["review_notes"] == "need physician cert"


def test_review_unknown_claim_404(client: TestClient):
    resp = client.post("/v1/claims/claim_doesnotexist/review", json={"action": "approve"})
    assert resp.status_code == 404
