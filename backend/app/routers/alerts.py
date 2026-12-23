from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import alert_service
from app.db import get_session
from app.schemas import Alert, ReviewRecord, ReviewRequest

router = APIRouter()


@router.get("/v1/alerts/{run_id}", response_model=Alert)
async def get_alert_for_run(run_id: str, session: AsyncSession = Depends(get_session)) -> Alert:
    alert = await alert_service.get_alert_by_run(session, run_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="no alert for this run yet")
    return alert


@router.post("/v1/alerts/{alert_id}/review", response_model=Alert)
async def review_alert(
    alert_id: str, payload: ReviewRequest, session: AsyncSession = Depends(get_session)
) -> Alert:
    alert = await alert_service.review_alert(
        session,
        alert_id=alert_id,
        action=payload.action,
        notes=payload.notes,
        suspected_condition=payload.suspected_condition,
        recommended_pathway=payload.recommended_pathway,
    )
    if alert is None:
        raise HTTPException(status_code=404, detail="alert not found")
    return alert


@router.get("/v1/alerts/{alert_id}/reviews", response_model=list[ReviewRecord])
async def get_alert_reviews(alert_id: str, session: AsyncSession = Depends(get_session)) -> list[ReviewRecord]:
    if await alert_service.get_alert(session, alert_id) is None:
        raise HTTPException(status_code=404, detail="alert not found")
    return await alert_service.get_reviews(session, alert_id)
