from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class CapabilitiesOut(BaseModel):
    stroke_center_level: str | None
    cath_lab: bool
    trauma_level: str | None


class SimulatedCapacityOut(BaseModel):
    ed_occupancy_pct: float
    icu_beds_available: int
    updated_at: datetime


class HospitalOut(BaseModel):
    facility_id: str
    name: str
    lat: float
    lon: float
    cms_overall_rating: int | None
    has_emergency_department: bool
    capabilities: CapabilitiesOut
    simulated_capacity: SimulatedCapacityOut


class CapacityHistoryPointOut(BaseModel):
    tick_number: int
    ed_occupancy_pct: float
    icu_beds_available: int
    timestamp: datetime


class LocationIn(BaseModel):
    lat: float
    lon: float


class RecommendRequest(BaseModel):
    location: LocationIn
    suspected_condition: Literal["stroke", "STEMI", "trauma"]


class CandidateOut(BaseModel):
    facility_id: str
    name: str
    drive_time_min: float
    route_source: Literal["osrm", "haversine_fallback"]
    geometry: list[tuple[float, float]] | None
    capability_match: str
    ed_occupancy_pct: float
    score: float
    rank: int


class PatientContextOut(BaseModel):
    suspected_condition: str
    current_location: LocationIn


class RecommendResponse(BaseModel):
    request_id: str
    patient_context: PatientContextOut
    candidates: list[CandidateOut]
    recommendation: str
    explain: str


class TickHospitalSummary(BaseModel):
    facility_id: str
    ed_occupancy_pct: float
    icu_beds_available: int


class TickResponse(BaseModel):
    tick_number: int
    hospitals: list[TickHospitalSummary]
