"""CQI Report Generator.

Aggregation is computed on the fly from CaseRow + DeviationFlagRow at
request time -- no cached report table, since a cache would only risk
staleness at this PoC's scale for zero real performance benefit.

`CARES_BENCHMARK_CONTEXT` cites real, verified 2024 CARES (Cardiac Arrest
Registry to Enhance Survival) national aggregate figures -- not invented --
alongside the spec's own honest caveat that CARES and NEMSIS/Mission:
Lifeline measure definitions and case populations are not perfectly aligned.
"""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.measure_library import MEASURE_REGISTRY, Case
from app.models_db import CaseRow, DeviationFlagRow

CARES_BENCHMARK_CONTEXT = {
    "source": "2024 CARES National Report",
    "note": (
        "For contextual comparison only -- CARES and NEMSIS/Mission: Lifeline measure "
        "definitions and case populations are not perfectly aligned; treat as directional "
        "context, not a like-for-like benchmark match."
    ),
    "bystander_cpr_rate_all_ohca": 0.417,
    "bystander_cpr_rate_witnessed_ohca": 0.501,
    "survival_to_discharge_ems_treated": 0.105,
    "favorable_neurologic_survival": 0.082,
    "survival_with_bystander_cpr": 0.130,
    "survival_without_bystander_cpr": 0.076,
}


def _row_to_case(row: CaseRow) -> Case:
    return Case(
        case_id=row.case_id,
        chief_complaint=row.chief_complaint,
        impression=row.impression,
        times=row.times,
        procedures=row.procedures,
        medications=row.medications,
    )


async def is_known_period(session: AsyncSession, period: str) -> bool:
    if period in ("latest", "all"):
        return True
    result = await session.execute(select(CaseRow.case_id).where(CaseRow.batch_id == period).limit(1))
    return result.scalar_one_or_none() is not None


async def _load_cases(session: AsyncSession, period: str) -> tuple[list[CaseRow], str | None]:
    if period == "all":
        result = await session.execute(select(CaseRow))
        return list(result.scalars().all()), None

    if period == "latest":
        latest = await session.execute(select(CaseRow.batch_id).order_by(CaseRow.created_at.desc()).limit(1))
        batch_id = latest.scalar_one_or_none()
        if batch_id is None:
            return [], None
    else:
        batch_id = period

    result = await session.execute(select(CaseRow).where(CaseRow.batch_id == batch_id))
    return list(result.scalars().all()), batch_id


async def _load_flags(session: AsyncSession, period: str, batch_id: str | None) -> list[DeviationFlagRow]:
    if period == "all":
        result = await session.execute(select(DeviationFlagRow))
        return list(result.scalars().all())
    if batch_id is None:
        return []
    result = await session.execute(select(DeviationFlagRow).where(DeviationFlagRow.batch_id == batch_id))
    return list(result.scalars().all())


async def build_report(session: AsyncSession, period: str = "latest") -> dict:
    case_rows, batch_id = await _load_cases(session, period)
    cases = [_row_to_case(r) for r in case_rows]
    flags = await _load_flags(session, period, batch_id)

    fail_counts_by_measure: dict[str, int] = {}
    for flag in flags:
        fail_counts_by_measure[flag.measure_id] = fail_counts_by_measure.get(flag.measure_id, 0) + 1

    pass_rate_by_measure: dict[str, float] = {}
    measures_scored = 0
    for measure in MEASURE_REGISTRY:
        applicable_count = sum(1 for c in cases if measure.applies(c))
        if applicable_count == 0:
            continue
        measures_scored += 1
        fail_count = fail_counts_by_measure.get(measure.measure_id, 0)
        pass_rate_by_measure[measure.measure_id] = round((applicable_count - fail_count) / applicable_count, 4)

    flags_requiring_review = sum(1 for f in flags if f.review_status == "pending")

    return {
        "report_id": f"cqi_{datetime.now(timezone.utc).strftime('%Y_%m_%d_%H%M%S')}",
        "period": period,
        "batch_id": batch_id,
        "case_count": len(cases),
        "measures_scored": measures_scored,
        "pass_rate_by_measure": pass_rate_by_measure,
        "flags_requiring_review": flags_requiring_review,
        "benchmark_context": CARES_BENCHMARK_CONTEXT,
    }


def render_cqi_html(report: dict) -> str:
    measure_names = {m.measure_id: m.name for m in MEASURE_REGISTRY}
    measure_rows = "".join(
        f"<tr><td>{escape(measure_names.get(measure_id, measure_id))}</td><td>{pct * 100:.1f}%</td></tr>"
        for measure_id, pct in report["pass_rate_by_measure"].items()
    )
    b = report["benchmark_context"]

    return f"""<!doctype html>
<html>
<head><meta charset="utf-8"><style>
  body {{ font-family: sans-serif; color: #0f172a; }}
  h1 {{ font-size: 20px; margin-bottom: 4px; }}
  h2 {{ font-size: 16px; margin-top: 24px; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 12px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 6px 10px; text-align: left; }}
  .disclaimer {{ margin-top: 24px; font-size: 11px; color: #475569; border-top: 1px solid #cbd5e1; padding-top: 8px; }}
</style></head>
<body>
  <h1>CQI Summary Report — {escape(report["report_id"])}</h1>
  <p>Period: {escape(report["period"])} (batch: {escape(report["batch_id"] or "n/a")})</p>
  <p>Cases scored: {report["case_count"]} across {report["measures_scored"]} measures.
     Flags requiring review: {report["flags_requiring_review"]}.</p>
  <table>
    <tr><th>Measure</th><th>Pass Rate</th></tr>
    {measure_rows}
  </table>
  <h2>CARES National Benchmark Context</h2>
  <p>Source: {escape(b["source"])}</p>
  <ul>
    <li>Bystander CPR rate (all OHCA): {b["bystander_cpr_rate_all_ohca"] * 100:.1f}%</li>
    <li>Bystander CPR rate (witnessed OHCA): {b["bystander_cpr_rate_witnessed_ohca"] * 100:.1f}%</li>
    <li>Survival to discharge (EMS-treated adult OHCA): {b["survival_to_discharge_ems_treated"] * 100:.1f}%</li>
    <li>Favorable neurologic survival: {b["favorable_neurologic_survival"] * 100:.1f}%</li>
    <li>Survival with / without bystander CPR: {b["survival_with_bystander_cpr"] * 100:.1f}% /
        {b["survival_without_bystander_cpr"] * 100:.1f}%</li>
  </ul>
  <p><em>{escape(b["note"])}</em></p>
  <div class="disclaimer">
    Independent concept PoC. Not affiliated with or endorsed by Stryker, the American Heart Association,
    NEMSIS, or CARES. Measure logic is this engineer's own reading of publicly published AHA Mission:
    Lifeline / GWTG-Stroke measure specifications and must be reviewed by an actual EMS medical director
    before any real use. The case batch scored against these measures is synthetic, NEMSIS-shaped demo
    data — not real NEMSIS Public-Release Research Dataset records. The physician-review workflow and its
    history are mocked.
  </div>
</body>
</html>"""
