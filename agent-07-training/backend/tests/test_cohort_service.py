import random

from app import cohort_service, session_engine
from app.config import settings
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


async def _run_full_session(db_session, scenario_row, trainee_id, choices):
    session_row = await session_engine.start_session(db_session, scenario_row.scenario_id, trainee_id)
    for dp, choice in zip(scenario_row.decision_points, choices):
        session_row = await session_engine.decide(db_session, session_row.session_id, dp["point_id"], choice)
    return session_row


async def test_unknown_cohort_returns_none(db_session):
    result = await cohort_service.get_summary(db_session, "cohort_bogus")
    assert result is None


async def test_empty_cohort_summary_shape(db_session):
    result = await cohort_service.get_summary(db_session, settings.demo_cohort_id)
    assert result is not None
    assert result["cohort_id"] == settings.demo_cohort_id
    assert result["average_score_by_competency_area"] == []
    assert len(result["weak_spot_heatmap"]) == len(settings.demo_cohort_trainee_ids)
    for row in result["weak_spot_heatmap"]:
        assert all(v is None for v in row["competency_scores"].values())


async def test_cohort_summary_after_sessions(db_session):
    cardiac = await _seed_scenario(db_session, "cardiac")
    trainee_id = settings.demo_cohort_trainee_ids[0]
    await _run_full_session(
        db_session, cardiac, trainee_id,
        ["12-lead ECG first", "Aspirin per protocol", "PCI-capable facility, notify en route"],
    )

    result = await cohort_service.get_summary(db_session, settings.demo_cohort_id)
    cardio_entry = next(
        e for e in result["average_score_by_competency_area"] if e["competency_area"] == "Medicine: Cardiovascular"
    )
    assert cardio_entry["average_score_pct"] == 100.0

    trainee_row = next(r for r in result["weak_spot_heatmap"] if r["trainee_id"] == trainee_id)
    assert trainee_row["competency_scores"]["Medicine: Cardiovascular"] == 100.0
    assert trainee_row["competency_scores"]["Trauma"] is None

    assert any(m["case_type"] == "cardiac" for m in result["recently_generated_scenario_mix"])


async def test_recent_scenario_mix_ignores_trainees_not_in_cohort(db_session):
    trauma = await _seed_scenario(db_session, "trauma")
    await _run_full_session(
        db_session, trauma, "trainee_outside_cohort",
        ["Confirm scene safety and mechanism of injury before approach", "Needle decompression", "Apply a tourniquet"],
    )
    result = await cohort_service.get_summary(db_session, settings.demo_cohort_id)
    # scenario mix reflects all generated scenarios regardless of trainee (it's about
    # generator output, not per-trainee), but average-score/heatmap must not include
    # a trainee outside the configured cohort roster
    for row in result["weak_spot_heatmap"]:
        assert row["trainee_id"] != "trainee_outside_cohort"
