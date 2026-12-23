"""Verification tests for docs/VERIFICATION_PLAN.md; names carry the requirement ID."""

import re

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
        ("GET", "/v1/fleet/nope", None, 404),
        ("POST", "/v1/tickets/nope/ack", None, 404),
    ],
)
def test_com_04_bad_input_is_rejected(client: TestClient, method, path, body, status):
    response = client.request(method, path, json=body)
    assert response.status_code == status
    assert "detail" in response.json()


def test_com_03_api_times_carry_an_offset(client: TestClient):
    for _ in range(60):
        client.post("/v1/simulator/tick")
    tickets = client.get("/v1/tickets").json()
    device = client.get(f"/v1/fleet/{tickets[0]['device_id']}").json()
    _assert_all_have_offset(tickets, device)
