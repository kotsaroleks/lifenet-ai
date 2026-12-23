"""Scoring Engine: runs the full Measure Rule Library against a case and
persists one DeviationFlagRow per FAILing, applicable measure instance --
zero rows for PASS or not-applicable measures.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.measure_library import MEASURE_REGISTRY, Case, MeasureResult, not_applicable
from app.models_db import CaseRow, DeviationFlagRow


class CaseLike(Protocol):
    case_id: str
    chief_complaint: str
    impression: str
    times: dict
    procedures: list
    medications: list


def score_case_all(case: Case) -> list[MeasureResult]:
    """Runs every registered measure against a case, marking non-applicable
    measures explicitly rather than omitting them -- so a reviewer can see
    exactly why, e.g., stroke measures don't apply to a STEMI case."""
    results = []
    for measure in MEASURE_REGISTRY:
        results.append(measure.score(case) if measure.applies(case) else not_applicable(measure))
    return results


def _new_flag_id() -> str:
    return f"flag_{uuid.uuid4().hex[:8]}"


async def persist_flags(
    session: AsyncSession, case_id: str, batch_id: str, results: list[MeasureResult]
) -> list[DeviationFlagRow]:
    flags = []
    for result in results:
        if not result.applicable or result.result != "FAIL":
            continue
        flag = DeviationFlagRow(
            flag_id=_new_flag_id(),
            case_id=case_id,
            batch_id=batch_id,
            measure_id=result.measure_id,
            measure_name=result.measure_name,
            measure_source=result.measure_source,
            evidence=result.evidence,
            severity=result.severity or "review_recommended",
            review_status="pending",
            created_at=datetime.now(timezone.utc),
        )
        session.add(flag)
        flags.append(flag)
    return flags


def case_row_to_measure_case(row: CaseRow) -> Case:
    return Case(
        case_id=row.case_id,
        chief_complaint=row.chief_complaint,
        impression=row.impression,
        times=row.times,
        procedures=row.procedures,
        medications=row.medications,
    )


async def import_cases(session: AsyncSession, batch_id: str, cases: list[CaseLike]) -> int:
    """Persists a CaseRow per case and scores+flags it. `cases` may be
    `GeneratedCase` instances (from case_generator) or any object exposing
    the same fields (e.g. the caller-supplied spec-fidelity import path) --
    both are scored identically."""
    flags_created = 0
    for gc in cases:
        session.add(
            CaseRow(
                case_id=gc.case_id,
                batch_id=batch_id,
                chief_complaint=gc.chief_complaint,
                impression=gc.impression,
                times=gc.times,
                procedures=gc.procedures,
                medications=gc.medications,
                created_at=datetime.now(timezone.utc),
            )
        )

        measure_case = Case(
            case_id=gc.case_id,
            chief_complaint=gc.chief_complaint,
            impression=gc.impression,
            times=gc.times,
            procedures=gc.procedures,
            medications=gc.medications,
        )
        results = score_case_all(measure_case)
        flags = await persist_flags(session, gc.case_id, batch_id, results)
        flags_created += len(flags)

    await session.commit()
    return flags_created
