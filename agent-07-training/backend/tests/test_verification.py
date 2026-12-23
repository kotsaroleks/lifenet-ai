"""Verification tests for docs/VERIFICATION_PLAN.md; names carry the requirement ID."""

import re
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
_OFFSET = re.compile(r"(Z|[+-]\d{2}:\d{2})$")


def _datetimes(value, path="$"):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _datetimes(item, f"{path}.{key}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _datetimes(item, f"{path}[{i}]")
    elif isinstance(value, str) and _DATETIME.match(value):
        yield path, value


def _assert_all_have_offset(*bodies):
    found = [pair for body in bodies for pair in _datetimes(body)]
    assert found, "no datetime in the responses, so nothing was verified"
    assert [pair for pair in found if not _OFFSET.search(pair[1])] == []


@pytest.mark.parametrize(
    "method, path, body, status",
    [
        ("GET", "/v1/scenarios/nope", None, 404),
        ("GET", "/v1/sessions/nope/feedback", None, 404),
        ("GET", "/v1/cohort/nope/summary", None, 404),
        ("POST", "/v1/scenarios/nope/sessions", {"trainee_id": "t"}, 404),
        ("POST", "/v1/sessions/nope/decide", {"decision_point": "dp1", "choice": "x"}, 404),
        ("POST", "/v1/scenarios/generate", {"case_type": "dental"}, 422),
    ],
)
def test_com_04_bad_input_is_rejected(client: TestClient, method, path, body, status):
    response = client.request(method, path, json=body)
    assert response.status_code == status
    assert "detail" in response.json()


def _new_session(client: TestClient, case_type: str = "cardiac"):
    scenario = client.post("/v1/scenarios/generate", json={"case_type": case_type}).json()
    session = client.post(f"/v1/scenarios/{scenario['scenario_id']}/sessions", json={"trainee_id": "verifier"}).json()
    return scenario, session["session_id"]


def _decide(client: TestClient, session_id: str, point: dict, index: int = 0):
    body = {"decision_point": point["point_id"], "choice": point["options"][index]}
    return client.post(f"/v1/sessions/{session_id}/decide", json=body)


def test_a07_fr_02_always_picking_the_last_option_does_not_pass(client: TestClient):
    correct = total = 0
    for case_type in ("cardiac", "trauma", "respiratory", "stroke"):
        for _ in range(5):
            scenario, session_id = _new_session(client, case_type)
            for point in scenario["decision_points"]:
                assert _decide(client, session_id, point, -1).status_code == 200
            results = client.get(f"/v1/sessions/{session_id}/feedback").json()
            correct += sum(1 for d in results["feedback"] if d["trainee_choice"] == d["recommended_choice"])
            total += len(results["feedback"])
    assert 0 < correct < total


def test_a07_fr_03_repeating_a_decision_is_a_conflict(client: TestClient):
    scenario, session_id = _new_session(client)
    first = scenario["decision_points"][0]
    assert _decide(client, session_id, first).status_code == 200
    assert _decide(client, session_id, first).status_code == 409


def test_a07_fr_03_simultaneous_submissions_record_one(client: TestClient):
    scenario, session_id = _new_session(client)
    first = scenario["decision_points"][0]
    with ThreadPoolExecutor(5) as pool:
        codes = sorted(pool.map(lambda _: _decide(client, session_id, first).status_code, range(5)))
    assert codes == [200, 409, 409, 409, 409]
