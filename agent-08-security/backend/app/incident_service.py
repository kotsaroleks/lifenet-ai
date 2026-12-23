"""Escalation & Audit Service: persists DetectionService escalations into
IncidentRows with a full, timestamped audit trail."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.detection_service import EscalationResult
from app.models_db import IncidentRow


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_incident_id() -> str:
    return f"inc_{uuid.uuid4().hex[:8]}"


def _anomaly_window_str(escalation: EscalationResult) -> str:
    start = escalation.anomaly_window_start
    end = escalation.anomaly_window_end
    return f"{start.strftime('%H:%M:%S')} - {end.strftime('%H:%M:%S')}" if start and end else ""


async def create_incident(session: AsyncSession, escalation: EscalationResult) -> IncidentRow:
    now = _utcnow()
    row = IncidentRow(
        incident_id=_new_incident_id(),
        detected_at=now,
        anomaly_type=escalation.anomaly_type,
        source_pattern_refs=escalation.source_pattern_refs,
        affected_endpoints=escalation.affected_endpoints,
        confidence=escalation.confidence,
        evidence={
            "flows_analyzed": escalation.flows_analyzed,
            "anomalous_flows": escalation.anomalous_flows,
            "anomaly_window": _anomaly_window_str(escalation),
        },
        audit_trail=[
            {"time": now.isoformat(), "action": "incident_created", "actor": "detection_service"},
            {
                "time": now.isoformat(),
                "action": "notification_sent",
                "actor": "escalation_service",
                "target": "soc_dashboard",
            },
        ],
        status="open",
    )
    session.add(row)
    await session.commit()
    return row


async def append_evidence(session: AsyncSession, incident_id: str, escalation: EscalationResult) -> IncidentRow | None:
    row = await get_incident(session, incident_id)
    if row is None:
        return None

    now = _utcnow()
    row.anomaly_type = escalation.anomaly_type
    row.source_pattern_refs = escalation.source_pattern_refs
    row.affected_endpoints = escalation.affected_endpoints
    row.confidence = escalation.confidence
    row.evidence = {
        "flows_analyzed": escalation.flows_analyzed,
        "anomalous_flows": escalation.anomalous_flows,
        "anomaly_window": _anomaly_window_str(escalation),
    }
    row.audit_trail = [*row.audit_trail, {"time": now.isoformat(), "action": "evidence_updated", "actor": "detection_service"}]
    row.updated_at = now
    await session.commit()
    return row


async def ack_incident(session: AsyncSession, incident_id: str) -> IncidentRow | None:
    row = await get_incident(session, incident_id)
    if row is None:
        return None

    if row.status == "open":
        now = _utcnow()
        row.status = "acknowledged"
        row.audit_trail = [
            *row.audit_trail,
            {"time": now.isoformat(), "action": "incident_acknowledged", "actor": "soc_analyst"},
        ]
        row.updated_at = now
        await session.commit()
    return row


async def get_incident(session: AsyncSession, incident_id: str) -> IncidentRow | None:
    result = await session.execute(select(IncidentRow).where(IncidentRow.incident_id == incident_id))
    return result.scalar_one_or_none()


async def list_incidents(session: AsyncSession) -> list[IncidentRow]:
    result = await session.execute(select(IncidentRow).order_by(IncidentRow.detected_at.desc()))
    return list(result.scalars().all())
