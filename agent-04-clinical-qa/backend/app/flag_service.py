"""Deviation flag queue queries + physician review-status transitions.

Re-review is allowed (pending -> justified -> deviation_confirmed, or the
reverse) since a medical director may legitimately revise a prior call --
each review call simply overwrites status/notes/reviewed_at, no special
no-op branch needed.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models_db import DeviationFlagRow


async def list_flags(
    session: AsyncSession, status: str | None = None, batch_id: str | None = None
) -> list[DeviationFlagRow]:
    query = select(DeviationFlagRow).order_by(DeviationFlagRow.created_at.desc())
    if status:
        query = query.where(DeviationFlagRow.review_status == status)
    if batch_id:
        query = query.where(DeviationFlagRow.batch_id == batch_id)
    result = await session.execute(query)
    return list(result.scalars().all())


async def get_flag(session: AsyncSession, flag_id: str) -> DeviationFlagRow | None:
    result = await session.execute(select(DeviationFlagRow).where(DeviationFlagRow.flag_id == flag_id))
    return result.scalar_one_or_none()


async def review_flag(
    session: AsyncSession, flag_id: str, status: str, notes: str | None
) -> DeviationFlagRow | None:
    flag = await get_flag(session, flag_id)
    if flag is None:
        return None
    flag.review_status = status
    flag.review_notes = notes
    flag.reviewed_at = datetime.now(timezone.utc)
    await session.commit()
    return flag
