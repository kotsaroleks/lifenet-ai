from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app import incident_service
from app.db import get_session
from app.schemas import IncidentOut

router = APIRouter()


@router.get("/v1/incidents", response_model=list[IncidentOut])
async def get_incidents(session: AsyncSession = Depends(get_session)) -> list[IncidentOut]:
    return await incident_service.list_incidents(session)


@router.get("/v1/incidents/{incident_id}", response_model=IncidentOut)
async def get_incident(incident_id: str, session: AsyncSession = Depends(get_session)) -> IncidentOut:
    row = await incident_service.get_incident(session, incident_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return row


@router.post("/v1/incidents/{incident_id}/ack", response_model=IncidentOut)
async def ack_incident(incident_id: str, request: Request, session: AsyncSession = Depends(get_session)) -> IncidentOut:
    row = await incident_service.ack_incident(session, incident_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    request.app.state.telemetry_producer.ack_cleared_guard(incident_id)
    return row
