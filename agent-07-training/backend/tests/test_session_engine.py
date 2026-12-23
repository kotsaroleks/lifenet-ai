import random

import pytest

from app import session_engine
from app.models_db import ScenarioRow
from app.scenario_generator import generate_scenario


async def _seed_scenario(db_session, case_type="cardiac"):
    scenario = generate_scenario(case_type, None, random.Random(1))
    row = ScenarioRow(
        scenario_id=scenario.scenario_id,
        synthea_patient_ref=scenario.synthea_patient_ref,
        case_type=scenario.case_type,
        case_mix_weight_source=scenario.case_mix_weight_source,
        presentation=scenario.presentation,
        decision_points=scenario.decision_points,
    )
    db_session.add(row)
    await db_session.commit()
    return row


async def test_start_session_unknown_scenario_raises(db_session):
    with pytest.raises(session_engine.ScenarioNotFoundError):
        await session_engine.start_session(db_session, "scn_doesnotexist", "trainee_1")


async def test_start_session_happy_path(db_session):
    scenario = await _seed_scenario(db_session)
    session_row = await session_engine.start_session(db_session, scenario.scenario_id, "trainee_1")
    assert session_row.session_id.startswith("sess_")
    assert session_row.status == "in_progress"
    assert session_row.current_index == 0


async def test_decide_unknown_session_raises(db_session):
    with pytest.raises(session_engine.SessionNotFoundError):
        await session_engine.decide(db_session, "sess_doesnotexist", "dp_1", "12-lead ECG first")


async def test_decide_out_of_order_raises(db_session):
    scenario = await _seed_scenario(db_session)
    session_row = await session_engine.start_session(db_session, scenario.scenario_id, "trainee_1")
    with pytest.raises(session_engine.OutOfOrderDecisionError):
        await session_engine.decide(db_session, session_row.session_id, "dp_2", "Aspirin per protocol")


async def test_decide_invalid_choice_raises(db_session):
    scenario = await _seed_scenario(db_session)
    session_row = await session_engine.start_session(db_session, scenario.scenario_id, "trainee_1")
    with pytest.raises(session_engine.InvalidChoiceError):
        await session_engine.decide(db_session, session_row.session_id, "dp_1", "Some bogus option")


async def test_decide_through_all_points_completes_session(db_session):
    scenario = await _seed_scenario(db_session, "cardiac")
    session_row = await session_engine.start_session(db_session, scenario.scenario_id, "trainee_1")

    session_row = await session_engine.decide(db_session, session_row.session_id, "dp_1", "12-lead ECG first")
    assert session_row.status == "in_progress"
    assert session_row.current_index == 1

    session_row = await session_engine.decide(db_session, session_row.session_id, "dp_2", "Aspirin per protocol")
    assert session_row.status == "in_progress"

    session_row = await session_engine.decide(
        db_session, session_row.session_id, "dp_3", "PCI-capable facility, notify en route"
    )
    assert session_row.status == "completed"
    assert session_row.score_pct == 100.0
    assert session_row.completed_at is not None


async def test_decide_after_completion_raises(db_session):
    scenario = await _seed_scenario(db_session, "cardiac")
    session_row = await session_engine.start_session(db_session, scenario.scenario_id, "trainee_1")
    session_row = await session_engine.decide(db_session, session_row.session_id, "dp_1", "12-lead ECG first")
    session_row = await session_engine.decide(db_session, session_row.session_id, "dp_2", "Aspirin per protocol")
    session_row = await session_engine.decide(
        db_session, session_row.session_id, "dp_3", "PCI-capable facility, notify en route"
    )
    assert session_row.status == "completed"

    with pytest.raises(session_engine.SessionAlreadyCompletedError):
        await session_engine.decide(db_session, session_row.session_id, "dp_1", "12-lead ECG first")


async def test_partial_correct_answers_yield_partial_score(db_session):
    scenario = await _seed_scenario(db_session, "cardiac")
    session_row = await session_engine.start_session(db_session, scenario.scenario_id, "trainee_2")
    await session_engine.decide(db_session, session_row.session_id, "dp_1", "Full set of vitals first")  # wrong
    await session_engine.decide(db_session, session_row.session_id, "dp_2", "Aspirin per protocol")  # right
    session_row = await session_engine.decide(
        db_session, session_row.session_id, "dp_3", "Nearest hospital regardless of PCI capability"
    )  # wrong
    assert session_row.status == "completed"
    assert abs(session_row.score_pct - (100 / 3)) < 0.1
