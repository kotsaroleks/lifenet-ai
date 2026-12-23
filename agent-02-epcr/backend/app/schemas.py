from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

ScenarioTemplate = Literal["chest_pain", "mvc_trauma", "fall", "respiratory_distress", "stroke"]
CallStatus = Literal["open", "cleared"]
VitalsSource = Literal["live", "reference_only"]


class SpanModel(BaseModel):
    start: int
    end: int
    label: str
    text: str


class StartCallRequest(BaseModel):
    scenario_template: ScenarioTemplate
    patient_ref: str | None = None
    vitals_timeline_ref: str | None = None


class StartCallResponse(BaseModel):
    call_id: str
    unit_id: str
    transcript: str
    spans: list[SpanModel]


class SubmitTranscriptRequest(BaseModel):
    transcript: str


class NemsisElementMeta(BaseModel):
    element_id: str
    section: str
    label: str
    required: bool
    datatype: str


class CompletenessReport(BaseModel):
    required_total: int
    populated: int
    missing: list[str]


class PcrDraftResponse(BaseModel):
    call_id: str
    pcr_draft_id: str
    status: CallStatus
    transcript: str
    spans: list[SpanModel]
    nemsis_elements: dict[str, Any]
    nemsis_element_meta: list[NemsisElementMeta]
    narrative_draft: str
    completeness: CompletenessReport
    vitals_source: VitalsSource


class FieldEditRequest(BaseModel):
    element_id: str
    value: Any = None


class ClearCallResponse(BaseModel):
    call_id: str
    status: CallStatus
    completeness: CompletenessReport
