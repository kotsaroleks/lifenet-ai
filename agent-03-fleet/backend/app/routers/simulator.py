from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app import fleet_simulator
from app.db import get_session
from app.routers.tickets import ticket_row_to_schema
from app.schemas import TickResult

router = APIRouter()


@router.post("/v1/simulator/tick", response_model=TickResult)
async def tick(session: AsyncSession = Depends(get_session)) -> TickResult:
    await fleet_simulator.seed_fleet_if_empty(session)
    summaries, new_tickets = await fleet_simulator.tick_all_devices(session)
    tick_number = await fleet_simulator.current_tick_number(session)

    status_counts = {"green": 0, "amber": 0, "red": 0}
    for summary in summaries:
        status_counts[summary["status"]] += 1

    return TickResult(
        tick_number=tick_number,
        devices_updated=len(summaries),
        new_tickets=[ticket_row_to_schema(t) for t in new_tickets],
        status_counts=status_counts,
    )
