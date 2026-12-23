from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

ReviewStatus = Literal["pending", "justified", "deviation_confirmed"]
Severity = Literal["review_recommended", "urgent_review"]


class GenerateBatchRequest(BaseModel):
    batch_size: int = Field(200, ge=1, le=5000)


class GenerateBatchResponse(BaseModel):
    batch_id: str
    case_count: int
    flags_created: int


class CaseImportItem(BaseModel):
    """Caller-supplied NEMSIS-shaped case, matching the spec's own sample
    schema field names -- the spec-fidelity path for POST /v1/cases/import."""

    case_id: str
    chief_complaint: str
    impression: str
    times: dict[str, str]
    procedures: list[str] = []
    medications: list[dict[str, Any]] = []

    @field_validator("times")
    @classmethod
    def times_are_iso_8601(cls, times: dict[str, str]) -> dict[str, str]:
        """Stored with an offset, taken as UTC when none is given, so that any
        two of them can be subtracted."""
        normalized = {}
        for key, value in times.items():
            try:
                moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                raise ValueError(f"times.{key} is not an ISO 8601 date/time")
            normalized[key] = (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).isoformat()
        return normalized


class ImportCasesRequest(BaseModel):
    batch_id: str | None = None
    cases: list[CaseImportItem] = Field(max_length=5000)


class MeasureResultSchema(BaseModel):
    measure_id: str
    measure_name: str
    measure_source: str
    applicable: bool
    result: Literal["PASS", "FAIL"] | None
    evidence: dict[str, Any]
    severity: Severity | None = None


class CaseScoringResponse(BaseModel):
    case_id: str
    measures: list[MeasureResultSchema]


class FlagSchema(BaseModel):
    flag_id: str
    case_id: str
    batch_id: str
    measure_id: str
    measure_name: str
    measure_source: str
    evidence: dict[str, Any]
    severity: Severity
    review_status: ReviewStatus
    review_notes: str | None
    reviewed_at: datetime | None
    created_at: datetime


class ReviewRequest(BaseModel):
    status: Literal["justified", "deviation_confirmed"]
    notes: str | None = None


class CqiReportResponse(BaseModel):
    report_id: str
    period: str
    batch_id: str | None
    case_count: int
    measures_scored: int
    pass_rate_by_measure: dict[str, float]
    flags_requiring_review: int
    benchmark_context: dict[str, Any]


class FlagReviewRecord(BaseModel):
    status: ReviewStatus
    notes: str | None
    reviewed_at: datetime
