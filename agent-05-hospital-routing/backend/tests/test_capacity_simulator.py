import random

from sqlalchemy import select

from app.capacity_simulator import (
    icu_beds_available,
    occupancy_at_tick,
    tick_all_hospitals,
)
from app.models_db import CapacityHistoryRow, HospitalRow, SimulatorStateRow


def test_occupancy_stays_within_documented_band():
    rng = random.Random(42)
    for tick in range(0, 500, 7):
        value = occupancy_at_tick(bed_count=400, tick_number=tick, rng=rng)
        assert 60.0 <= value <= 95.0


def test_occupancy_peaks_higher_in_evening_than_early_morning():
    # minutes_per_tick default is 30.0 -> 48 ticks/day. Tick 12 = hour 6 (trough),
    # tick 36 = hour 18 (peak). Use a fixed-seed rng and average out noise by
    # comparing many consistent-phase samples across several days.
    rng_trough = random.Random(1)
    rng_peak = random.Random(1)
    trough_values = [occupancy_at_tick(400, day * 48 + 12, rng_trough) for day in range(10)]
    peak_values = [occupancy_at_tick(400, day * 48 + 36, rng_peak) for day in range(10)]
    assert sum(peak_values) / len(peak_values) > sum(trough_values) / len(trough_values)


def test_larger_hospital_has_higher_baseline_than_smaller():
    rng_a = random.Random(7)
    rng_b = random.Random(7)
    small = occupancy_at_tick(bed_count=40, tick_number=100, rng=rng_a)
    large = occupancy_at_tick(bed_count=800, tick_number=100, rng=rng_b)
    assert large > small


def test_icu_beds_available_decreases_as_occupancy_rises():
    low_occ = icu_beds_available(bed_count=400, ed_occupancy_pct=60.0)
    high_occ = icu_beds_available(bed_count=400, ed_occupancy_pct=95.0)
    assert low_occ > high_occ
    assert high_occ >= 0


async def test_tick_all_hospitals_advances_state_and_writes_history(db_session):
    db_session.add(
        HospitalRow(
            facility_id="h1",
            name="Test Hospital",
            lat=39.7,
            lon=-104.9,
            cms_overall_rating=3,
            has_emergency_department=True,
            capabilities={"trauma_level": "I", "stroke_center_level": "Comprehensive", "cath_lab": True},
            bed_count=400,
        )
    )
    await db_session.commit()

    tick_number_returned, summaries = await tick_all_hospitals(db_session)
    assert tick_number_returned == 1
    assert len(summaries) == 1
    assert summaries[0]["facility_id"] == "h1"

    state = (await db_session.execute(select(SimulatorStateRow))).scalar_one()
    assert state.tick_number == 1

    history = (await db_session.execute(select(CapacityHistoryRow))).scalars().all()
    assert len(history) == 1
    assert history[0].tick_number == 1

    hospital = (await db_session.execute(select(HospitalRow))).scalar_one()
    assert hospital.ed_occupancy_pct == summaries[0]["ed_occupancy_pct"]


async def test_tick_all_hospitals_is_monotonic_across_calls(db_session):
    db_session.add(
        HospitalRow(
            facility_id="h1",
            name="Test Hospital",
            lat=39.7,
            lon=-104.9,
            cms_overall_rating=3,
            has_emergency_department=True,
            capabilities={},
            bed_count=200,
        )
    )
    await db_session.commit()

    await tick_all_hospitals(db_session)
    await tick_all_hospitals(db_session)
    await tick_all_hospitals(db_session)

    state = (await db_session.execute(select(SimulatorStateRow))).scalar_one()
    assert state.tick_number == 3

    history = (await db_session.execute(select(CapacityHistoryRow))).scalars().all()
    assert len(history) == 3
    assert [h.tick_number for h in history] == [1, 2, 3]
