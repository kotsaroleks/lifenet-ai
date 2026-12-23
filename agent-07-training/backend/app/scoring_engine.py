"""Scoring + feedback assembly for a completed session.

`weakest_competency_area` is deliberately read as a **historical, cross-
session** aggregate for the trainee (not just the session that just
completed) -- grouping every DecisionRow the trainee has ever answered by
competency_area, lowest pass-rate wins (ties: highest attempt count, then
alphabetical for determinism). A single-session field would just restate
that session's own worst answer; making it historical is what makes
`case_mix.py`'s personalization rule meaningful."""

from __future__ import annotations

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models_db import DecisionRow, ScenarioRow, SessionRow


class SessionNotCompletedError(Exception):
    pass


async def finalize_session(session: AsyncSession, session_row: SessionRow) -> None:
    result = await session.execute(select(DecisionRow).where(DecisionRow.session_id == session_row.session_id))
    decisions = result.scalars().all()
    total = len(decisions)
    correct = sum(1 for d in decisions if d.is_correct)
    session_row.score_pct = round(100 * correct / total, 1) if total else 0.0
    session_row.weakest_competency_area = await weakest_competency_area_for_trainee(session, session_row.trainee_id)


async def weakest_competency_area_for_trainee(session: AsyncSession, trainee_id: str) -> str | None:
    result = await session.execute(
        select(DecisionRow.competency_area, DecisionRow.is_correct)
        .join(SessionRow, DecisionRow.session_id == SessionRow.session_id)
        .where(SessionRow.trainee_id == trainee_id)
    )
    rows = result.all()
    if not rows:
        return None

    totals: dict[str, int] = defaultdict(int)
    corrects: dict[str, int] = defaultdict(int)
    for competency_area, is_correct in rows:
        totals[competency_area] += 1
        if is_correct:
            corrects[competency_area] += 1

    def sort_key(area: str) -> tuple[float, int, str]:
        pass_rate = corrects[area] / totals[area]
        return (pass_rate, -totals[area], area)

    return min(totals.keys(), key=sort_key)


async def get_feedback(session: AsyncSession, session_id: str) -> dict | None:
    result = await session.execute(select(SessionRow).where(SessionRow.session_id == session_id))
    session_row = result.scalar_one_or_none()
    if session_row is None:
        return None
    if session_row.status != "completed":
        raise SessionNotCompletedError(session_id)

    scenario_result = await session.execute(
        select(ScenarioRow).where(ScenarioRow.scenario_id == session_row.scenario_id)
    )
    scenario_row = scenario_result.scalar_one_or_none()
    dp_by_id = {dp["point_id"]: dp for dp in scenario_row.decision_points}

    decisions_result = await session.execute(
        select(DecisionRow).where(DecisionRow.session_id == session_id).order_by(DecisionRow.answered_at)
    )
    decisions = decisions_result.scalars().all()

    feedback = [
        {
            "decision_point": d.decision_point,
            "trainee_choice": d.trainee_choice,
            "recommended_choice": d.recommended_choice,
            "citation": dp_by_id[d.decision_point]["protocol_reference"],
            "note": dp_by_id[d.decision_point]["note"],
        }
        for d in decisions
    ]

    return {
        "session_id": session_row.session_id,
        "trainee_id": session_row.trainee_id,
        "scenario_id": session_row.scenario_id,
        "score_pct": session_row.score_pct,
        "feedback": feedback,
        "weakest_competency_area": session_row.weakest_competency_area,
    }
