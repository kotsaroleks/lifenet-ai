from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import cohort_service
from app.db import get_session
from app.schemas import CohortSummaryOut

router = APIRouter()


@router.get("/v1/cohort/{cohort_id}/summary", response_model=CohortSummaryOut)
async def get_cohort_summary(cohort_id: str, session: AsyncSession = Depends(get_session)) -> CohortSummaryOut:
    summary = await cohort_service.get_summary(session, cohort_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Unknown cohort")
    return CohortSummaryOut(**summary)
