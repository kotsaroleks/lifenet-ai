import random

import pytest

from app import scoring_engine, session_engine
from app.models_db import ScenarioRow
from app.scenario_generator import generate_scenario


async def _seed_scenario(db_session, case_type):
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


async def _run_full_session(db_session, scenario_row, trainee_id, choices: list[str]):
    session_row = await session_engine.start_session(db_session, scenario_row.scenario_id, trainee_id)
    for dp, choice in zip(scenario_row.decision_points, choices):
        session_row = await session_engine.decide(db_session, session_row.session_id, dp["point_id"], choice)
    return session_row


async def test_weakest_competency_area_none_with_no_history(db_session):
    result = await scoring_engine.weakest_competency_area_for_trainee(db_session, "trainee_never_played")
    assert result is None


async def test_weakest_competency_area_picks_lowest_pass_rate(db_session):
    cardiac = await _seed_scenario(db_session, "cardiac")
    trauma = await _seed_scenario(db_session, "trauma")

    # trainee_3: perfect on cardiac, all-wrong on trauma -> trauma is weakest
    await _run_full_session(
        db_session, cardiac, "trainee_3",
        ["12-lead ECG first", "Aspirin per protocol", "PCI-capable facility, notify en route"],
    )
    await _run_full_session(
        db_session, trauma, "trainee_3",
        ["Approach and treat immediately", "Supplemental O2 and reassess in 5 minutes", "Continued direct pressure indefinitely"],
    )

    weakest = await scoring_engine.weakest_competency_area_for_trainee(db_session, "trainee_3")
    assert weakest == "Trauma"


async def test_get_feedback_unknown_session_returns_none(db_session):
    result = await scoring_engine.get_feedback(db_session, "sess_doesnotexist")
    assert result is None


async def test_get_feedback_not_yet_completed_raises(db_session):
    cardiac = await _seed_scenario(db_session, "cardiac")
    session_row = await session_engine.start_session(db_session, cardiac.scenario_id, "trainee_4")
    with pytest.raises(scoring_engine.SessionNotCompletedError):
        await scoring_engine.get_feedback(db_session, session_row.session_id)


async def test_get_feedback_completed_session_has_citations_and_notes(db_session):
    cardiac = await _seed_scenario(db_session, "cardiac")
    session_row = await _run_full_session(
        db_session, cardiac, "trainee_5",
        ["Full set of vitals first", "Aspirin per protocol", "PCI-capable facility, notify en route"],
    )
    feedback = await scoring_engine.get_feedback(db_session, session_row.session_id)
    assert feedback["session_id"] == session_row.session_id
    assert feedback["score_pct"] == session_row.score_pct
    assert len(feedback["feedback"]) == 3

    dp1 = feedback["feedback"][0]
    assert dp1["decision_point"] == "dp_1"
    assert dp1["trainee_choice"] == "Full set of vitals first"
    assert dp1["recommended_choice"] == "12-lead ECG first"
    assert "National EMS Education Standards" in dp1["citation"]
    assert dp1["note"].strip() != ""
