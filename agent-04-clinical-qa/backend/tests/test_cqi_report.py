from datetime import datetime, timezone

from app import cqi_report, scoring_engine
from app.case_generator import generate_batch
from app.models_db import CaseRow, DeviationFlagRow


def _make_stemi_case_row(case_id: str, batch_id: str, aspirin: bool) -> CaseRow:
    return CaseRow(
        case_id=case_id,
        batch_id=batch_id,
        chief_complaint="Chest Pain",
        impression="STEMI",
        times={"unit_notified": "2026-01-01T09:00:00Z", "patient_contact": "2026-01-01T09:05:00Z",
               "ecg_acquired": "2026-01-01T09:10:00Z", "at_destination": "2026-01-01T09:30:00Z"},
        procedures=["12-Lead ECG"],
        medications=[{"name": "Aspirin", "dose": "324mg", "route": "PO"}] if aspirin else [],
        created_at=datetime.now(timezone.utc),
    )


async def test_build_report_hand_built_pass_rate(db_session):
    batch_id = "batch_test_001"
    # 4 STEMI cases: aspirin_stemi should show 3/4 = 75% pass rate (fmc_to_ecg passes for all 4)
    for i, aspirin in enumerate([True, True, True, False]):
        db_session.add(_make_stemi_case_row(f"case_{i}", batch_id, aspirin))
    await db_session.commit()

    # Manually flag the one aspirin failure (mirrors what scoring_engine.import_cases would do)
    db_session.add(
        DeviationFlagRow(
            flag_id="flag_test_1", case_id="case_3", batch_id=batch_id,
            measure_id="aspirin_stemi", measure_name="Aspirin Administered for Suspected STEMI",
            measure_source="AHA Mission: Lifeline EMS", evidence={}, severity="review_recommended",
            review_status="pending", created_at=datetime.now(timezone.utc),
        )
    )
    await db_session.commit()

    report = await cqi_report.build_report(db_session, period=batch_id)
    assert report["case_count"] == 4
    assert report["pass_rate_by_measure"]["fmc_to_ecg_10min"] == 1.0
    assert report["pass_rate_by_measure"]["aspirin_stemi"] == 0.75
    assert report["flags_requiring_review"] == 1
    assert "stroke_on_scene_15min" not in report["pass_rate_by_measure"]  # no applicable cases


async def test_build_report_empty_batch_id_returns_zero_cases(db_session):
    report = await cqi_report.build_report(db_session, period="does_not_exist")
    assert report["case_count"] == 0
    assert report["pass_rate_by_measure"] == {}
    assert report["flags_requiring_review"] == 0


async def test_build_report_latest_scopes_to_most_recent_batch(db_session):
    batch_id, cases = generate_batch(100, seed=31)
    await scoring_engine.import_cases(db_session, batch_id, cases)

    report = await cqi_report.build_report(db_session, period="latest")
    assert report["batch_id"] == batch_id
    assert report["case_count"] == 100


async def test_build_report_all_aggregates_every_batch(db_session):
    batch_a, cases_a = generate_batch(80, seed=41)
    batch_b, cases_b = generate_batch(80, seed=42)
    await scoring_engine.import_cases(db_session, batch_a, cases_a)
    await scoring_engine.import_cases(db_session, batch_b, cases_b)

    report = await cqi_report.build_report(db_session, period="all")
    assert report["case_count"] == 160


async def test_benchmark_context_matches_real_cares_figures(db_session):
    report = await cqi_report.build_report(db_session, period="all")
    b = report["benchmark_context"]
    assert b["bystander_cpr_rate_all_ohca"] == 0.417
    assert b["bystander_cpr_rate_witnessed_ohca"] == 0.501
    assert b["survival_to_discharge_ems_treated"] == 0.105
    assert "not a like-for-like" in b["note"]


async def test_render_cqi_html_contains_key_sections(db_session):
    batch_id, cases = generate_batch(150, seed=51)
    await scoring_engine.import_cases(db_session, batch_id, cases)
    report = await cqi_report.build_report(db_session, period=batch_id)

    html = cqi_report.render_cqi_html(report)
    assert "CQI Summary Report" in html
    assert "CARES National Benchmark Context" in html
    assert "not a like-for-like" in html
    assert "not real NEMSIS" in html


def test_render_pdf_produces_valid_pdf_bytes():
    from app.pdf_export import render_pdf

    html = "<html><body><h1>Test Report</h1></body></html>"
    pdf_bytes = render_pdf(html)
    assert pdf_bytes[:5] == b"%PDF-"
    assert len(pdf_bytes) > 500


def test_render_pdf_never_loads_local_files(tmp_path):
    from app.pdf_export import render_pdf

    secret = tmp_path / "secret.txt"
    secret.write_text("top secret")
    html = f'<html><body><a rel="attachment" href="{secret.as_uri()}">x</a></body></html>'

    assert b"/EmbeddedFile" not in render_pdf(html)


async def test_render_cqi_html_escapes_report_values(db_session):
    report = await cqi_report.build_report(db_session, period='<a rel="attachment">')

    html = cqi_report.render_cqi_html(report)
    assert "<a rel=" not in html
    assert "&lt;a rel=&quot;attachment&quot;&gt;" in html
