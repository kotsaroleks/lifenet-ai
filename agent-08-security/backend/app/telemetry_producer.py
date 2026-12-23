"""The lifespan-owned background producer: the first genuinely
process-lifetime asyncio.Task in this PoC series (every prior agent's
background work is either per-run/bounded or tick-driven by an HTTP POST,
not a standing task). Each tick's body is wrapped in its own try/except so
one bad tick logs and continues rather than silently killing the stream for
the rest of the process's life.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import random
from collections import deque
from datetime import datetime, timezone

from app import flow_simulator, incident_service
from app.classifier import get_classifier
from app.config import settings
from app.connection_manager import ConnectionManager
from app.db import async_session_factory
from app.detection_service import DetectionService
from app.flow_simulator import BurstState
from app.schemas import IncidentOut

logger = logging.getLogger(__name__)


def _incident_to_dict(row) -> dict:
    return IncidentOut.model_validate(row).model_dump(mode="json")


class TelemetryProducer:
    def __init__(self, manager: ConnectionManager) -> None:
        self._manager = manager
        self._detection = DetectionService()
        self._burst = BurstState()
        self._recent_flows: deque[dict] = deque(maxlen=settings.telemetry_backfill_size)
        self._open_incident_id: str | None = None
        self._task: asyncio.Task | None = None
        self._rng = random.Random()

    def start(self) -> None:
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task

    def inject_attack(self, category: str) -> None:
        """Raises ValueError for an unrecognized category -- the router
        translates that into a 422."""
        self._burst = flow_simulator.start_burst(category)
        self._detection.expect_new_attack()

    def recent_flows(self) -> list[dict]:
        return list(self._recent_flows)

    async def _run(self) -> None:
        while True:
            try:
                await self._tick()
            except Exception:
                logger.exception("telemetry tick failed -- continuing")
            await asyncio.sleep(settings.telemetry_tick_interval_s)

    async def _tick(self) -> None:
        sample, self._burst = flow_simulator.next_flow(self._rng, self._burst)
        score = get_classifier().score(sample.feature_row)
        flow_message = {**sample.flow_record, "anomaly_score": round(score, 4)}
        self._recent_flows.append(flow_message)
        await self._manager.broadcast({"type": "flow", "data": flow_message})

        now = datetime.now(timezone.utc)
        escalation = self._detection.observe(
            source_pattern_ref=sample.flow_record["source_pattern_ref"],
            src_endpoint=sample.flow_record["src_endpoint"],
            category=sample.category,
            anomaly_score=score,
            now=now,
        )

        if escalation.action == "new_incident":
            async with async_session_factory() as session:
                incident = await incident_service.create_incident(session, escalation)
            self._open_incident_id = incident.incident_id
            await self._manager.broadcast({"type": "incident", "data": _incident_to_dict(incident)})
        elif escalation.action == "incident_updated" and self._open_incident_id:
            async with async_session_factory() as session:
                incident = await incident_service.append_evidence(session, self._open_incident_id, escalation)
            if incident is not None:
                await self._manager.broadcast({"type": "incident", "data": _incident_to_dict(incident)})

    def ack_cleared_guard(self, incident_id: str) -> None:
        """Called by the incidents router after a successful ack. Acking an
        older incident says nothing about the attack in progress."""
        if incident_id != self._open_incident_id:
            return
        self._detection.ack()
        self._open_incident_id = None
