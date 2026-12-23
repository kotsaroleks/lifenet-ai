"""Auto-ticket creation (deduped on open tickets per device+reason) and the
acknowledge workflow -- mirrors the check-before-create pattern used by
Agent 01's alert_service.py and Agent 02's call_manager.py.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models_db import TicketRow

_REASON_DETAIL = {
    "battery_rul_risk": lambda ctx: (
        f"Estimated remaining useful life: {ctx['days_to_threshold']:.0f} days at current usage rate "
        f"(capacity {ctx['capacity_pct']:.1f}% of rated, trending toward 70% replacement threshold)."
    ),
    "self_test_failure": lambda ctx: (
        f"Self-test subsystem risk score {ctx['self_test_risk_score']:.2f} -- pattern consistent with "
        "elevated failure risk on the device's mechanical/sensor subsystem."
    ),
    "firmware_noncompliance": lambda ctx: (
        "Firmware is two or more versions behind current and is non-compliant."
    ),
}

_REASON_ACTION = {
    "battery_rul_risk": "Schedule battery replacement before next 72-hour shift block",
    "self_test_failure": "Pull unit for depot self-test diagnostic before next deployment",
    "firmware_noncompliance": "Schedule firmware update at next depot visit",
}


def _new_ticket_id() -> str:
    return f"svc_{uuid.uuid4().hex[:6]}"


async def is_already_covered(session: AsyncSession, device_id: str, reason: str) -> bool:
    """An open ticket covers the problem, and so does one acknowledged recently:
    the repair takes time and the telemetry keeps reporting it meanwhile."""
    snoozed_since = datetime.now(timezone.utc) - timedelta(hours=settings.ticket_snooze_hours)
    result = await session.execute(
        select(TicketRow.ticket_id)
        .where(
            TicketRow.device_id == device_id,
            TicketRow.reason == reason,
            or_(TicketRow.status == "open", TicketRow.acknowledged_at > snoozed_since),
        )
        .limit(1)
    )
    return result.scalar_one_or_none() is not None


async def maybe_create_ticket(
    session: AsyncSession, device_id: str, reason: str, context: dict, risk_score: float
) -> TicketRow | None:
    if await is_already_covered(session, device_id, reason):
        return None

    ticket = TicketRow(
        ticket_id=_new_ticket_id(),
        device_id=device_id,
        created_at=datetime.now(timezone.utc),
        reason=reason,
        detail=_REASON_DETAIL[reason](context),
        risk_score=risk_score,
        recommended_action=_REASON_ACTION[reason],
        status="open",
    )
    session.add(ticket)
    return ticket


async def acknowledge_ticket(session: AsyncSession, ticket_id: str) -> TicketRow | None:
    result = await session.execute(select(TicketRow).where(TicketRow.ticket_id == ticket_id))
    ticket = result.scalar_one_or_none()
    if ticket is None:
        return None
    if ticket.status != "acknowledged":
        ticket.status = "acknowledged"
        ticket.acknowledged_at = datetime.now(timezone.utc)
    return ticket


async def list_tickets(session: AsyncSession, status: str | None = None) -> list[TicketRow]:
    query = select(TicketRow).order_by(TicketRow.created_at.desc())
    if status:
        query = query.where(TicketRow.status == status)
    result = await session.execute(query)
    return list(result.scalars().all())
