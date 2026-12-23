"""Verification tests for docs/VERIFICATION_PLAN.md; names carry the requirement ID."""

import random
import re

import pytest
from fastapi.testclient import TestClient

from app import osrm_client, scoring_engine
from app.capability_matcher import capability_match, is_candidate
from app.geo import LatLon
from app.hospital_network import hospital_row_to_dict, list_hospitals, seed_if_empty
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
        ("GET", "/v1/network/hospitals/nope/capacity-history", None, 404),
        ("POST", "/v1/routing/recommend", {"location": {"lat": 39.7, "lon": -105}, "suspected_condition": "flu"}, 422),
        ("POST", "/v1/routing/recommend", {"suspected_condition": "stroke"}, 422),
    ],
)
def test_com_04_bad_input_is_rejected(client: TestClient, method, path, body, status):
    response = client.request(method, path, json=body)
    assert response.status_code == status
    assert "detail" in response.json()


def test_com_03_api_times_carry_an_offset(client: TestClient):
    client.post("/v1/simulator/tick")
    facility_id = client.get("/v1/network/hospitals").json()[0]["facility_id"]
    _assert_all_have_offset(client.get(f"/v1/network/hospitals/{facility_id}/capacity-history").json())


@pytest.fixture
def straight_line_routes(monkeypatch):
    async def fake(origin, dest):
        return osrm_client._haversine_fallback(origin, dest)

    monkeypatch.setattr(osrm_client, "get_drive_time", fake)


async def test_a05_fr_02_grid_never_prefers_an_incapable_hospital(db_session, straight_line_routes):
    await seed_if_empty(db_session)
    hospitals = [hospital_row_to_dict(row) for row in await list_hospitals(db_session)]
    rng = random.Random(0)
    violations = []
    for i in range(12):
        for j in range(12):
            here = LatLon(39.5 + i * 0.055, -105.3 + j * 0.055)
            for hospital in hospitals:
                hospital["ed_occupancy_pct"] = rng.uniform(30, 100)
            for condition in ("stroke", "STEMI", "trauma"):
                result = await scoring_engine.recommend(hospitals, here, condition, 6)
                chosen = next(h for h in hospitals if h["facility_id"] == result["recommendation"])
                if not is_candidate(chosen) or capability_match(condition, chosen["capabilities"]).sub_score <= 0:
                    violations.append((here, condition, chosen["name"]))
    assert violations == []


@pytest.mark.parametrize(
    "condition, capabilities",
    [("stroke", {"stroke_center_level": "Primary"}), ("trauma", {"trauma_level": "III"})],
)
async def test_a05_fr_03_partial_capability_is_not_called_best(condition, capabilities, straight_line_routes):
    hospital = {
        "facility_id": "h1", "name": "Partial General", "lat": 39.74, "lon": -104.99,
        "capabilities": capabilities, "ed_occupancy_pct": 40.0,
    }
    result = await scoring_engine.recommend([hospital], LatLon(39.74, -104.99), condition, 6)
    assert "best-equipped" not in result["explain"]
    assert "only a" in result["explain"]
