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


def test_generate_scenario_never_leaks_recommended_choice(client: TestClient):
    resp = client.post("/v1/scenarios/generate", json={"case_type": "cardiac"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_type"] == "cardiac"
    assert len(body["decision_points"]) == 3
    for dp in body["decision_points"]:
        assert "recommended_choice" not in dp
        assert "note" not in dp


def test_get_scenario_round_trip(client: TestClient):
    created = client.post("/v1/scenarios/generate", json={"case_type": "trauma"}).json()
    resp = client.get(f"/v1/scenarios/{created['scenario_id']}")
    assert resp.status_code == 200
    assert resp.json()["scenario_id"] == created["scenario_id"]


def test_get_scenario_unknown_404(client: TestClient):
    resp = client.get("/v1/scenarios/scn_doesnotexist")
    assert resp.status_code == 404


def test_full_session_flow_cardiac(client: TestClient):
    scenario = client.post("/v1/scenarios/generate", json={"case_type": "cardiac"}).json()
    session = client.post(
        f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": "trainee_smoke_01"}
    ).json()
    assert session["status"] == "in_progress"
    assert session["next_decision_point"]["point_id"] == "dp_1"

    session = client.post(
        f"/v1/sessions/{session['session_id']}/decide",
        json={"decision_point": "dp_1", "choice": "12-lead ECG first"},
    ).json()
    assert session["current_index"] == 1

    session = client.post(
        f"/v1/sessions/{session['session_id']}/decide",
        json={"decision_point": "dp_2", "choice": "Aspirin per protocol"},
    ).json()

    session = client.post(
        f"/v1/sessions/{session['session_id']}/decide",
        json={"decision_point": "dp_3", "choice": "PCI-capable facility, notify en route"},
    ).json()
    assert session["status"] == "completed"
    assert session["score_pct"] == 100.0

    feedback = client.get(f"/v1/sessions/{session['session_id']}/feedback").json()
    assert feedback["score_pct"] == 100.0
    assert len(feedback["feedback"]) == 3
    assert "National EMS Education Standards" in feedback["feedback"][0]["citation"]


def test_decide_out_of_order_returns_400(client: TestClient):
    scenario = client.post("/v1/scenarios/generate", json={"case_type": "respiratory"}).json()
    session = client.post(
        f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": "trainee_smoke_02"}
    ).json()
    resp = client.post(
        f"/v1/sessions/{session['session_id']}/decide",
        json={"decision_point": "dp_2", "choice": "Continue nebulizer only"},
    )
    assert resp.status_code == 400


def test_decide_invalid_choice_returns_400(client: TestClient):
    scenario = client.post("/v1/scenarios/generate", json={"case_type": "stroke"}).json()
    session = client.post(
        f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": "trainee_smoke_03"}
    ).json()
    resp = client.post(
        f"/v1/sessions/{session['session_id']}/decide",
        json={"decision_point": "dp_1", "choice": "not a real option"},
    )
    assert resp.status_code == 400


def test_feedback_before_completion_returns_409(client: TestClient):
    scenario = client.post("/v1/scenarios/generate", json={"case_type": "trauma"}).json()
    session = client.post(
        f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": "trainee_smoke_04"}
    ).json()
    resp = client.get(f"/v1/sessions/{session['session_id']}/feedback")
    assert resp.status_code == 409


def test_decide_after_completion_returns_409(client: TestClient):
    scenario = client.post("/v1/scenarios/generate", json={"case_type": "cardiac"}).json()
    session = client.post(
        f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": "trainee_smoke_05"}
    ).json()
    for point_id, choice in [
        ("dp_1", "12-lead ECG first"),
        ("dp_2", "Aspirin per protocol"),
        ("dp_3", "PCI-capable facility, notify en route"),
    ]:
        session = client.post(
            f"/v1/sessions/{session['session_id']}/decide", json={"decision_point": point_id, "choice": choice}
        ).json()
    resp = client.post(
        f"/v1/sessions/{session['session_id']}/decide",
        json={"decision_point": "dp_1", "choice": "12-lead ECG first"},
    )
    assert resp.status_code == 409


def test_start_session_unknown_scenario_404(client: TestClient):
    resp = client.post("/v1/scenarios/scn_doesnotexist/sessions", json={"trainee_id": "trainee_x"})
    assert resp.status_code == 404


def test_cohort_summary_known_cohort(client: TestClient):
    resp = client.get(f"/v1/cohort/{settings.demo_cohort_id}/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["cohort_id"] == settings.demo_cohort_id
    assert len(body["weak_spot_heatmap"]) == len(settings.demo_cohort_trainee_ids)


def test_cohort_summary_unknown_cohort_404(client: TestClient):
    resp = client.get("/v1/cohort/cohort_bogus/summary")
    assert resp.status_code == 404


def test_personalization_shifts_generated_mix_for_weak_trainee(client: TestClient):
    trainee_id = "trainee_smoke_personalization"
    # Run one respiratory session and answer all wrong to make Respiratory
    # this trainee's clear weakest competency area.
    scenario = client.post("/v1/scenarios/generate", json={"case_type": "respiratory"}).json()
    session = client.post(
        f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": trainee_id}
    ).json()
    wrong_choices = {
        "dp_1": "Nasal cannula at 2L only",
        "dp_2": "Continue nebulizer only",
        "dp_3": "Transport without further reassessment",
    }
    for dp in scenario["decision_points"]:
        session = client.post(
            f"/v1/sessions/{session['session_id']}/decide",
            json={"decision_point": dp["point_id"], "choice": wrong_choices[dp["point_id"]]},
        ).json()
    assert session["weakest_competency_area"] == "Medicine: Respiratory"

    generated_types = [
        client.post("/v1/scenarios/generate", json={"case_type": "random", "trainee_id": trainee_id}).json()[
            "case_type"
        ]
        for _ in range(100)
    ]
    respiratory_share = generated_types.count("respiratory") / len(generated_types)
    assert respiratory_share > 0.20


def test_always_picking_the_first_option_does_not_pass(client: TestClient):
    scores = []
    for i in range(12):
        scenario = client.post("/v1/scenarios/generate", json={"case_type": "cardiac"}).json()
        state = client.post(
            f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": f"clicker_{i}"}
        ).json()
        while state["status"] == "in_progress":
            point = state["next_decision_point"]
            state = client.post(
                f"/v1/sessions/{state['session_id']}/decide",
                json={"decision_point": point["point_id"], "choice": point["options"][0]},
            ).json()
        scores.append(state["score_pct"])
    assert sum(scores) / len(scores) < 75
