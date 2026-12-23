from sqlalchemy import select

from app import scoring_engine
from app.case_generator import generate_batch
from app.models_db import DeviationFlagRow


async def test_import_cases_creates_case_rows_and_flags(db_session):
    batch_id, cases = generate_batch(200, seed=5)
    flags_created = await scoring_engine.import_cases(db_session, batch_id, cases)

    assert flags_created > 0

    result = await db_session.execute(select(DeviationFlagRow))
    rows = result.scalars().all()
    assert len(rows) == flags_created


async def test_no_flags_for_passing_or_not_applicable_measures(db_session):
    # A batch where every draw happens to pass would still leave N/A measures
    # unflagged; more robustly, assert every persisted flag actually
    # corresponds to a FAIL result when independently re-scored.
    batch_id, cases = generate_batch(300, seed=11)
    await scoring_engine.import_cases(db_session, batch_id, cases)

    result = await db_session.execute(select(DeviationFlagRow))
    flags = result.scalars().all()
    assert len(flags) > 0

    cases_by_id = {c.case_id: c for c in cases}
    for flag in flags:
        gc = cases_by_id[flag.case_id]
        measure_case = scoring_engine.Case(
            case_id=gc.case_id, chief_complaint=gc.chief_complaint, impression=gc.impression,
            times=gc.times, procedures=gc.procedures, medications=gc.medications,
        )
        measure = next(m for m in scoring_engine.MEASURE_REGISTRY if m.measure_id == flag.measure_id)
        assert measure.applies(measure_case)
        result = measure.score(measure_case)
        assert result.result == "FAIL"


async def test_score_case_all_always_returns_five_results():
    from app.measure_library import Case

    stemi_case = Case(
        case_id="x1", chief_complaint="Chest Pain", impression="STEMI",
        times={"patient_contact": "2026-01-01T09:00:00Z", "ecg_acquired": "2026-01-01T09:05:00Z"},
        medications=[{"name": "Aspirin", "dose": "324mg", "route": "PO"}],
    )
    results = scoring_engine.score_case_all(stemi_case)
    assert len(results) == 5

    applicable = {r.measure_id: r for r in results if r.applicable}
    not_applicable = {r.measure_id: r for r in results if not r.applicable}
    assert set(applicable.keys()) == {"fmc_to_ecg_10min", "aspirin_stemi"}
    assert set(not_applicable.keys()) == {
        "stroke_on_scene_15min", "stroke_prehospital_notification", "arrest_call_to_compressions_150s",
    }
    for r in not_applicable.values():
        assert r.result is None
        assert r.severity is None


async def test_flags_created_matches_persisted_count(db_session):
    batch_id, cases = generate_batch(150, seed=17)
    flags_created = await scoring_engine.import_cases(db_session, batch_id, cases)

    result = await db_session.execute(
        select(DeviationFlagRow).where(DeviationFlagRow.batch_id == batch_id)
    )
    persisted = result.scalars().all()
    assert len(persisted) == flags_created
    assert all(f.review_status == "pending" for f in persisted)
