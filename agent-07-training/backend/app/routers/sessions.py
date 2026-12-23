from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import scenario_generator, scoring_engine, session_engine
from app.db import get_session
from app.models_db import ScenarioRow, SessionRow
from app.schemas import DecideRequest, DecisionPointOut, FeedbackOut, SessionOut, StartSessionRequest

router = APIRouter()


async def _session_row_to_out(scenario_row: ScenarioRow, row: SessionRow) -> SessionOut:
    next_decision_point = None
    if row.status == "in_progress":
        raw_dp = scenario_row.decision_points[row.current_index]
        public = {k: v for k, v in raw_dp.items() if k not in ("recommended_choice", "note")}
        public["options"] = scenario_generator.shuffled_options(raw_dp, row.session_id)
        next_decision_point = DecisionPointOut(**public)
    return SessionOut(
        session_id=row.session_id,
        scenario_id=row.scenario_id,
        trainee_id=row.trainee_id,
        status=row.status,
        current_index=row.current_index,
        total_decision_points=len(scenario_row.decision_points),
        next_decision_point=next_decision_point,
        score_pct=row.score_pct,
        weakest_competency_area=row.weakest_competency_area,
        started_at=row.started_at,
        completed_at=row.completed_at,
    )


# Designed addition -- the spec's literal API contract has no session-creation
# route, but POST /v1/sessions/{session_id}/decide implies a session already
# exists. Nested under /v1/scenarios/{scenario_id}/sessions since it creates
# a session *for* a specific scenario.
@router.post("/v1/scenarios/{scenario_id}/sessions", response_model=SessionOut)
async def post_start_session(
    scenario_id: str, body: StartSessionRequest, session: AsyncSession = Depends(get_session)
) -> SessionOut:
    try:
        row = await session_engine.start_session(session, scenario_id, body.trainee_id)
    except session_engine.ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    scenario_row = await session_engine.get_scenario_row(session, scenario_id)
    return await _session_row_to_out(scenario_row, row)


@router.post("/v1/sessions/{session_id}/decide", response_model=SessionOut)
async def post_decide(
    session_id: str, body: DecideRequest, session: AsyncSession = Depends(get_session)
) -> SessionOut:
    try:
        row = await session_engine.decide(session, session_id, body.decision_point, body.choice)
    except session_engine.SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except session_engine.SessionAlreadyCompletedError:
        raise HTTPException(status_code=409, detail="Session already completed")
    except session_engine.DuplicateDecisionError:
        raise HTTPException(status_code=409, detail="Decision already recorded")
    except (session_engine.OutOfOrderDecisionError, session_engine.InvalidChoiceError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    scenario_row = await session_engine.get_scenario_row(session, row.scenario_id)
    return await _session_row_to_out(scenario_row, row)


@router.get("/v1/sessions/{session_id}/feedback", response_model=FeedbackOut)
async def get_session_feedback(session_id: str, session: AsyncSession = Depends(get_session)) -> FeedbackOut:
    try:
        feedback = await scoring_engine.get_feedback(session, session_id)
    except scoring_engine.SessionNotCompletedError:
        raise HTTPException(status_code=409, detail="Session not yet completed")
    if feedback is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return FeedbackOut(**feedback)
