"""Verification tests for docs/VERIFICATION_PLAN.md; names carry the requirement ID."""

import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.measure_library import MEASURE_REGISTRY, Case
from app.pdf_export import render_pdf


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
        ("GET", "/v1/cases/nope/scoring", None, 404),
        ("POST", "/v1/flags/nope/review", {"status": "justified"}, 404),
        ("GET", "/v1/flags/nope/reviews", None, 404),
        ("GET", "/v1/reports/cqi?period=nope", None, 404),
        ("POST", "/v1/flags/nope/review", {"status": "maybe"}, 422),
        ("POST", "/v1/cases/import", {"cases": [{}]}, 422),
    ],
)
def test_com_04_bad_input_is_rejected(client: TestClient, method, path, body, status):
    response = client.request(method, path, json=body)
    assert response.status_code == status
    assert "detail" in response.json()


def test_com_03_api_times_carry_an_offset(client: TestClient):
    client.post("/v1/cases/generate", json={"batch_size": 50})
    flag_id = client.get("/v1/flags").json()[0]["flag_id"]
    client.post(f"/v1/flags/{flag_id}/review", json={"status": "justified"})
    _assert_all_have_offset(
        client.get("/v1/flags").json(),
        client.get(f"/v1/flags/{flag_id}/reviews").json(),
        client.get("/v1/reports/cqi").json(),
    )


def _score(measure_id: str, impression: str, times: dict) -> str:
    measure = next(m for m in MEASURE_REGISTRY if m.measure_id == measure_id)
    return measure.score(Case("c", "x", impression, times)).result


_T0 = "2026-01-01T12:00:00+00:00"


@pytest.mark.parametrize(
    "measure_id, impression, start, end, at_limit, over_limit",
    [
        ("fmc_to_ecg_10min", "STEMI", "patient_contact", "ecg_acquired", "12:10:00", "12:10:01"),
        ("stroke_on_scene_15min", "Stroke", "scene_arrival", "scene_departure", "12:15:00", "12:15:01"),
        ("arrest_call_to_compressions_150s", "Cardiac Arrest", "unit_notified", "first_compression", "12:02:30", "12:02:31"),
    ],
)
def test_a04_fr_02_threshold_and_missing_time(measure_id, impression, start, end, at_limit, over_limit):
    def at(clock):
        return f"2026-01-01T{clock}+00:00"

    assert _score(measure_id, impression, {start: _T0, end: at(at_limit)}) == "PASS"
    assert _score(measure_id, impression, {start: _T0, end: at(over_limit)}) == "FAIL"
    assert _score(measure_id, impression, {start: _T0}) == "FAIL"
    assert _score(measure_id, impression, {end: _T0}) == "FAIL"


def test_a04_fr_02_notification_must_precede_arrival():
    measure = "stroke_prehospital_notification"
    later = "2026-01-01T12:00:01+00:00"
    assert _score(measure, "Stroke", {"hospital_notified": _T0, "at_destination": later}) == "PASS"
    assert _score(measure, "Stroke", {"hospital_notified": _T0, "at_destination": _T0}) == "FAIL"
    assert _score(measure, "Stroke", {"at_destination": _T0}) == "FAIL"


def test_a04_fr_05_pdf_makes_no_http_request():
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        pdf = render_pdf(
            f'<html><head><link rel="stylesheet" href="{base}/a.css"></head><body>'
            f'<img src="{base}/b.png"><a rel="attachment" href="{base}/c">x</a></body></html>'
        )
    finally:
        server.shutdown()
    assert requests == []
    assert b"/EmbeddedFile" not in pdf
