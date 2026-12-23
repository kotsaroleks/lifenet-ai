from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import scoring_engine
from app.case_generator import generate_batch
from app.db import get_session
from app.models_db import CaseRow
from app.schemas import (
    CaseScoringResponse,
    GenerateBatchRequest,
    GenerateBatchResponse,
    ImportCasesRequest,
    MeasureResultSchema,
)

router = APIRouter()


@router.post("/v1/cases/generate", response_model=GenerateBatchResponse)
async def generate_cases(
    payload: GenerateBatchRequest, session: AsyncSession = Depends(get_session)
) -> GenerateBatchResponse:
    """Demo convenience (not in the original spec): generates + imports a
    synthetic NEMSIS-shaped batch in one step, for the UI's "Load Demo Batch"
    button."""
    batch_id, cases = generate_batch(payload.batch_size)
    flags_created = await scoring_engine.import_cases(session, batch_id, cases)
    return GenerateBatchResponse(batch_id=batch_id, case_count=len(cases), flags_created=flags_created)


@router.post("/v1/cases/import", response_model=GenerateBatchResponse)
async def import_cases(
    payload: ImportCasesRequest, session: AsyncSession = Depends(get_session)
) -> GenerateBatchResponse:
    """Spec-fidelity path: bulk-load caller-supplied NEMSIS-shaped case JSON."""
    batch_id = payload.batch_id or f"batch_import_{uuid.uuid4().hex[:6]}"
    ids = [case.case_id for case in payload.cases]
    known = await session.execute(select(CaseRow.case_id).where(CaseRow.case_id.in_(ids)).limit(1))
    if len(set(ids)) != len(ids) or known.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="case_id already imported or repeated in this request")
    flags_created = await scoring_engine.import_cases(session, batch_id, payload.cases)
    return GenerateBatchResponse(batch_id=batch_id, case_count=len(payload.cases), flags_created=flags_created)


@router.get("/v1/cases/{case_id}/scoring", response_model=CaseScoringResponse)
async def get_case_scoring(case_id: str, session: AsyncSession = Depends(get_session)) -> CaseScoringResponse:
    result = await session.execute(select(CaseRow).where(CaseRow.case_id == case_id))
    row = result.scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="case not found")

    measure_case = scoring_engine.case_row_to_measure_case(row)
    results = scoring_engine.score_case_all(measure_case)
    return CaseScoringResponse(
        case_id=case_id,
        measures=[
            MeasureResultSchema(
                measure_id=r.measure_id,
                measure_name=r.measure_name,
                measure_source=r.measure_source,
                applicable=r.applicable,
                result=r.result,
                evidence=r.evidence,
                severity=r.severity,
            )
            for r in results
        ],
    )
