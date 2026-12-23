from sqlalchemy import select

from app import fleet_simulator
from app.config import settings
from app.models_db import DeviceRow


async def test_seed_fleet_creates_expected_device_count(db_session):
    await fleet_simulator.seed_fleet_if_empty(db_session)
    result = await db_session.execute(select(DeviceRow))
    devices = result.scalars().all()
    assert len(devices) == settings.fleet_size


async def test_seed_fleet_is_idempotent(db_session):
    await fleet_simulator.seed_fleet_if_empty(db_session)
    await fleet_simulator.seed_fleet_if_empty(db_session)
    result = await db_session.execute(select(DeviceRow))
    devices = result.scalars().all()
    assert len(devices) == settings.fleet_size


async def test_seeded_devices_use_curated_battery_trajectories(db_session):
    await fleet_simulator.seed_fleet_if_empty(db_session)
    result = await db_session.execute(select(DeviceRow))
    devices = result.scalars().all()
    for device in devices:
        assert device.source_trajectory in settings.battery_ids
        assert device.firmware_status in ("current", "one_behind", "two_behind_noncompliant")
        assert device.cycle_count >= 0


async def test_tick_advances_cycle_counts(db_session):
    await fleet_simulator.seed_fleet_if_empty(db_session)
    result = await db_session.execute(select(DeviceRow))
    before = {d.device_id: d.cycle_count for d in result.scalars().all()}

    await fleet_simulator.tick_all_devices(db_session)

    result = await db_session.execute(select(DeviceRow))
    after = {d.device_id: d.cycle_count for d in result.scalars().all()}

    for device_id, before_cycle in before.items():
        assert after[device_id] > before_cycle


async def test_tick_number_increments(db_session):
    await fleet_simulator.seed_fleet_if_empty(db_session)
    assert await fleet_simulator.current_tick_number(db_session) == 0

    await fleet_simulator.tick_all_devices(db_session)
    assert await fleet_simulator.current_tick_number(db_session) == 1

    await fleet_simulator.tick_all_devices(db_session)
    assert await fleet_simulator.current_tick_number(db_session) == 2


async def test_tick_returns_summary_per_device(db_session):
    await fleet_simulator.seed_fleet_if_empty(db_session)
    summaries, _ = await fleet_simulator.tick_all_devices(db_session)
    assert len(summaries) == settings.fleet_size
    for s in summaries:
        assert s["status"] in ("green", "amber", "red")
        assert 0.0 <= s["overall_risk_score"] <= 1.0


async def test_many_ticks_eventually_flag_some_devices_at_risk(db_session):
    await fleet_simulator.seed_fleet_if_empty(db_session)
    all_tickets = []
    for _ in range(60):
        _, new_tickets = await fleet_simulator.tick_all_devices(db_session)
        all_tickets.extend(new_tickets)
    # Over enough ticks, at least one real-data-driven ticket should fire --
    # this is an emergent property of the real curves/classifier, not forced.
    assert len(all_tickets) >= 1
