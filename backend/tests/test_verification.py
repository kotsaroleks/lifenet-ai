"""Verification tests for docs/VERIFICATION_PLAN.md; names carry the requirement ID."""

import re
import time

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.triage_engine import classify, detect_beats, extract_features
from tests.test_triage_engine import _no_stroke_context, _positive_stroke_context, _simulate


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
        ("GET", "/v1/runs/nope", None, 404),
        ("GET", "/v1/alerts/nope", None, 404),
        ("GET", "/v1/alerts/nope/reviews", None, 404),
        ("POST", "/v1/alerts/nope/review", {"action": "accept"}, 404),
        ("POST", "/v1/alerts/nope/review", {"action": "shrug"}, 422),
        ("POST", "/v1/runs/start", {"scenario": "Flu"}, 422),
    ],
)
def test_com_04_bad_input_is_rejected(client: TestClient, method, path, body, status):
    response = client.request(method, path, json=body)
    assert response.status_code == status
    assert "detail" in response.json()


def test_com_03_api_times_carry_an_offset(client: TestClient):
    run_id = client.post("/v1/runs/start", json={"scenario": "STEMI"}).json()["run_id"]
    deadline = time.time() + 15
    while (alert := client.get(f"/v1/alerts/{run_id}")).status_code != 200:
        assert time.time() < deadline, "no alert drafted"
        time.sleep(0.2)
    alert_id = alert.json()["alert_id"]
    client.post(f"/v1/alerts/{alert_id}/review", json={"action": "accept"})
    _assert_all_have_offset(
        client.get(f"/v1/alerts/{run_id}").json(), client.get(f"/v1/alerts/{alert_id}/reviews").json()
    )


@pytest.mark.parametrize(
    "scenario, context, expected, duration_s",
    [
        ("STEMI", _no_stroke_context, "STEMI", 5.0),
        ("Stroke", _positive_stroke_context, "Stroke-suspect", 8.0),
        ("Neither", _no_stroke_context, "Routine", 8.0),
    ],
)
def test_a01_fr_02_classification_holds_over_100_seeds(scenario, context, expected, duration_s):
    wrong = []
    for seed in range(100):
        timestamps, samples, vitals = _simulate(scenario, seed=seed, duration_s=duration_s)
        features = extract_features(detect_beats(timestamps, samples), elapsed_s=timestamps[-1], latest_vitals=vitals)
        got = classify(features, context()).suspected_condition
        if got != expected:
            wrong.append((seed, got))
    assert wrong == []
