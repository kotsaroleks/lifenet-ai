"""Cross-trainee aggregation for the Training Officer Dashboard.

Cohort = a fixed small set of demo trainee_ids (see config.py), matching the
spec's own "a small number of simulated demo trainees" framing -- not real
historical performance data, and not an ad-hoc grouping model this PoC has
no real use for."""

from __future__ import annotations

from collections import Counter, defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models_db import DecisionRow, ScenarioRow, SessionRow
from app.protocol_library import ALL_COMPETENCY_AREAS

RECENT_SCENARIO_LIMIT = 20


async def get_summary(session: AsyncSession, cohort_id: str) -> dict | None:
    if cohort_id != settings.demo_cohort_id:
        return None

    trainee_ids = settings.demo_cohort_trainee_ids

    result = await session.execute(
        select(DecisionRow.competency_area, DecisionRow.is_correct, SessionRow.trainee_id)
        .join(SessionRow, DecisionRow.session_id == SessionRow.session_id)
        .where(SessionRow.trainee_id.in_(trainee_ids))
    )
    rows = result.all()

    area_totals: dict[str, int] = defaultdict(int)
    area_corrects: dict[str, int] = defaultdict(int)
    cell_totals: dict[tuple[str, str], int] = defaultdict(int)
    cell_corrects: dict[tuple[str, str], int] = defaultdict(int)

    for competency_area, is_correct, trainee_id in rows:
        area_totals[competency_area] += 1
        cell_totals[(trainee_id, competency_area)] += 1
        if is_correct:
            area_corrects[competency_area] += 1
            cell_corrects[(trainee_id, competency_area)] += 1

    average_score_by_competency_area = [
        {"competency_area": area, "average_score_pct": round(100 * area_corrects[area] / area_totals[area], 1)}
        for area in ALL_COMPETENCY_AREAS
        if area_totals[area] > 0
    ]

    weak_spot_heatmap = []
    for trainee_id in trainee_ids:
        scores: dict[str, float | None] = {}
        for area in ALL_COMPETENCY_AREAS:
            key = (trainee_id, area)
            if cell_totals[key] > 0:
                scores[area] = round(100 * cell_corrects[key] / cell_totals[key], 1)
            else:
                scores[area] = None
        weak_spot_heatmap.append({"trainee_id": trainee_id, "competency_scores": scores})

    scenario_result = await session.execute(
        select(ScenarioRow.case_type).order_by(ScenarioRow.created_at.desc()).limit(RECENT_SCENARIO_LIMIT)
    )
    recent_case_types = [row[0] for row in scenario_result.all()]
    mix_counts = Counter(recent_case_types)
    recently_generated_scenario_mix = [
        {"case_type": case_type, "count": count} for case_type, count in mix_counts.items()
    ]

    return {
        "cohort_id": cohort_id,
        "trainee_ids": trainee_ids,
        "average_score_by_competency_area": average_score_by_competency_area,
        "weak_spot_heatmap": weak_spot_heatmap,
        "recently_generated_scenario_mix": recently_generated_scenario_mix,
    }
