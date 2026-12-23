"""Verification tests for docs/VERIFICATION_PLAN.md; names carry the requirement ID."""

import asyncio
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import pcr_source
from app.config import settings
from app.main import app
from tests.test_api_smoke import _BODY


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
        ("GET", "/v1/claims/nope", None, 404),
        ("POST", "/v1/claims/nope/review", {"action": "approve"}, 404),
        ("GET", "/v1/fee-schedule/Z9999", None, 404),
        ("POST", "/v1/claims/nope/review", {"action": "burn"}, 422),
    ],
)
def test_com_04_bad_input_is_rejected(client: TestClient, method, path, body, status):
    response = client.request(method, path, json=body)
    assert response.status_code == status
    assert "detail" in response.json()


def test_com_03_api_times_carry_an_offset(client: TestClient):
    claim_id = client.post("/v1/claims/from-call/new").json()["claim_id"]
    client.post(f"/v1/claims/{claim_id}/review", json={"action": "approve"})
    _assert_all_have_offset(client.get(f"/v1/claims/{claim_id}").json())


def test_a06_fr_02_simultaneous_requests_share_one_claim(client: TestClient, monkeypatch):
    async def slow_answer(call_id: str):
        await asyncio.sleep(0.3)  # every request passes the lookup before any of them saves
        return 200, _BODY

    monkeypatch.setattr(pcr_source, "_request_agent02_pcr", slow_answer)
    with ThreadPoolExecutor(5) as pool:
        responses = list(pool.map(lambda _: client.post("/v1/claims/from-call/call_race"), range(5)))
    assert [r.status_code for r in responses] == [200] * 5
    assert len({r.json()["claim_id"] for r in responses}) == 1


def test_a06_fr_06_every_decision_is_recorded(client: TestClient):
    claim_id = client.post("/v1/claims/from-call/new").json()["claim_id"]
    client.post(f"/v1/claims/{claim_id}/review", json={"action": "hold", "notes": "missing signature"})
    client.post(f"/v1/claims/{claim_id}/review", json={"action": "approve"})
    assert client.post(f"/v1/claims/{claim_id}/review", json={"action": "hold"}).status_code == 409
    with sqlite3.connect(settings.db_path) as db:
        rows = db.execute(
            "SELECT action, notes FROM claim_reviews WHERE claim_id = ? ORDER BY rowid", (claim_id,)
        ).fetchall()
    assert rows == [("hold", "missing signature"), ("approve", None)]
