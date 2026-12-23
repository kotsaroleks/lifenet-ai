"""Orchestrates geo pre-filtering, real drive-time routing, capability
matching, and simulated capacity into one ranked, explainable hospital
recommendation. The composite weighting and phrase templates below are
explicit PoC judgment calls, not derived from data -- kept as named
constants precisely so they're auditable and easy to challenge.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app import osrm_client
from app.capability_matcher import capability_match, is_candidate
from app.config import settings
from app.geo import LatLon, nearest_candidates

SuspectedCondition = Literal["stroke", "STEMI", "trauma"]

# Composite score weights. Capability gets the largest weight deliberately --
# "recommend the best-equipped facility, not just the nearest one" is this
# PoC's entire thesis.
WEIGHT_DRIVE_TIME = 0.35
WEIGHT_CAPABILITY = 0.45
WEIGHT_CAPACITY = 0.20
DRIVE_TIME_NORM_MIN = 30.0

NEAR_CAPACITY_THRESHOLD_PCT = 85.0  # shared with the frontend pin-color threshold


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


@dataclass
class Candidate:
    facility_id: str
    name: str
    drive_time_min: float
    route_source: Literal["osrm", "haversine_fallback"]
    geometry: list[tuple[float, float]] | None
    capability_label: str
    capability_sub_score: float
    ed_occupancy_pct: float
    score: float
    rank: int = 0


async def _score_hospital(origin: LatLon, hospital: dict, condition: SuspectedCondition) -> Candidate:
    dest = LatLon(hospital["lat"], hospital["lon"])
    route = await osrm_client.get_drive_time(origin, dest)
    match = capability_match(condition, hospital["capabilities"])

    drive_time_score = _clamp01(1 - route.drive_time_min / DRIVE_TIME_NORM_MIN)
    capacity_score = 1 - hospital["ed_occupancy_pct"] / 100
    composite = (
        WEIGHT_DRIVE_TIME * drive_time_score
        + WEIGHT_CAPABILITY * match.sub_score
        + WEIGHT_CAPACITY * capacity_score
    )

    return Candidate(
        facility_id=hospital["facility_id"],
        name=hospital["name"],
        drive_time_min=route.drive_time_min,
        route_source=route.source,
        geometry=route.geometry,
        capability_label=match.label,
        capability_sub_score=match.sub_score,
        ed_occupancy_pct=hospital["ed_occupancy_pct"],
        score=round(composite, 4),
    )


def _gap_phrase(condition: SuspectedCondition, candidate: Candidate) -> str:
    if candidate.capability_sub_score >= 1.0:
        return _strength_phrase(condition, candidate)
    if candidate.capability_sub_score <= 0.0:
        return {
            "stroke": "lacks stroke center designation",
            "STEMI": "lacks a cath lab",
            "trauma": "lacks trauma center designation",
        }[condition]
    return f"is only a {candidate.capability_label}"


def _strength_phrase(condition: SuspectedCondition, candidate: Candidate) -> str:
    if condition == "STEMI":
        return "has a cath lab"
    return f"is a {candidate.capability_label}"


def _capacity_phrase(candidate: Candidate, *, positive: bool) -> str | None:
    near_capacity = candidate.ed_occupancy_pct >= NEAR_CAPACITY_THRESHOLD_PCT
    if positive:
        if near_capacity:
            return f"is also near capacity ({candidate.ed_occupancy_pct:.0f}%)"
        return "capacity to receive"
    if near_capacity:
        return f"is near capacity ({candidate.ed_occupancy_pct:.0f}%)"
    return None


class NoEligibleHospitalError(Exception):
    pass


_MISSING_CAPABILITY = {"stroke": "stroke center designation", "STEMI": "a cath lab", "trauma": "trauma center designation"}


def build_explain(nearest: Candidate, recommended: Candidate, condition: SuspectedCondition) -> str:
    if recommended.capability_sub_score <= 0.0:
        return (
            f"No facility in this network has {_MISSING_CAPABILITY[condition]}. "
            f"{recommended.name} ranks first among the nearest emergency departments."
        )
    if nearest.facility_id == recommended.facility_id:
        if recommended.capability_sub_score >= 1.0:
            return f"{recommended.name} is both the nearest option and the best-equipped for this presentation."
        return (
            f"{recommended.name} is both the nearest option and the top-ranked one; "
            f"it {_gap_phrase(condition, recommended)}."
        )

    nearest_gap = _gap_phrase(condition, nearest)
    nearest_capacity = _capacity_phrase(nearest, positive=False)
    nearest_clause = f"Nearest facility ({nearest.drive_time_min:.0f} min) {nearest_gap}"
    if nearest_capacity:
        nearest_clause += f" and {nearest_capacity}"
    nearest_clause += "."

    time_delta = round(recommended.drive_time_min - nearest.drive_time_min)
    recommended_strength = _strength_phrase(condition, recommended)
    recommended_capacity = _capacity_phrase(recommended, positive=True)
    recommended_clause = f"Recommended facility is {time_delta} minutes further but {recommended_strength}"
    if recommended_capacity:
        joiner = "and" if recommended_capacity.startswith("is ") else "with"
        recommended_clause += f" {joiner} {recommended_capacity}"
    recommended_clause += "."

    return f"{nearest_clause} {recommended_clause}"


async def recommend(
    hospitals: list[dict],
    current_location: LatLon,
    suspected_condition: SuspectedCondition,
    candidate_cap: int,
) -> dict:
    """hospitals: list of dicts with facility_id/name/lat/lon/capabilities/ed_occupancy_pct."""
    eligible = [h for h in hospitals if is_candidate(h)]
    if not eligible:
        raise NoEligibleHospitalError()
    # Capability is a gate applied before the list is cut to size. The nearest
    # hospital is kept for comparison even when it fails the gate.
    capable = [h for h in eligible if capability_match(suspected_condition, h["capabilities"]).sub_score > 0]
    prefiltered = nearest_candidates(current_location, capable or eligible, cap=candidate_cap)
    closest = nearest_candidates(current_location, eligible, cap=1)[0]
    if closest not in prefiltered:
        prefiltered.append(closest)

    candidates = []
    for h in prefiltered:
        candidates.append(await _score_hospital(current_location, h, suspected_condition))
    candidates.sort(key=lambda c: (c.capability_sub_score > 0, c.score), reverse=True)
    for i, c in enumerate(candidates, start=1):
        c.rank = i

    recommended = candidates[0]
    nearest = min(candidates, key=lambda c: c.drive_time_min)
    explain = build_explain(nearest, recommended, suspected_condition)

    return {
        "candidates": candidates,
        "recommendation": recommended.facility_id,
        "explain": explain,
    }
