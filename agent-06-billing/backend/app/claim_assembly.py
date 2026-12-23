"""Orchestrates PCR retrieval, HCPCS extraction, fee-schedule pricing, and
denial-risk evaluation into one persisted, claim-ready ClaimRow."""

from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import denial_risk_engine, fee_schedule, hcpcs_mapper, pcr_source
from app.models_db import ClaimReviewRow, ClaimRow


class ClaimFinalError(Exception):
    pass


async def _live_claim_for(session: AsyncSession, call_id: str) -> ClaimRow | None:
    result = await session.execute(
        select(ClaimRow).where(ClaimRow.call_id == call_id, ClaimRow.pcr_source == "agent02_live").limit(1)
    )
    return result.scalar_one_or_none()


async def assemble_claim(session: AsyncSession, requested_call_id: str | None) -> ClaimRow:
    call_id = pcr_source.explicit_call_id(requested_call_id)
    if call_id is not None:
        existing = await _live_claim_for(session, call_id)
        if existing is not None:
            return existing

    pcr = await pcr_source.get_pcr(requested_call_id)
    extracted_items = hcpcs_mapper.extract_line_items(pcr.nemsis_elements, pcr.call_id)

    line_items: list[dict] = []
    total = 0.0
    for item in extracted_items:
        priced = fee_schedule.price(item.hcpcs_code, item.quantity)
        if priced is None:
            continue  # every code the mapper emits is in the fixture; defensive only
        total += priced.allowed_amount_usd
        line_items.append(
            {
                "hcpcs_code": item.hcpcs_code,
                "description": item.description,
                "quantity": item.quantity,
                "allowed_amount_usd": priced.allowed_amount_usd,
                "fee_schedule_year": priced.fee_schedule_year,
                "source_nemsis_field": item.source_nemsis_field,
                "mileage_source": item.mileage_source,
            }
        )

    flags = denial_risk_engine.evaluate_denial_risk(extracted_items, pcr.completeness)

    row = ClaimRow(
        claim_id=f"claim_{uuid.uuid4().hex[:8]}",
        call_id=pcr.call_id,
        requested_call_id=pcr.requested_call_id,
        pcr_source=pcr.source,
        line_items=line_items,
        total_allowed_usd=round(total, 2),
        denial_risk_flags=[asdict(f) for f in flags],
        status="ready_for_review",
    )
    session.add(row)
    try:
        await session.commit()
    except IntegrityError:
        # A concurrent request claimed this call first.
        await session.rollback()
        existing = await _live_claim_for(session, pcr.call_id)
        if existing is None:
            raise
        return existing
    return row


async def get_claim(session: AsyncSession, claim_id: str) -> ClaimRow | None:
    result = await session.execute(select(ClaimRow).where(ClaimRow.claim_id == claim_id))
    return result.scalar_one_or_none()


async def review_claim(session: AsyncSession, claim_id: str, action: str, notes: str | None) -> ClaimRow | None:
    row = await get_claim(session, claim_id)
    if row is None:
        return None
    if row.status == "approved":
        raise ClaimFinalError(claim_id)
    row.status = "approved" if action == "approve" else "needs_documentation"
    row.review_notes = notes
    row.reviewed_at = datetime.now(timezone.utc)
    session.add(ClaimReviewRow(claim_id=claim_id, action=action, notes=notes, reviewed_at=row.reviewed_at))
    await session.commit()
    return row
