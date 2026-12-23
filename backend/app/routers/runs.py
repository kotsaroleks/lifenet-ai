from __future__ import annotations

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from app.connection_manager import connection_manager
from app.run_manager import run_manager
from app.schemas import RunStartRequest, RunStartResponse, RunStatusResponse, VitalsPayload

router = APIRouter()


@router.post("/v1/runs/start", response_model=RunStartResponse)
async def start_run(payload: RunStartRequest) -> RunStartResponse:
    state = await run_manager.start_run(payload.scenario)
    return RunStartResponse(
        run_id=state.run_id,
        unit_id=state.unit_id,
        eta_minutes=state.eta_minutes,
        started_at=state.started_at,
    )


@router.get("/v1/runs/{run_id}", response_model=RunStatusResponse)
async def get_run(run_id: str) -> RunStatusResponse:
    state = run_manager.get_run(run_id)
    if state is None:
        raise HTTPException(status_code=404, detail="run not found")

    latest_vitals = VitalsPayload(**state.latest_vitals) if state.latest_vitals else None
    return RunStatusResponse(
        run_id=state.run_id,
        scenario=state.scenario,
        status=state.status,
        started_at=state.started_at,
        unit_id=state.unit_id,
        eta_minutes=state.eta_minutes,
        latest_vitals=latest_vitals,
    )


@router.websocket("/v1/runs/{run_id}/stream")
async def run_stream(websocket: WebSocket, run_id: str) -> None:
    await connection_manager.subscribe_to_run(run_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        connection_manager.unsubscribe_from_run(run_id, websocket)
