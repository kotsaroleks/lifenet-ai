from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import call_manager
from app.db import get_session
from app.schemas import FieldEditRequest, PcrDraftResponse

router = APIRouter()


@router.get("/v1/calls/{call_id}/pcr-draft", response_model=PcrDraftResponse)
async def get_pcr_draft(call_id: str, session: AsyncSession = Depends(get_session)) -> PcrDraftResponse:
    try:
        call_row, draft_row = await call_manager.get_draft(session, call_id)
    except call_manager.CallNotFoundError:
        raise HTTPException(status_code=404, detail="call not found")
    return call_manager.build_draft_response(call_row, draft_row)


@router.post("/v1/calls/{call_id}/pcr-draft/field", response_model=PcrDraftResponse)
async def edit_field(
    call_id: str, payload: FieldEditRequest, session: AsyncSession = Depends(get_session)
) -> PcrDraftResponse:
    try:
        call_row, draft_row = await call_manager.edit_field(session, call_id, payload.element_id, payload.value)
    except call_manager.CallNotFoundError:
        raise HTTPException(status_code=404, detail="call not found")
    except call_manager.CallClosedError:
        raise HTTPException(status_code=409, detail="call is cleared and can no longer be changed")
    except call_manager.InvalidFieldError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return call_manager.build_draft_response(call_row, draft_row)
