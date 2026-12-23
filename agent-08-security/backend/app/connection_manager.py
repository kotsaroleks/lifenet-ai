"""Dashboard-wide WebSocket fan-out. Simpler than the root project's
per-run-keyed ConnectionManager since Agent 08 has one continuous simulated
topology, not multiple concurrent runs -- a single subscriber set is enough."""

from __future__ import annotations

import asyncio
import json
import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)

SEND_TIMEOUT_S = 1.0


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, message: dict) -> None:
        if not self._connections:
            return
        payload = json.dumps(message, default=str)
        dead: set[WebSocket] = set()
        # A copy: clients connect and leave while we await.
        for ws in list(self._connections):
            try:
                await asyncio.wait_for(ws.send_text(payload), SEND_TIMEOUT_S)
            except Exception:
                dead.add(ws)
        self._connections -= dead
