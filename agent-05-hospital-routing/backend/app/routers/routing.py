import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.geo import LatLon
from app.hospital_network import hospital_row_to_dict, list_hospitals
from app.schemas import RecommendRequest, RecommendResponse
from app.scoring_engine import NoEligibleHospitalError, recommend

router = APIRouter()


@router.post("/v1/routing/recommend", response_model=RecommendResponse)
async def post_recommend(
    body: RecommendRequest, session: AsyncSession = Depends(get_session)
) -> RecommendResponse:
    hospitals = [hospital_row_to_dict(row) for row in await list_hospitals(session)]
    if not hospitals:
        raise HTTPException(status_code=503, detail="Hospital network not seeded yet")

    origin = LatLon(body.location.lat, body.location.lon)
    try:
        result = await recommend(hospitals, origin, body.suspected_condition, settings.osrm_candidate_cap)
    except NoEligibleHospitalError:
        raise HTTPException(status_code=503, detail="No hospital with an emergency department")

    return RecommendResponse(
        request_id=f"route_{uuid.uuid4().hex[:8]}",
        patient_context={
            "suspected_condition": body.suspected_condition,
            "current_location": body.location,
        },
        candidates=[
            {
                "facility_id": c.facility_id,
                "name": c.name,
                "drive_time_min": c.drive_time_min,
                "route_source": c.route_source,
                "geometry": c.geometry,
                "capability_match": c.capability_label,
                "ed_occupancy_pct": c.ed_occupancy_pct,
                "score": c.score,
                "rank": c.rank,
            }
            for c in result["candidates"]
        ],
        recommendation=result["recommendation"],
        explain=result["explain"],
    )
