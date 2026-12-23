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


def test_generate_batch(client: TestClient):
    resp = client.post("/v1/cases/generate", json={"batch_size": 200})
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_count"] == 200
    assert 0 < body["flags_created"] < 200 * 5
    assert body["batch_id"].startswith("batch_")


def test_flags_pending_nonzero_and_bounded(client: TestClient):
    resp = client.get("/v1/flags", params={"status": "pending"})
    assert resp.status_code == 200
    flags = resp.json()
    assert len(flags) > 0
    assert all(f["review_status"] == "pending" for f in flags)


def test_case_scoring_shows_applicable_and_na_measures(client: TestClient):
    flags = client.get("/v1/flags").json()
    stemi_flag = next((f for f in flags if f["measure_id"] in ("fmc_to_ecg_10min", "aspirin_stemi")), None)
    assert stemi_flag is not None, "expected at least one STEMI-measure flag in a 200-case batch"

    resp = client.get(f"/v1/cases/{stemi_flag['case_id']}/scoring")
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_id"] == stemi_flag["case_id"]
    assert len(body["measures"]) == 5

    applicable = {m["measure_id"]: m for m in body["measures"] if m["applicable"]}
    not_applicable = {m["measure_id"]: m for m in body["measures"] if not m["applicable"]}
    assert set(applicable.keys()) == {"fmc_to_ecg_10min", "aspirin_stemi"}
    assert set(not_applicable.keys()) == {
        "stroke_on_scene_15min", "stroke_prehospital_notification", "arrest_call_to_compressions_150s",
    }
    for m in not_applicable.values():
        assert m["result"] is None


def test_case_scoring_unknown_case_404(client: TestClient):
    resp = client.get("/v1/cases/cq_synth_doesnotexist/scoring")
    assert resp.status_code == 404


def test_review_flag_transitions_and_disappears_from_pending(client: TestClient):
    pending = client.get("/v1/flags", params={"status": "pending"}).json()
    flag_id = pending[0]["flag_id"]

    resp = client.post(f"/v1/flags/{flag_id}/review", json={"status": "justified", "notes": "reviewed by test"})
    assert resp.status_code == 200
    assert resp.json()["review_status"] == "justified"

    still_pending = client.get("/v1/flags", params={"status": "pending"}).json()
    assert flag_id not in [f["flag_id"] for f in still_pending]

    justified = client.get("/v1/flags", params={"status": "justified"}).json()
    assert flag_id in [f["flag_id"] for f in justified]


def test_review_unknown_flag_404(client: TestClient):
    resp = client.post("/v1/flags/flag_doesnotexist/review", json={"status": "justified"})
    assert resp.status_code == 404


def test_cqi_report_json_has_believable_pass_rates_and_real_benchmarks(client: TestClient):
    resp = client.get("/v1/reports/cqi", params={"period": "latest"})
    assert resp.status_code == 200
    report = resp.json()

    assert report["case_count"] == 200
    # This endpoint calls generate_batch() unseeded (true randomness per demo
    # batch, unlike the seeded large-N statistical checks in
    # test_case_generator.py) -- a 200-case sample can land a low-frequency
    # measure's pass rate outside the configured target band by chance, so
    # this is a loose plausibility check, not a precise distribution test.
    for measure_id, pass_rate in report["pass_rate_by_measure"].items():
        assert 0.55 <= pass_rate <= 1.0, f"{measure_id} pass_rate={pass_rate} outside plausible range"

    benchmark = report["benchmark_context"]
    assert benchmark["bystander_cpr_rate_all_ohca"] == 0.417
    assert "not a like-for-like" in benchmark["note"]


def test_cqi_report_pdf_export_returns_valid_pdf(client: TestClient):
    resp = client.get("/v1/reports/cqi", params={"period": "latest", "format": "pdf"})
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content[:5] == b"%PDF-"
    assert len(resp.content) > 500


@pytest.mark.parametrize("fmt", ["json", "pdf"])
def test_cqi_report_unknown_period_404(client: TestClient, fmt: str):
    period = '<a rel="attachment" href="file:///etc/passwd">x</a>'
    resp = client.get("/v1/reports/cqi", params={"period": period, "format": fmt})
    assert resp.status_code == 404


def test_cqi_report_existing_batch_id_is_accepted(client: TestClient):
    batch_id = client.get("/v1/reports/cqi").json()["batch_id"]
    resp = client.get("/v1/reports/cqi", params={"period": batch_id})
    assert resp.status_code == 200
    assert resp.json()["batch_id"] == batch_id


@pytest.mark.parametrize("batch_size", [-5, 0, 100_000])
def test_batch_size_is_bounded(client: TestClient, batch_size: int):
    assert client.post("/v1/cases/generate", json={"batch_size": batch_size}).status_code == 422


def _stemi(case_id: str, **times) -> dict:
    return {"case_id": case_id, "chief_complaint": "Chest Pain", "impression": "STEMI", "times": times}


def test_import_rejects_bad_time_and_duplicate_ids(client: TestClient):
    bad = client.post("/v1/cases/import", json={"cases": [_stemi("imp_bad", patient_contact="yesterday")]})
    assert bad.status_code == 422

    twice = client.post("/v1/cases/import", json={"cases": [_stemi("imp_twice"), _stemi("imp_twice")]})
    assert twice.status_code == 409

    assert client.post("/v1/cases/import", json={"cases": [_stemi("imp_once")]}).status_code == 200
    assert client.post("/v1/cases/import", json={"cases": [_stemi("imp_once")]}).status_code == 409


def test_negative_interval_does_not_pass(client: TestClient):
    case = _stemi("imp_negative", patient_contact="2026-01-01T09:10:00Z", ecg_acquired="2026-01-01T09:00:00")
    assert client.post("/v1/cases/import", json={"cases": [case]}).status_code == 200
    measures = client.get("/v1/cases/imp_negative/scoring").json()["measures"]
    result = next(m for m in measures if m["measure_id"] == "fmc_to_ecg_10min")
    assert result["result"] == "FAIL"


def test_every_flag_review_is_kept(client: TestClient):
    client.post("/v1/cases/generate", json={"batch_size": 100})
    flag_id = client.get("/v1/flags", params={"status": "pending"}).json()[0]["flag_id"]
    client.post(f"/v1/flags/{flag_id}/review", json={"status": "justified"})
    client.post(f"/v1/flags/{flag_id}/review", json={"status": "deviation_confirmed", "notes": "second look"})
    history = client.get(f"/v1/flags/{flag_id}/reviews").json()
    assert [h["status"] for h in history] == ["justified", "deviation_confirmed"]
