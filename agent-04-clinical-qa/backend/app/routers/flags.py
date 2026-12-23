from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import flag_service
from app.db import get_session
from app.models_db import DeviationFlagRow
from app.schemas import FlagReviewRecord, FlagSchema, ReviewRequest

router = APIRouter()


def flag_row_to_schema(row: DeviationFlagRow) -> FlagSchema:
    return FlagSchema(
        flag_id=row.flag_id,
        case_id=row.case_id,
        batch_id=row.batch_id,
        measure_id=row.measure_id,
        measure_name=row.measure_name,
        measure_source=row.measure_source,
        evidence=row.evidence,
        severity=row.severity,
        review_status=row.review_status,
        review_notes=row.review_notes,
        reviewed_at=row.reviewed_at,
        created_at=row.created_at,
    )


@router.get("/v1/flags", response_model=list[FlagSchema])
async def list_flags(
    status: str | None = None, batch_id: str | None = None, session: AsyncSession = Depends(get_session)
) -> list[FlagSchema]:
    rows = await flag_service.list_flags(session, status=status, batch_id=batch_id)
    return [flag_row_to_schema(r) for r in rows]


@router.post("/v1/flags/{flag_id}/review", response_model=FlagSchema)
async def review_flag(
    flag_id: str, payload: ReviewRequest, session: AsyncSession = Depends(get_session)
) -> FlagSchema:
    row = await flag_service.review_flag(session, flag_id, payload.status, payload.notes)
    if row is None:
        raise HTTPException(status_code=404, detail="flag not found")
    return flag_row_to_schema(row)


@router.get("/v1/flags/{flag_id}/reviews", response_model=list[FlagReviewRecord])
async def list_reviews(flag_id: str, session: AsyncSession = Depends(get_session)) -> list[FlagReviewRecord]:
    if await flag_service.get_flag(session, flag_id) is None:
        raise HTTPException(status_code=404, detail="flag_id not found")
    rows = await flag_service.list_reviews(session, flag_id)
    return [FlagReviewRecord(status=r.status, notes=r.notes, reviewed_at=r.reviewed_at) for r in rows]
