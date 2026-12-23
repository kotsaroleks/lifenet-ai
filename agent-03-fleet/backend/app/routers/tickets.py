from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import ticket_service
from app.db import get_session
from app.models_db import TicketRow
from app.schemas import Ticket

router = APIRouter()


def ticket_row_to_schema(row: TicketRow) -> Ticket:
    return Ticket(
        ticket_id=row.ticket_id,
        device_id=row.device_id,
        created_at=row.created_at,
        reason=row.reason,
        detail=row.detail,
        risk_score=row.risk_score,
        recommended_action=row.recommended_action,
        status=row.status,
        acknowledged_at=row.acknowledged_at,
    )


@router.get("/v1/tickets", response_model=list[Ticket])
async def list_tickets(status: str | None = None, session: AsyncSession = Depends(get_session)) -> list[Ticket]:
    rows = await ticket_service.list_tickets(session, status=status)
    return [ticket_row_to_schema(r) for r in rows]


@router.post("/v1/tickets/{ticket_id}/ack", response_model=Ticket)
async def acknowledge_ticket(ticket_id: str, session: AsyncSession = Depends(get_session)) -> Ticket:
    row = await ticket_service.acknowledge_ticket(session, ticket_id)
    if row is None:
        raise HTTPException(status_code=404, detail="ticket not found")
    await session.commit()
    return ticket_row_to_schema(row)
