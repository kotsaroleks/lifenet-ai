from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app import alert_service
from app.connection_manager import connection_manager
from app.db import async_session_factory

router = APIRouter()


@router.websocket("/v1/dashboard/stream")
async def dashboard_stream(websocket: WebSocket) -> None:
    await connection_manager.subscribe_to_dashboard(websocket)
    try:
        async with async_session_factory() as session:
            recent = await alert_service.get_recent_alerts(session)
        for alert in reversed(recent):  # oldest first, so a mid-demo connect isn't blank
            await websocket.send_text(alert.model_dump_json())

        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        connection_manager.unsubscribe_from_dashboard(websocket)
