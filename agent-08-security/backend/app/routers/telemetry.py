from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app import incident_service
from app.db import async_session_factory
from app.schemas import IncidentOut

router = APIRouter()


@router.websocket("/v1/telemetry/stream")
async def telemetry_stream(websocket: WebSocket) -> None:
    manager = websocket.app.state.connection_manager
    producer = websocket.app.state.telemetry_producer

    await manager.connect(websocket)
    try:
        # Backfill so a mid-demo tab refresh doesn't lose visibility: recent
        # buffered flows, then currently-open incidents.
        for flow_message in producer.recent_flows():
            await websocket.send_json({"type": "flow", "data": flow_message})

        async with async_session_factory() as session:
            incidents = await incident_service.list_incidents(session)
        for incident in incidents:
            if incident.status == "open":
                await websocket.send_json(
                    {"type": "incident", "data": IncidentOut.model_validate(incident).model_dump(mode="json")}
                )

        while True:
            # Client never sends anything meaningful -- this purely detects disconnects.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)
