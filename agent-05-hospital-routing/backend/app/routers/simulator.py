from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.capacity_simulator import tick_all_hospitals
from app.db import get_session
from app.schemas import TickResponse

router = APIRouter()


@router.post("/v1/simulator/tick", response_model=TickResponse)
async def post_tick(session: AsyncSession = Depends(get_session)) -> TickResponse:
    tick_number, summaries = await tick_all_hospitals(session)
    return TickResponse(tick_number=tick_number, hospitals=summaries)
