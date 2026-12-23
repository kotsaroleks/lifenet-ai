from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

CaseTypeRequest = Literal["cardiac", "trauma", "respiratory", "stroke", "random"]


class DecisionPointOut(BaseModel):
    point_id: str
    prompt: str
    options: list[str]
    competency_area: str
    protocol_reference: str


class ScenarioOut(BaseModel):
    scenario_id: str
    synthea_patient_ref: str
    case_type: str
    case_mix_weight_source: dict
    presentation: str
    decision_points: list[DecisionPointOut]


class GenerateScenarioRequest(BaseModel):
    case_type: CaseTypeRequest
    trainee_id: str | None = None


class StartSessionRequest(BaseModel):
    trainee_id: str


class DecideRequest(BaseModel):
    decision_point: str
    choice: str


class SessionOut(BaseModel):
    session_id: str
    scenario_id: str
    trainee_id: str
    status: Literal["in_progress", "completed"]
    current_index: int
    total_decision_points: int
    next_decision_point: DecisionPointOut | None
    score_pct: float | None
    weakest_competency_area: str | None
    started_at: datetime
    completed_at: datetime | None


class FeedbackItemOut(BaseModel):
    decision_point: str
    trainee_choice: str
    recommended_choice: str
    citation: str
    note: str


class FeedbackOut(BaseModel):
    session_id: str
    trainee_id: str
    scenario_id: str
    score_pct: float
    feedback: list[FeedbackItemOut]
    weakest_competency_area: str | None


class CompetencyAverageOut(BaseModel):
    competency_area: str
    average_score_pct: float


class HeatmapRowOut(BaseModel):
    trainee_id: str
    competency_scores: dict[str, float | None]


class ScenarioMixCountOut(BaseModel):
    case_type: str
    count: int


class CohortSummaryOut(BaseModel):
    cohort_id: str
    trainee_ids: list[str]
    average_score_by_competency_area: list[CompetencyAverageOut]
    weak_spot_heatmap: list[HeatmapRowOut]
    recently_generated_scenario_mix: list[ScenarioMixCountOut]
