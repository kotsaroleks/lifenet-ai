from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import call_manager
from app.db import get_session
from app.schemas import (
    ClearCallResponse,
    CompletenessReport,
    PcrDraftResponse,
    SpanModel,
    StartCallRequest,
    StartCallResponse,
    SubmitTranscriptRequest,
)

router = APIRouter()


@router.post("/v1/calls/start", response_model=StartCallResponse)
async def start_call(
    payload: StartCallRequest, session: AsyncSession = Depends(get_session)
) -> StartCallResponse:
    """Demo convenience, not in the original spec's API contract: renders a
    scenario transcript, parses it, and drafts the PCR in one step -- since
    generating and "submitting" a transcript are the same action for this
    templated-data PoC."""
    try:
        call_row, _draft_row = await call_manager.start_call(
            session, payload.scenario_template, payload.patient_ref, payload.vitals_timeline_ref
        )
    except call_manager.UnknownScenarioError:
        raise HTTPException(status_code=400, detail="unknown scenario_template")
    except call_manager.UnknownPatientError:
        raise HTTPException(status_code=400, detail="unknown patient_ref")

    return StartCallResponse(
        call_id=call_row.call_id,
        unit_id=call_row.unit_id,
        transcript=call_row.transcript,
        spans=[SpanModel(**span) for span in call_row.spans],
    )


@router.post("/v1/calls/{call_id}/transcript", response_model=PcrDraftResponse)
async def submit_transcript(
    call_id: str, payload: SubmitTranscriptRequest, session: AsyncSession = Depends(get_session)
) -> PcrDraftResponse:
    try:
        call_row, draft_row = await call_manager.submit_transcript(session, call_id, payload.transcript)
    except call_manager.CallNotFoundError:
        raise HTTPException(status_code=404, detail="call not found")
    except call_manager.CallClosedError:
        raise HTTPException(status_code=409, detail="call is cleared and can no longer be changed")
    return call_manager.build_draft_response(call_row, draft_row)


@router.post("/v1/calls/{call_id}/clear", response_model=ClearCallResponse)
async def clear_call(call_id: str, session: AsyncSession = Depends(get_session)) -> ClearCallResponse:
    try:
        call_row, completeness = await call_manager.clear_call(session, call_id)
    except call_manager.CallNotFoundError:
        raise HTTPException(status_code=404, detail="call not found")

    if call_row.status != "cleared":
        raise HTTPException(status_code=409, detail=completeness)

    return ClearCallResponse(
        call_id=call_row.call_id,
        status=call_row.status,
        completeness=CompletenessReport(**completeness),
    )
