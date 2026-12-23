from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Scenario = Literal["STEMI", "Stroke", "Neither"]
ReviewAction = Literal["accept", "edit", "reject"]


class VitalsPayload(BaseModel):
    heart_rate_bpm: float
    spo2_pct: float
    resp_rate_bpm: float
    bp_systolic: float
    bp_diastolic: float


class EcgSource(BaseModel):
    dataset: str = "synthetic-parametric-ecg"
    record_id: str


class StreamFrame(BaseModel):
    """WS message pushed from the run stream, matches the spec's schema shape."""

    run_id: str
    unit_id: str
    timestamp: datetime
    vitals: VitalsPayload
    ecg_lead_ii_mv: list[float]
    source: EcgSource


class PatientSnapshot(BaseModel):
    age_estimate: str
    sex: Literal["M", "F"]
    chief_complaint: str


class ExplainFlags(BaseModel):
    ecg_flags: list[str]
    vitals_flags: list[str]


class Alert(BaseModel):
    alert_id: str
    run_id: str
    generated_at: datetime
    suspected_condition: str
    confidence: float
    eta_minutes: int
    patient_snapshot: PatientSnapshot
    recommended_pathway: str
    reviewer_status: Literal["pending", "accepted", "edited", "rejected"]
    reviewer_notes: str | None = None
    explain: ExplainFlags
    reviewed_at: datetime | None = None


class RunStartRequest(BaseModel):
    scenario: Scenario


class RunStartResponse(BaseModel):
    run_id: str
    unit_id: str
    eta_minutes: int
    started_at: datetime


class RunStatusResponse(BaseModel):
    run_id: str
    scenario: Scenario
    status: Literal["running", "stopped"]
    started_at: datetime
    unit_id: str
    eta_minutes: int
    latest_vitals: VitalsPayload | None = None


class ReviewRequest(BaseModel):
    action: ReviewAction
    notes: str | None = None
    suspected_condition: Literal["STEMI", "Stroke-suspect", "Routine"] | None = None
    recommended_pathway: str | None = None


class ReviewRecord(BaseModel):
    action: ReviewAction
    notes: str | None
    suspected_condition: str
    recommended_pathway: str
    reviewed_at: datetime
