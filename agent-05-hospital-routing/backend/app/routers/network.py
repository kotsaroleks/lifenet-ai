from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.hospital_network import list_hospitals
from app.models_db import CapacityHistoryRow, HospitalRow
from app.schemas import CapacityHistoryPointOut, HospitalOut

router = APIRouter()


@router.get("/v1/network/hospitals", response_model=list[HospitalOut])
async def get_hospitals(session: AsyncSession = Depends(get_session)) -> list[HospitalOut]:
    rows = await list_hospitals(session)
    return [
        HospitalOut(
            facility_id=row.facility_id,
            name=row.name,
            lat=row.lat,
            lon=row.lon,
            cms_overall_rating=row.cms_overall_rating,
            has_emergency_department=row.has_emergency_department,
            capabilities=row.capabilities,
            simulated_capacity={
                "ed_occupancy_pct": row.ed_occupancy_pct,
                "icu_beds_available": row.icu_beds_available,
                "updated_at": row.capacity_updated_at,
            },
        )
        for row in rows
    ]


@router.get("/v1/network/hospitals/{facility_id}/capacity-history", response_model=list[CapacityHistoryPointOut])
async def get_capacity_history(
    facility_id: str, session: AsyncSession = Depends(get_session)
) -> list[CapacityHistoryPointOut]:
    exists = await session.execute(select(HospitalRow.facility_id).where(HospitalRow.facility_id == facility_id))
    if exists.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Hospital not found")

    result = await session.execute(
        select(CapacityHistoryRow)
        .where(CapacityHistoryRow.facility_id == facility_id)
        .order_by(CapacityHistoryRow.tick_number)
    )
    rows = result.scalars().all()
    return [
        CapacityHistoryPointOut(
            tick_number=r.tick_number,
            ed_occupancy_pct=r.ed_occupancy_pct,
            icu_beds_available=r.icu_beds_available,
            timestamp=r.timestamp,
        )
        for r in rows
    ]
