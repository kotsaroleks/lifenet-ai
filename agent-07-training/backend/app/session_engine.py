"""Trainee session state machine: start -> decide (one decision point at a
time, in order) -> completed. This is the first multi-step, stateful,
order-enforced interaction in this PoC series -- every prior agent scores a
single-shot input."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import scoring_engine

from app.models_db import DecisionRow, ScenarioRow, SessionRow


class ScenarioNotFoundError(Exception):
    pass


class SessionNotFoundError(Exception):
    pass


class SessionAlreadyCompletedError(Exception):
    pass


class OutOfOrderDecisionError(Exception):
    pass


class InvalidChoiceError(Exception):
    pass


class DuplicateDecisionError(Exception):
    pass


def _new_session_id() -> str:
    return f"sess_{uuid.uuid4().hex[:8]}"


async def get_scenario_row(session: AsyncSession, scenario_id: str) -> ScenarioRow | None:
    result = await session.execute(select(ScenarioRow).where(ScenarioRow.scenario_id == scenario_id))
    return result.scalar_one_or_none()


async def get_session_row(session: AsyncSession, session_id: str) -> SessionRow | None:
    result = await session.execute(select(SessionRow).where(SessionRow.session_id == session_id))
    return result.scalar_one_or_none()


async def start_session(session: AsyncSession, scenario_id: str, trainee_id: str) -> SessionRow:
    scenario = await get_scenario_row(session, scenario_id)
    if scenario is None:
        raise ScenarioNotFoundError(scenario_id)

    row = SessionRow(
        session_id=_new_session_id(),
        scenario_id=scenario_id,
        trainee_id=trainee_id,
        status="in_progress",
        current_index=0,
    )
    session.add(row)
    await session.commit()
    return row


async def decide(session: AsyncSession, session_id: str, decision_point: str, choice: str) -> SessionRow:
    row = await get_session_row(session, session_id)
    if row is None:
        raise SessionNotFoundError(session_id)
    if row.status == "completed":
        raise SessionAlreadyCompletedError(session_id)

    scenario = await get_scenario_row(session, row.scenario_id)
    if any(dp["point_id"] == decision_point for dp in scenario.decision_points[: row.current_index]):
        raise DuplicateDecisionError(decision_point)
    expected_dp = scenario.decision_points[row.current_index]

    if decision_point != expected_dp["point_id"]:
        raise OutOfOrderDecisionError(f"expected {expected_dp['point_id']!r}, got {decision_point!r}")
    if choice not in expected_dp["options"]:
        raise InvalidChoiceError(f"{choice!r} is not among {expected_dp['options']!r}")

    recommended_choice = expected_dp["recommended_choice"]
    session.add(
        DecisionRow(
            session_id=session_id,
            decision_point=decision_point,
            trainee_choice=choice,
            recommended_choice=recommended_choice,
            is_correct=(choice == recommended_choice),
            competency_area=expected_dp["competency_area"],
        )
    )

    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise DuplicateDecisionError(decision_point)

    row.current_index += 1
    if row.current_index == len(scenario.decision_points):
        row.status = "completed"
        row.completed_at = datetime.now(timezone.utc)
        await scoring_engine.finalize_session(session, row)

    await session.commit()
    return row
