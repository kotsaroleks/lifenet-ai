"""Pure geospatial helpers. No PostGIS needed at this scale (~20 hospitals) --
plain haversine distance is enough for candidate pre-filtering."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class LatLon:
    lat: float
    lon: float


def haversine_km(a: LatLon, b: LatLon) -> float:
    earth_radius_km = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, (a.lat, a.lon, b.lat, b.lon))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * earth_radius_km * math.asin(math.sqrt(h))


def nearest_candidates(origin: LatLon, hospitals: list, cap: int) -> list:
    """hospitals: list of objects with .lat/.lon attributes (or dicts with those keys).
    Returns the `cap` nearest, ascending by distance."""

    def _latlon(h) -> LatLon:
        if isinstance(h, dict):
            return LatLon(h["lat"], h["lon"])
        return LatLon(h.lat, h.lon)

    ranked = sorted(hospitals, key=lambda h: haversine_km(origin, _latlon(h)))
    return ranked[:cap]
