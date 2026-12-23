import random

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import scenario_generator, scoring_engine, session_engine
from app.db import get_session
from app.models_db import ScenarioRow
from app.schemas import GenerateScenarioRequest, ScenarioOut

router = APIRouter()


def _row_to_out(row: ScenarioRow) -> ScenarioOut:
    return ScenarioOut(
        scenario_id=row.scenario_id,
        synthea_patient_ref=row.synthea_patient_ref,
        case_type=row.case_type,
        case_mix_weight_source=row.case_mix_weight_source,
        presentation=row.presentation,
        decision_points=[
            {**dp, "options": scenario_generator.shuffled_options(dp, row.scenario_id)}
            for dp in scenario_generator.public_decision_points(row.decision_points)
        ],
    )


@router.post("/v1/scenarios/generate", response_model=ScenarioOut)
async def post_generate(body: GenerateScenarioRequest, session: AsyncSession = Depends(get_session)) -> ScenarioOut:
    weakest_competency_area = None
    if body.trainee_id:
        weakest_competency_area = await scoring_engine.weakest_competency_area_for_trainee(session, body.trainee_id)

    generated = scenario_generator.generate_scenario(body.case_type, weakest_competency_area, random.Random())
    row = ScenarioRow(
        scenario_id=generated.scenario_id,
        synthea_patient_ref=generated.synthea_patient_ref,
        case_type=generated.case_type,
        case_mix_weight_source=generated.case_mix_weight_source,
        presentation=generated.presentation,
        decision_points=generated.decision_points,
    )
    session.add(row)
    await session.commit()
    return _row_to_out(row)


@router.get("/v1/scenarios/{scenario_id}", response_model=ScenarioOut)
async def get_scenario(scenario_id: str, session: AsyncSession = Depends(get_session)) -> ScenarioOut:
    row = await session_engine.get_scenario_row(session, scenario_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return _row_to_out(row)
