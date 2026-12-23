from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connection_manager import connection_manager
from app.models_db import AlertReviewRow, AlertRow
from app.schemas import Alert, ExplainFlags, PatientSnapshot, ReviewRecord
from app.triage_engine import TriageResult


def new_alert_id() -> str:
    return f"al_{uuid.uuid4().hex[:8]}"


def _as_utc(value: datetime | None) -> datetime | None:
    """SQLite has no timezone-aware storage, so datetimes round-trip through
    the DB as naive -- but everything we store is UTC by construction (see
    datetime.now(timezone.utc) at write time). Re-attach that here so JSON
    serialization emits an explicit UTC offset the frontend can parse
    correctly, instead of a naive string it would misinterpret as local time.
    """
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=timezone.utc)


def _row_to_alert(row: AlertRow) -> Alert:
    return Alert(
        alert_id=row.alert_id,
        run_id=row.run_id,
        generated_at=_as_utc(row.generated_at),
        suspected_condition=row.suspected_condition,
        confidence=row.confidence,
        eta_minutes=row.eta_minutes,
        patient_snapshot=PatientSnapshot(**row.patient_snapshot),
        recommended_pathway=row.recommended_pathway,
        reviewer_status=row.reviewer_status,
        reviewer_notes=row.reviewer_notes,
        explain=ExplainFlags(**row.explain),
        reviewed_at=_as_utc(row.reviewed_at),
    )


async def create_alert(
    session: AsyncSession,
    run_id: str,
    patient_snapshot: dict,
    eta_minutes: int,
    result: TriageResult,
) -> Alert:
    row = AlertRow(
        alert_id=new_alert_id(),
        run_id=run_id,
        generated_at=datetime.now(timezone.utc),
        suspected_condition=result.suspected_condition,
        confidence=round(result.confidence, 3),
        eta_minutes=eta_minutes,
        patient_snapshot=patient_snapshot,
        recommended_pathway=result.recommended_pathway,
        reviewer_status="pending",
        explain={"ecg_flags": result.ecg_flags, "vitals_flags": result.vitals_flags},
    )
    session.add(row)
    await session.commit()

    alert = _row_to_alert(row)
    await connection_manager.broadcast_to_dashboard(alert.model_dump(mode="json"))
    return alert


async def get_reviews(session: AsyncSession, alert_id: str) -> list[ReviewRecord]:
    result = await session.execute(
        select(AlertReviewRow).where(AlertReviewRow.alert_id == alert_id).order_by(AlertReviewRow.review_id)
    )
    return [
        ReviewRecord(
            action=r.action,
            notes=r.notes,
            suspected_condition=r.suspected_condition,
            recommended_pathway=r.recommended_pathway,
            reviewed_at=_as_utc(r.reviewed_at),
        )
        for r in result.scalars().all()
    ]


async def get_alert_by_run(session: AsyncSession, run_id: str) -> Alert | None:
    result = await session.execute(select(AlertRow).where(AlertRow.run_id == run_id))
    row = result.scalar_one_or_none()
    return _row_to_alert(row) if row else None


async def get_alert(session: AsyncSession, alert_id: str) -> AlertRow | None:
    result = await session.execute(select(AlertRow).where(AlertRow.alert_id == alert_id))
    return result.scalar_one_or_none()


async def get_recent_alerts(session: AsyncSession, limit: int = 20) -> list[Alert]:
    result = await session.execute(
        select(AlertRow).order_by(AlertRow.generated_at.desc()).limit(limit)
    )
    rows = result.scalars().all()
    return [_row_to_alert(row) for row in rows]


_STATUS_BY_ACTION = {"accept": "accepted", "edit": "edited", "reject": "rejected"}


async def review_alert(
    session: AsyncSession,
    alert_id: str,
    action: str,
    notes: str | None,
    suspected_condition: str | None = None,
    recommended_pathway: str | None = None,
) -> Alert | None:
    row = await get_alert(session, alert_id)
    if row is None:
        return None

    row.reviewer_status = _STATUS_BY_ACTION[action]
    row.reviewer_notes = notes
    row.reviewed_at = datetime.now(timezone.utc)
    if action == "edit":
        if suspected_condition:
            row.suspected_condition = suspected_condition
        if recommended_pathway:
            row.recommended_pathway = recommended_pathway

    session.add(
        AlertReviewRow(
            alert_id=alert_id,
            action=action,
            notes=notes,
            suspected_condition=row.suspected_condition,
            recommended_pathway=row.recommended_pathway,
            reviewed_at=row.reviewed_at,
        )
    )
    await session.commit()

    alert = _row_to_alert(row)
    await connection_manager.broadcast_to_dashboard(alert.model_dump(mode="json"))
    return alert
