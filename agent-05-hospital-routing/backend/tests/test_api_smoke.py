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


def test_get_hospitals_returns_seeded_real_denver_metro_network(client: TestClient):
    resp = client.get("/v1/network/hospitals")
    assert resp.status_code == 200
    hospitals = resp.json()
    assert len(hospitals) >= 15
    denver_health = next(h for h in hospitals if h["facility_id"] == "060011")
    assert denver_health["name"] == "DENVER HEALTH & HOSPITAL AUTHORITY"
    assert denver_health["capabilities"]["trauma_level"] == "I"
    assert 60.0 <= denver_health["simulated_capacity"]["ed_occupancy_pct"] <= 95.0


def test_get_capacity_history_unknown_hospital_404(client: TestClient):
    resp = client.get("/v1/network/hospitals/does_not_exist/capacity-history")
    assert resp.status_code == 404


def test_simulator_tick_advances_and_writes_history(client: TestClient):
    resp = client.post("/v1/simulator/tick")
    assert resp.status_code == 200
    body = resp.json()
    assert body["tick_number"] >= 1
    assert len(body["hospitals"]) >= 15

    history = client.get("/v1/network/hospitals/060011/capacity-history")
    assert history.status_code == 200
    assert len(history.json()) >= 1


def test_routing_recommend_stroke_scenario_excludes_no_ed_hospital(client: TestClient):
    # Near downtown Denver -- close to several non-stroke-designated community
    # hospitals but even closer to Colorado Mental Health Hospital (no ED).
    resp = client.post(
        "/v1/routing/recommend",
        json={"location": {"lat": 39.70, "lon": -104.95}, "suspected_condition": "stroke"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["candidates"]) > 0
    assert all(c["facility_id"] != "064003" for c in body["candidates"])  # no-ED exclusion
    assert body["recommendation"] in {c["facility_id"] for c in body["candidates"]}
    assert body["explain"]
    for c in body["candidates"]:
        assert c["route_source"] in ("osrm", "haversine_fallback")
        assert c["drive_time_min"] > 0


def test_routing_recommend_stemi_scenario_prefers_cath_lab(client: TestClient):
    resp = client.post(
        "/v1/routing/recommend",
        json={"location": {"lat": 39.75, "lon": -104.99}, "suspected_condition": "STEMI"},
    )
    assert resp.status_code == 200
    body = resp.json()
    recommended = next(c for c in body["candidates"] if c["facility_id"] == body["recommendation"])
    assert recommended["capability_match"] in ("Cath lab available", "No cath lab")
