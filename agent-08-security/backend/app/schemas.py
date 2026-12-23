from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

AttackCategoryIn = Literal["dos", "probe", "r2l", "u2r"]


class InjectAttackRequest(BaseModel):
    category: AttackCategoryIn


class EvidenceOut(BaseModel):
    flows_analyzed: int
    anomalous_flows: int
    anomaly_window: str


class AuditTrailEntryOut(BaseModel):
    time: str
    action: str
    actor: str
    target: str | None = None


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    incident_id: str
    detected_at: datetime
    anomaly_type: str
    source_pattern_refs: list[str]
    affected_endpoints: list[str]
    confidence: float
    evidence: EvidenceOut
    audit_trail: list[AuditTrailEntryOut]
    status: Literal["open", "acknowledged"]
    updated_at: datetime | None = None
