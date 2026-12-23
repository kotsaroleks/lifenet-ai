from app.geo import LatLon, haversine_km, nearest_candidates

DENVER = LatLon(39.7392, -104.9903)
BOULDER = LatLon(40.0150, -105.2705)
NEW_YORK = LatLon(40.7128, -74.0060)


def test_haversine_known_short_distance_denver_boulder():
    # Real straight-line distance Denver <-> Boulder is ~40 km.
    km = haversine_km(DENVER, BOULDER)
    assert 35.0 <= km <= 45.0


def test_haversine_known_long_distance_denver_new_york():
    # Real straight-line distance Denver <-> New York is ~2620 km.
    km = haversine_km(DENVER, NEW_YORK)
    assert 2500.0 <= km <= 2750.0


def test_haversine_zero_distance_to_self():
    assert haversine_km(DENVER, DENVER) == 0.0


def test_haversine_symmetric():
    assert haversine_km(DENVER, BOULDER) == haversine_km(BOULDER, DENVER)


def test_nearest_candidates_orders_ascending_and_caps():
    hospitals = [
        {"facility_id": "far", "lat": NEW_YORK.lat, "lon": NEW_YORK.lon},
        {"facility_id": "near", "lat": DENVER.lat, "lon": DENVER.lon},
        {"facility_id": "mid", "lat": BOULDER.lat, "lon": BOULDER.lon},
    ]
    result = nearest_candidates(DENVER, hospitals, cap=2)
    assert [h["facility_id"] for h in result] == ["near", "mid"]


def test_nearest_candidates_cap_larger_than_list_returns_all():
    hospitals = [{"facility_id": "a", "lat": DENVER.lat, "lon": DENVER.lon}]
    result = nearest_candidates(DENVER, hospitals, cap=6)
    assert len(result) == 1
