from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.capacity_simulator import baseline_occupancy_pct, icu_beds_available
from app.models_db import HospitalRow

FIXTURE_PATH = Path(__file__).parent / "data" / "hospitals_denver_metro.json"


def _load_fixture() -> list[dict]:
    return json.loads(FIXTURE_PATH.read_text())


async def seed_if_empty(session: AsyncSession) -> None:
    existing = await session.execute(select(HospitalRow.facility_id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return

    for h in _load_fixture():
        starting_occupancy = round(baseline_occupancy_pct(h["bed_count"]), 1)
        session.add(
            HospitalRow(
                facility_id=h["facility_id"],
                name=h["name"],
                lat=h["lat"],
                lon=h["lon"],
                cms_overall_rating=h["cms_overall_rating"],
                has_emergency_department=h["has_emergency_department"],
                capabilities=h["capabilities"],
                bed_count=h["bed_count"],
                ed_occupancy_pct=starting_occupancy,
                icu_beds_available=icu_beds_available(h["bed_count"], starting_occupancy),
            )
        )
    await session.commit()


def hospital_row_to_dict(row: HospitalRow) -> dict:
    return {
        "facility_id": row.facility_id,
        "name": row.name,
        "lat": row.lat,
        "lon": row.lon,
        "cms_overall_rating": row.cms_overall_rating,
        "has_emergency_department": row.has_emergency_department,
        "capabilities": row.capabilities,
        "ed_occupancy_pct": row.ed_occupancy_pct,
        "icu_beds_available": row.icu_beds_available,
        "capacity_updated_at": row.capacity_updated_at,
    }


async def list_hospitals(session: AsyncSession) -> list[HospitalRow]:
    result = await session.execute(select(HospitalRow))
    return list(result.scalars().all())
