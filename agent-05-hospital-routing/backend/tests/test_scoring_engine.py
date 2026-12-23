from app import scoring_engine
from app.geo import LatLon
from app.osrm_client import RouteResult
from app.scoring_engine import Candidate, build_explain

ORIGIN = LatLon(39.70, -104.90)


def _route_map(monkeypatch, routes_by_latlon: dict[tuple[float, float], RouteResult]):
    async def fake_get_drive_time(origin, dest):
        return routes_by_latlon[(dest.lat, dest.lon)]

    monkeypatch.setattr(scoring_engine.osrm_client, "get_drive_time", fake_get_drive_time)


def _hospital(facility_id, lat, lon, capabilities, occupancy):
    return {
        "facility_id": facility_id,
        "name": facility_id,
        "lat": lat,
        "lon": lon,
        "capabilities": capabilities,
        "ed_occupancy_pct": occupancy,
        "has_emergency_department": True,
    }


async def test_recommend_prefers_capability_over_nearest(monkeypatch):
    nearest_no_stroke = _hospital("near", 39.71, -104.91, {"stroke_center_level": None}, 92.0)
    farther_comprehensive = _hospital("far", 39.75, -104.95, {"stroke_center_level": "Comprehensive"}, 78.0)

    routes = {
        (39.71, -104.91): RouteResult(drive_time_min=6.0, geometry=None, source="osrm"),
        (39.75, -104.95): RouteResult(drive_time_min=14.0, geometry=None, source="osrm"),
    }
    _route_map(monkeypatch, routes)

    result = await scoring_engine.recommend(
        [nearest_no_stroke, farther_comprehensive], ORIGIN, "stroke", candidate_cap=6
    )
    assert result["recommendation"] == "far"
    assert result["explain"] == (
        "Nearest facility (6 min) lacks stroke center designation and is near capacity (92%). "
        "Recommended facility is 8 minutes further but is a Comprehensive Stroke Center with capacity to receive."
    )


async def test_recommend_excludes_hospitals_without_ed(monkeypatch):
    no_ed = _hospital("no_ed", 39.70, -104.90, {"stroke_center_level": "Comprehensive"}, 60.0)
    no_ed["has_emergency_department"] = False
    only_option = _hospital("only", 39.80, -105.00, {"stroke_center_level": None}, 70.0)

    routes = {
        (39.70, -104.90): RouteResult(drive_time_min=1.0, geometry=None, source="osrm"),
        (39.80, -105.00): RouteResult(drive_time_min=20.0, geometry=None, source="osrm"),
    }
    _route_map(monkeypatch, routes)

    result = await scoring_engine.recommend([no_ed, only_option], ORIGIN, "stroke", candidate_cap=6)
    assert result["recommendation"] == "only"
    assert all(c.facility_id != "no_ed" for c in result["candidates"])


async def test_recommend_when_nearest_is_also_recommended(monkeypatch):
    best = _hospital("best", 39.71, -104.91, {"stroke_center_level": "Comprehensive"}, 50.0)

    routes = {(39.71, -104.91): RouteResult(drive_time_min=5.0, geometry=None, source="osrm")}
    _route_map(monkeypatch, routes)

    result = await scoring_engine.recommend([best], ORIGIN, "stroke", candidate_cap=6)
    assert result["explain"] == "best is both the nearest option and the best-equipped for this presentation."


def test_build_explain_both_near_capacity():
    nearest = Candidate(
        facility_id="a", name="A", drive_time_min=6.0, route_source="osrm", geometry=None,
        capability_label="No stroke designation", capability_sub_score=0.0, ed_occupancy_pct=92.0, score=0.1,
    )
    recommended = Candidate(
        facility_id="b", name="B", drive_time_min=14.0, route_source="osrm", geometry=None,
        capability_label="Comprehensive Stroke Center", capability_sub_score=1.0, ed_occupancy_pct=90.0, score=0.8,
    )
    explain = build_explain(nearest, recommended, "stroke")
    assert "is also near capacity (90%)" in explain


def test_build_explain_stemi_uses_cath_lab_phrasing():
    nearest = Candidate(
        facility_id="a", name="A", drive_time_min=4.0, route_source="osrm", geometry=None,
        capability_label="No cath lab", capability_sub_score=0.0, ed_occupancy_pct=50.0, score=0.1,
    )
    recommended = Candidate(
        facility_id="b", name="B", drive_time_min=10.0, route_source="osrm", geometry=None,
        capability_label="Cath lab available", capability_sub_score=1.0, ed_occupancy_pct=50.0, score=0.8,
    )
    explain = build_explain(nearest, recommended, "STEMI")
    assert "lacks a cath lab" in explain
    assert "has a cath lab" in explain


async def test_incapable_hospital_is_never_recommended_over_a_capable_one(monkeypatch):
    near_idle = _hospital("near", 39.71, -104.91, {"stroke_center_level": None}, 0.0)
    far_busy = _hospital("far", 39.95, -105.20, {"stroke_center_level": "Primary"}, 99.0)
    routes = {
        (39.71, -104.91): RouteResult(drive_time_min=1.0, geometry=None, source="osrm"),
        (39.95, -105.20): RouteResult(drive_time_min=45.0, geometry=None, source="osrm"),
    }
    _route_map(monkeypatch, routes)

    result = await scoring_engine.recommend([near_idle, far_busy], ORIGIN, "stroke", candidate_cap=1)
    assert result["recommendation"] == "far"
    assert [c.facility_id for c in result["candidates"]] == ["far", "near"]


async def test_explain_says_so_when_no_hospital_is_capable(monkeypatch):
    only = _hospital("only", 39.71, -104.91, {"stroke_center_level": None}, 50.0)
    _route_map(monkeypatch, {(39.71, -104.91): RouteResult(drive_time_min=5.0, geometry=None, source="osrm")})

    result = await scoring_engine.recommend([only], ORIGIN, "stroke", candidate_cap=6)
    assert result["explain"].startswith("No facility in this network has stroke center designation.")
    assert "best-equipped" not in result["explain"]
