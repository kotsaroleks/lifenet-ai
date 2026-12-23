"""Verification tests for docs/VERIFICATION_PLAN.md; names carry the requirement ID."""

import random
import re
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from tests.test_api_smoke import _edit, _start, _value_for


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
        ("GET", "/v1/calls/nope/pcr-draft", None, 404),
        ("POST", "/v1/calls/nope/clear", None, 404),
        ("POST", "/v1/calls/nope/transcript", {"transcript": "x"}, 404),
        ("POST", "/v1/calls/nope/pcr-draft/field", {"element_id": "eScene.11", "value": "x"}, 404),
        ("POST", "/v1/calls/start", {"scenario_template": "picnic"}, 422),
        ("POST", "/v1/calls/nope/transcript", {}, 422),
    ],
)
def test_com_04_bad_input_is_rejected(client: TestClient, method, path, body, status):
    response = client.request(method, path, json=body)
    assert response.status_code == status
    assert "detail" in response.json()


def test_com_03_api_times_carry_an_offset(client: TestClient):
    call_id = _start(client, "chest_pain")
    _assert_all_have_offset(client.get(f"/v1/calls/{call_id}/pcr-draft").json())


_WORDS = (
    "the crew patient street dog weather coffee aspirin fentanyl morphine given pain chest stroke fall "
    "transport hospital priority lead shows heart rate pressure 110 155 95 12 . , male female"
).split()
_CLINICAL = ("eVitals.", "eSituation.", "eDisposition.", "eMedications.", "eProcedures.")


def test_a02_fr_02_random_text_never_yields_clinical_data(client: TestClient):
    call_id = _start(client, "chest_pain")
    rng = random.Random(0)
    for _ in range(100):
        text = " ".join(rng.choice(_WORDS) for _ in range(rng.randint(0, 40)))
        draft = client.post(f"/v1/calls/{call_id}/transcript", json={"transcript": text}).json()
        invented = {
            key: value
            for key, value in draft["nemsis_elements"].items()
            if key.startswith(_CLINICAL) and value not in (None, "", [])
        }
        assert invented == {}, text


def _revisions(call_id: str) -> int:
    with sqlite3.connect(settings.db_path) as db:
        return db.execute("SELECT COUNT(*) FROM pcr_draft_revisions WHERE call_id = ?", (call_id,)).fetchone()[0]


def test_a02_fr_05_replaced_drafts_are_kept(client: TestClient):
    call_id = _start(client, "chest_pain")
    assert _revisions(call_id) == 0
    assert _edit(client, call_id, "eScene.11", "elsewhere").status_code == 200
    client.post(f"/v1/calls/{call_id}/transcript", json={"transcript": "nothing to report"})
    assert _revisions(call_id) == 2


def test_a02_fr_05_clearing_again_changes_nothing(client: TestClient):
    call_id = _start(client, "stroke")
    draft = client.get(f"/v1/calls/{call_id}/pcr-draft").json()
    for entry in draft["completeness"]["missing"]:
        element_id = entry.split(" ")[0]
        assert _edit(client, call_id, element_id, _value_for(draft, element_id)).status_code == 200
    assert client.post(f"/v1/calls/{call_id}/clear").status_code == 200
    before = client.get(f"/v1/calls/{call_id}/pcr-draft").json()
    assert before["status"] == "cleared"
    assert client.post(f"/v1/calls/{call_id}/clear").status_code == 200
    assert client.get(f"/v1/calls/{call_id}/pcr-draft").json() == before
