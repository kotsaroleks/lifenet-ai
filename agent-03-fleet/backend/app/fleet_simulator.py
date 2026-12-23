"""Fleet Telemetry Simulator: device generation + tick advancement.

Devices are backed entirely by SQLite (no in-memory streaming state needed,
unlike Agent 01's live WebSocket runs) -- ticks are operator-driven via
POST /v1/simulator/tick, not continuous, so everything can be read/written
straight from the DB on each call.
"""

from __future__ import annotations

import random
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import ticket_service
from app.battery_rul_model import get_model
from app.config import settings
from app.models_db import DeviceRow, TelemetryHistoryRow, TicketRow
from app.risk_scoring import assess, ticket_triggers
from app.self_test_classifier import get_classifier

_FIRMWARE_STATES = ["current", "one_behind", "two_behind_noncompliant"]
_FIRMWARE_WEIGHTS = [0.60, 0.25, 0.15]
_FIRMWARE_VERSIONS = {"current": "6.4.0", "one_behind": "6.3.2", "two_behind_noncompliant": "6.2.1"}
_AMBULANCE_COUNT = 15


async def seed_fleet_if_empty(session: AsyncSession) -> None:
    existing = await session.execute(select(DeviceRow.device_id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return

    rng = random.Random(settings.rng_seed)
    model = get_model()
    classifier = get_classifier()

    for i in range(settings.fleet_size):
        device_id = f"LP-{1000 + i}"
        unit_assignment = (
            f"Ambulance {i + 1:02d}" if i < _AMBULANCE_COUNT else f"Depot Reserve {i - _AMBULANCE_COUNT + 1:02d}"
        )

        battery_id = rng.choice(settings.battery_ids)
        max_cycle = model.max_cycle(battery_id)
        starting_cycle = int(rng.uniform(0, 0.75 * max_cycle))
        firmware_status = rng.choices(_FIRMWARE_STATES, weights=_FIRMWARE_WEIGHTS, k=1)[0]

        session.add(
            DeviceRow(
                device_id=device_id,
                unit_assignment=unit_assignment,
                source_trajectory=battery_id,
                sensor_profile_ref=rng.randint(0, classifier.row_count - 1),
                firmware_version=_FIRMWARE_VERSIONS[firmware_status],
                firmware_status=firmware_status,
                cycle_count=starting_cycle,
                created_at=datetime.now(timezone.utc),
            )
        )

    await session.commit()


async def current_tick_number(session: AsyncSession) -> int:
    result = await session.execute(select(func.count()).select_from(TelemetryHistoryRow))
    total_rows = result.scalar_one()
    return total_rows // settings.fleet_size if settings.fleet_size else 0


async def tick_all_devices(session: AsyncSession) -> tuple[list[dict], list[TicketRow]]:
    """Advances every device by one tick. Returns (per-device summaries,
    newly created tickets)."""
    rng = random.Random()  # unseeded -- each tick should genuinely vary
    model = get_model()
    classifier = get_classifier()

    result = await session.execute(select(DeviceRow))
    devices = result.scalars().all()

    summaries: list[dict] = []
    new_tickets: list[TicketRow] = []

    for device in devices:
        device.cycle_count += rng.randint(1, 3)

        capacity, data_source = model.capacity_at_cycle(device.source_trajectory, device.cycle_count)

        if rng.random() < 0.15:
            device.sensor_profile_ref = rng.randint(0, classifier.row_count - 1)
        self_test = classifier.evaluate_row(device.sensor_profile_ref)

        projection = model.project(device.source_trajectory, at_cycle=device.cycle_count)
        risk = assess(projection.days_to_threshold, self_test.risk_score, device.firmware_status)

        session.add(
            TelemetryHistoryRow(
                device_id=device.device_id,
                timestamp=datetime.now(timezone.utc),
                cycle_count=device.cycle_count,
                capacity_pct_of_rated=capacity,
                capacity_data_source=data_source,
                self_test_result=self_test.result,
                self_test_flags=self_test.flags,
                overall_risk_score=risk.overall_risk_score,
                status=risk.status,
            )
        )

        for reason, context in ticket_triggers(projection.days_to_threshold, self_test.risk_score, device.firmware_status):
            full_context = {**context, "capacity_pct": capacity}
            ticket = await ticket_service.maybe_create_ticket(
                session, device.device_id, reason, full_context, risk.overall_risk_score
            )
            if ticket is not None:
                new_tickets.append(ticket)

        summaries.append(
            {
                "device_id": device.device_id,
                "unit_assignment": device.unit_assignment,
                "status": risk.status,
                "overall_risk_score": risk.overall_risk_score,
                "days_to_threshold": projection.days_to_threshold,
                "firmware_status": device.firmware_status,
                "cycle_count": device.cycle_count,
                "capacity_pct_of_rated": capacity,
                "self_test_result": self_test.result,
            }
        )

    await session.commit()
    return summaries, new_tickets
