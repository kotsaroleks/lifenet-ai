from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class LineItemOut(BaseModel):
    hcpcs_code: str
    description: str
    quantity: float | None
    allowed_amount_usd: float
    fee_schedule_year: int
    source_nemsis_field: str
    mileage_source: Literal["estimated"] | None


class DenialRiskFlagOut(BaseModel):
    carc_category: str
    detail: str
    risk: Literal["low", "medium", "high"]


class ClaimOut(BaseModel):
    claim_id: str
    call_id: str
    requested_call_id: str | None
    pcr_source: Literal["agent02_live", "synthetic"]
    line_items: list[LineItemOut]
    total_allowed_usd: float
    denial_risk_flags: list[DenialRiskFlagOut]
    status: Literal["ready_for_review", "approved", "needs_documentation"]
    review_notes: str | None
    reviewed_at: datetime | None
    created_at: datetime


class ReviewRequest(BaseModel):
    action: Literal["approve", "hold"]
    notes: str | None = None


class FeeScheduleEntryOut(BaseModel):
    hcpcs_code: str
    description: str
    rate_type: Literal["flat", "per_mile"]
    allowed_amount_usd: float
    fee_schedule_year: int
    contractor: str
    locality: str
    gpci: float
