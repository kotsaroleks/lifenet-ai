"""In-process WebSocket fan-out.

Replaces the spec's Redis pub/sub: this PoC runs a single backend process
handling one (or a few sequential) demo runs at a time, so a plain in-memory
registry gives identical fan-out behavior with zero extra infrastructure.
A real multi-instance MVP would swap this for Redis/NATS pub/sub.
"""

from __future__ import annotations

import json
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._run_subscribers: dict[str, set[WebSocket]] = defaultdict(set)
        self._dashboard_subscribers: set[WebSocket] = set()

    async def subscribe_to_run(self, run_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._run_subscribers[run_id].add(websocket)

    def unsubscribe_from_run(self, run_id: str, websocket: WebSocket) -> None:
        self._run_subscribers[run_id].discard(websocket)
        if not self._run_subscribers[run_id]:
            del self._run_subscribers[run_id]

    async def subscribe_to_dashboard(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._dashboard_subscribers.add(websocket)

    def unsubscribe_from_dashboard(self, websocket: WebSocket) -> None:
        self._dashboard_subscribers.discard(websocket)

    async def broadcast_to_run(self, run_id: str, message: dict) -> None:
        await self._broadcast(self._run_subscribers.get(run_id, set()), message)

    async def broadcast_to_dashboard(self, message: dict) -> None:
        await self._broadcast(self._dashboard_subscribers, message)

    async def _broadcast(self, subscribers: set[WebSocket], message: dict) -> None:
        if not subscribers:
            return
        payload = json.dumps(message, default=str)
        dead: list[WebSocket] = []
        for ws in list(subscribers):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            subscribers.discard(ws)


connection_manager = ConnectionManager()
