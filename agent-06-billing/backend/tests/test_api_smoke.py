import pytest
from fastapi.testclient import TestClient

from app import pcr_source
from app.main import app

_BODY = {
    "status": "cleared",
    "nemsis_elements": {"eDisposition.18": "Emergent (Lights and Siren)"},
    "completeness": {"required_total": 10, "populated": 10, "missing": []},
}


def _agent02_answers(status_code: int, body: dict | None = None):
    async def fake(call_id: str):
        return status_code, body or {}

    return fake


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


def test_claim_for_unreachable_call_is_502_and_nothing_is_invented(client: TestClient):
    resp = client.post("/v1/claims/from-call/call_definitely_not_real")
    assert resp.status_code == 502


def test_claim_for_unknown_call_is_404(client: TestClient, monkeypatch):
    monkeypatch.setattr(pcr_source, "_request_agent02_pcr", _agent02_answers(404))
    assert client.post("/v1/claims/from-call/call_TYPO123").status_code == 404


def test_claim_for_open_call_is_409(client: TestClient, monkeypatch):
    monkeypatch.setattr(pcr_source, "_request_agent02_pcr", _agent02_answers(200, {**_BODY, "status": "open"}))
    assert client.post("/v1/claims/from-call/call_open01").status_code == 409


def test_same_call_returns_the_same_claim(client: TestClient, monkeypatch):
    monkeypatch.setattr(pcr_source, "_request_agent02_pcr", _agent02_answers(200, _BODY))
    first = client.post("/v1/claims/from-call/call_dup001").json()
    second = client.post("/v1/claims/from-call/call_dup001").json()
    assert first["claim_id"] == second["claim_id"]


def test_approved_claim_is_final_and_held_claim_can_be_approved(client: TestClient):
    claim_id = client.post("/v1/claims/from-call/new").json()["claim_id"]
    url = f"/v1/claims/{claim_id}/review"
    assert client.post(url, json={"action": "hold", "notes": "need PCS"}).status_code == 200
    assert client.post(url, json={"action": "approve"}).status_code == 200
    assert client.post(url, json={"action": "hold", "notes": "again"}).status_code == 409
    assert client.get(f"/v1/claims/{claim_id}").json()["status"] == "approved"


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
