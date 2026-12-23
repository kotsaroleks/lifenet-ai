"""Best-effort real drive-time routing via OSRM's free public demo server
(router.project-osrm.org) -- real road-network routing, no self-hosted OSRM
instance or regional OSM extract needed for a PoC at this scale.

That server's usage policy caps requests at 1/sec, non-commercial use only,
with no uptime guarantee -- appropriate for this PoC's occasional, low-volume
recommend calls, but never something to depend on for correctness. On any
failure (timeout, connection refused, non-200, malformed body) this falls
back to a haversine-distance * speed-factor estimate and never raises --
same "best-effort external call" contract as Agent 02's vitals_client.py
calling Agent 01.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Literal

import httpx

from app.config import settings
from app.geo import LatLon, haversine_km


@dataclass(frozen=True)
class RouteResult:
    drive_time_min: float
    geometry: list[tuple[float, float]] | None  # [(lat, lon), ...] or None on fallback
    source: Literal["osrm", "haversine_fallback"]


def _haversine_fallback(origin: LatLon, dest: LatLon) -> RouteResult:
    km = haversine_km(origin, dest)
    return RouteResult(
        drive_time_min=round(km * settings.haversine_fallback_min_per_km, 1),
        geometry=None,
        source="haversine_fallback",
    )


# The public server's 1 req/sec cap applies to this whole process, not to one
# recommend call, so the spacing lives here.
_rate_lock = asyncio.Lock()
_last_request = 0.0


async def _wait_for_slot() -> None:
    global _last_request
    async with _rate_lock:
        delay = _last_request + settings.osrm_min_interval_s - time.monotonic()
        if delay > 0:
            await asyncio.sleep(delay)
        _last_request = time.monotonic()


async def get_drive_time(origin: LatLon, dest: LatLon) -> RouteResult:
    await _wait_for_slot()
    try:
        async with httpx.AsyncClient(timeout=settings.osrm_timeout_s) as client:
            url = f"{settings.osrm_base_url}/route/v1/driving/{origin.lon},{origin.lat};{dest.lon},{dest.lat}"
            resp = await client.get(url, params={"overview": "full", "geometries": "geojson"})
            if resp.status_code != 200:
                return _haversine_fallback(origin, dest)
            body = resp.json()
            if body.get("code") != "Ok" or not body.get("routes"):
                return _haversine_fallback(origin, dest)
            route = body["routes"][0]
            coords = route.get("geometry", {}).get("coordinates", [])
            geometry = [(lat, lon) for lon, lat in coords] or None
            return RouteResult(
                drive_time_min=round(route["duration"] / 60.0, 1),
                geometry=geometry,
                source="osrm",
            )
    except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError, KeyError, ValueError):
        return _haversine_fallback(origin, dest)
