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


def test_start_call_chest_pain(client: TestClient):
    resp = client.post("/v1/calls/start", json={"scenario_template": "chest_pain"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["call_id"].startswith("call_")
    assert "chest pain" in body["transcript"]
    assert len(body["spans"]) > 0


def test_start_call_rejects_invalid_scenario_enum(client: TestClient):
    resp = client.post("/v1/calls/start", json={"scenario_template": "not_a_real_scenario"})
    assert resp.status_code == 422  # rejected by the schema's Literal type before reaching call_manager


def test_start_call_unknown_patient_ref(client: TestClient):
    resp = client.post(
        "/v1/calls/start", json={"scenario_template": "chest_pain", "patient_ref": "not_a_real_patient"}
    )
    assert resp.status_code == 400


def test_get_pcr_draft_shows_expected_gaps(client: TestClient):
    start = client.post("/v1/calls/start", json={"scenario_template": "chest_pain"}).json()
    draft = client.get(f"/v1/calls/{start['call_id']}/pcr-draft").json()

    assert draft["nemsis_elements"]["eSituation.09"] == "Chest Pain"
    assert draft["completeness"]["populated"] < draft["completeness"]["required_total"]
    missing_ids = [m.split(" ")[0] for m in draft["completeness"]["missing"]]
    assert "eScene.11" in missing_ids
    assert "eCrew.01" in missing_ids
    assert draft["vitals_source"] in ("live", "reference_only")


def test_clear_blocked_while_incomplete(client: TestClient):
    start = client.post("/v1/calls/start", json={"scenario_template": "chest_pain"}).json()
    resp = client.post(f"/v1/calls/{start['call_id']}/clear")
    assert resp.status_code == 409
    assert "missing" in resp.json()["detail"]


def _value_for(draft: dict, element_id: str):
    datatype = next(m["datatype"] for m in draft["nemsis_element_meta"] if m["element_id"] == element_id)
    return 1 if datatype == "number" else "documented"


def _fill_all_missing_and_clear(client: TestClient, scenario_template: str):
    start = client.post("/v1/calls/start", json={"scenario_template": scenario_template}).json()
    call_id = start["call_id"]
    draft = client.get(f"/v1/calls/{call_id}/pcr-draft").json()

    for missing_entry in draft["completeness"]["missing"]:
        element_id = missing_entry.split(" ")[0]
        edit_resp = client.post(
            f"/v1/calls/{call_id}/pcr-draft/field", json={"element_id": element_id, "value": _value_for(draft, element_id)}
        )
        assert edit_resp.status_code == 200

    final_draft = client.get(f"/v1/calls/{call_id}/pcr-draft").json()
    assert final_draft["completeness"]["populated"] == final_draft["completeness"]["required_total"]
    assert final_draft["completeness"]["missing"] == []

    clear_resp = client.post(f"/v1/calls/{call_id}/clear")
    assert clear_resp.status_code == 200
    assert clear_resp.json()["status"] == "cleared"


def test_edit_fields_then_clear_succeeds_chest_pain(client: TestClient):
    _fill_all_missing_and_clear(client, "chest_pain")


def test_edit_fields_then_clear_succeeds_stroke(client: TestClient):
    _fill_all_missing_and_clear(client, "stroke")


def test_submit_transcript_endpoint_redrafts(client: TestClient):
    start = client.post("/v1/calls/start", json={"scenario_template": "fall"}).json()
    call_id = start["call_id"]

    new_transcript = (
        "Unit 17 responding to 81-year-old female, ground-level fall at home, chief complaint hip pain "
        "and inability to bear weight. Administered 4mg morphine IV at 10:15. GCS 15 (E4V5M6), skin warm "
        "and dry. Transporting priority 2 to St. Vincent ED."
    )
    resp = client.post(f"/v1/calls/{call_id}/transcript", json={"transcript": new_transcript})
    assert resp.status_code == 200
    body = resp.json()
    assert body["transcript"] == new_transcript
    assert body["nemsis_elements"]["eMedications.03"] == "morphine"


def test_unknown_call_id_returns_404_everywhere(client: TestClient):
    fake_id = "call_doesnotexist"
    assert client.get(f"/v1/calls/{fake_id}/pcr-draft").status_code == 404
    assert client.post(f"/v1/calls/{fake_id}/transcript", json={"transcript": "x"}).status_code == 404
    assert client.post(f"/v1/calls/{fake_id}/pcr-draft/field", json={"element_id": "eScene.11", "value": "x"}).status_code == 404
    assert client.post(f"/v1/calls/{fake_id}/clear").status_code == 404


def _start(client: TestClient, scenario: str = "chest_pain") -> str:
    return client.post("/v1/calls/start", json={"scenario_template": scenario}).json()["call_id"]


def _edit(client: TestClient, call_id: str, element_id: str, value):
    return client.post(f"/v1/calls/{call_id}/pcr-draft/field", json={"element_id": element_id, "value": value})


def test_cleared_call_is_immutable(client: TestClient):
    _fill_all_missing_and_clear(client, "stroke")
    call_id = _start(client, "stroke")
    draft = client.get(f"/v1/calls/{call_id}/pcr-draft").json()
    for entry in draft["completeness"]["missing"]:
        element_id = entry.split(" ")[0]
        assert _edit(client, call_id, element_id, _value_for(draft, element_id)).status_code == 200
    assert client.post(f"/v1/calls/{call_id}/clear").status_code == 200
    before = client.get(f"/v1/calls/{call_id}/pcr-draft").json()

    assert _edit(client, call_id, "eScene.11", "elsewhere").status_code == 409
    resp = client.post(f"/v1/calls/{call_id}/transcript", json={"transcript": "the weather is nice today"})
    assert resp.status_code == 409
    assert client.get(f"/v1/calls/{call_id}/pcr-draft").json() == before


def test_edit_rejects_unknown_element_and_non_numeric_number(client: TestClient):
    call_id = _start(client)
    assert _edit(client, call_id, "eFake.99", "x").status_code == 422
    assert _edit(client, call_id, "eVitals.06", "high").status_code == 422
    resp = _edit(client, call_id, "eVitals.06", "132")
    assert resp.status_code == 200
    assert resp.json()["nemsis_elements"]["eVitals.06"] == 132


def test_free_text_produces_no_clinical_data(client: TestClient):
    call_id = _start(client)
    resp = client.post(f"/v1/calls/{call_id}/transcript", json={"transcript": "the weather is nice today"})
    body = resp.json()
    elements = body["nemsis_elements"]
    for element_id in (
        "eSituation.07", "eSituation.08", "eSituation.09", "eSituation.11", "eVitals.01", "eVitals.06",
        "eVitals.10", "eVitals.12", "eDisposition.01", "eDisposition.12", "eDisposition.18",
    ):
        assert elements[element_id] is None, element_id
    assert "None" not in body["narrative_draft"]
    assert "Transported" not in body["narrative_draft"]
