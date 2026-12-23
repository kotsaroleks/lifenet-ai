from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import claim_assembly, pcr_source
from app.db import get_session
from app.models_db import ClaimRow
from app.schemas import ClaimOut, ReviewRequest

router = APIRouter()


def _row_to_out(row: ClaimRow) -> ClaimOut:
    return ClaimOut(
        claim_id=row.claim_id,
        call_id=row.call_id,
        requested_call_id=row.requested_call_id,
        pcr_source=row.pcr_source,
        line_items=row.line_items,
        total_allowed_usd=row.total_allowed_usd,
        denial_risk_flags=row.denial_risk_flags,
        status=row.status,
        review_notes=row.review_notes,
        reviewed_at=row.reviewed_at,
        created_at=row.created_at,
    )


@router.post("/v1/claims/from-call/{call_id}", response_model=ClaimOut)
async def post_claim_from_call(call_id: str, session: AsyncSession = Depends(get_session)) -> ClaimOut:
    try:
        row = await claim_assembly.assemble_claim(session, call_id)
    except pcr_source.CallNotFoundError:
        raise HTTPException(status_code=404, detail="Agent 02 has no call with this id")
    except pcr_source.CallNotClearedError:
        raise HTTPException(status_code=409, detail="The call is not cleared yet")
    except pcr_source.PcrSourceUnavailableError:
        raise HTTPException(status_code=502, detail="Agent 02 is unreachable")
    return _row_to_out(row)


@router.get("/v1/claims/{claim_id}", response_model=ClaimOut)
async def get_claim(claim_id: str, session: AsyncSession = Depends(get_session)) -> ClaimOut:
    row = await claim_assembly.get_claim(session, claim_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return _row_to_out(row)


@router.post("/v1/claims/{claim_id}/review", response_model=ClaimOut)
async def post_claim_review(
    claim_id: str, body: ReviewRequest, session: AsyncSession = Depends(get_session)
) -> ClaimOut:
    try:
        row = await claim_assembly.review_claim(session, claim_id, body.action, body.notes)
    except claim_assembly.ClaimFinalError:
        raise HTTPException(status_code=409, detail="The claim is already approved")
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return _row_to_out(row)
