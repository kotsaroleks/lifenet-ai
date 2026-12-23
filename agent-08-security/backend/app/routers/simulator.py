from fastapi import APIRouter, HTTPException, Request

from app.schemas import InjectAttackRequest

router = APIRouter()


@router.post("/v1/simulator/inject-attack", status_code=202)
async def inject_attack(body: InjectAttackRequest, request: Request) -> dict:
    producer = request.app.state.telemetry_producer
    try:
        producer.inject_attack(body.category)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"status": "burst_started", "category": body.category}
