"""Fully synthetic per-hospital ED-occupancy simulator. The diurnal +
day-of-week shape (peaks evening, troughs early morning, weekday busier than
weekend) is a stylized approximation of the general pattern widely described
for ED occupancy -- NOT calibrated numerically against the frozen
HealthData.gov COVID-era hospital-capacity dataset, and NOT a live feed. See
README Data & methodology.

Advanced via POST /v1/simulator/tick, one tick per call, same demo-control
pattern as Agent 03's fleet tick advance.
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models_db import CapacityHistoryRow, HospitalRow, SimulatorStateRow

OCCUPANCY_MIN_PCT = 60.0
OCCUPANCY_MAX_PCT = 95.0
DIURNAL_AMPLITUDE_PCT = 8.0
WEEKEND_DAMPING = 0.6
NOISE_PCT = 3.0

# Larger, higher-acuity hospitals trend toward higher baseline utilization
# than small community hospitals -- a documented, simplifying PoC assumption,
# not derived from real occupancy data. bed_count itself is a rough size
# tier (see scripts/fetch_and_curate_datasets.py), not a real bed census.
BASELINE_MIN_PCT = 65.0
BASELINE_MAX_PCT = 85.0
BASELINE_BED_COUNT_NORM = 800

ICU_BED_FRACTION = 0.12  # typical ICU-to-total-bed ratio assumption


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def baseline_occupancy_pct(bed_count: int) -> float:
    fraction = _clamp(bed_count / BASELINE_BED_COUNT_NORM, 0.0, 1.0)
    return BASELINE_MIN_PCT + fraction * (BASELINE_MAX_PCT - BASELINE_MIN_PCT)


def _day_phase(hour_of_day: float) -> float:
    """-1 at the ~06:00 trough, +1 at the ~18:00 peak."""
    return -math.cos(2 * math.pi * (hour_of_day - 6) / 24)


def occupancy_at_tick(bed_count: int, tick_number: int, rng: random.Random) -> float:
    total_hours = tick_number * settings.minutes_per_tick / 60
    hour_of_day = total_hours % 24
    day_index = int(total_hours // 24)
    is_weekend = (day_index % 7) in (5, 6)

    amplitude = DIURNAL_AMPLITUDE_PCT * (WEEKEND_DAMPING if is_weekend else 1.0)
    noise = rng.uniform(-NOISE_PCT, NOISE_PCT)
    raw = baseline_occupancy_pct(bed_count) + amplitude * _day_phase(hour_of_day) + noise
    return round(_clamp(raw, OCCUPANCY_MIN_PCT, OCCUPANCY_MAX_PCT), 1)


def icu_beds_available(bed_count: int, ed_occupancy_pct: float) -> int:
    icu_total = bed_count * ICU_BED_FRACTION
    return max(0, round(icu_total * (1 - ed_occupancy_pct / 100)))


async def _get_or_create_state(session: AsyncSession) -> SimulatorStateRow:
    result = await session.execute(select(SimulatorStateRow).where(SimulatorStateRow.id == 1))
    state = result.scalar_one_or_none()
    if state is None:
        state = SimulatorStateRow(id=1, tick_number=0)
        session.add(state)
        await session.flush()
    return state


async def tick_all_hospitals(session: AsyncSession) -> tuple[int, list[dict]]:
    """Advances every hospital by one tick. Returns (tick_number, per-hospital summaries)."""
    rng = random.Random()  # unseeded -- each tick should genuinely vary

    state = await _get_or_create_state(session)
    state.tick_number += 1
    tick_number = state.tick_number

    result = await session.execute(select(HospitalRow))
    hospitals = result.scalars().all()

    summaries: list[dict] = []
    now = datetime.now(timezone.utc)

    for hospital in hospitals:
        occupancy = occupancy_at_tick(hospital.bed_count, tick_number, rng)
        beds_available = icu_beds_available(hospital.bed_count, occupancy)

        hospital.ed_occupancy_pct = occupancy
        hospital.icu_beds_available = beds_available
        hospital.capacity_updated_at = now

        session.add(
            CapacityHistoryRow(
                facility_id=hospital.facility_id,
                tick_number=tick_number,
                ed_occupancy_pct=occupancy,
                icu_beds_available=beds_available,
                timestamp=now,
            )
        )
        summaries.append(
            {
                "facility_id": hospital.facility_id,
                "ed_occupancy_pct": occupancy,
                "icu_beds_available": beds_available,
            }
        )

    await session.commit()
    return tick_number, summaries
