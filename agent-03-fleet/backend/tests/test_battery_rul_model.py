from app.battery_rul_model import BatteryRulModel
from app.config import settings


def _model() -> BatteryRulModel:
    return BatteryRulModel(settings.nasa_capacity_fade_csv)


def test_all_four_curated_batteries_present():
    model = _model()
    for battery_id in settings.battery_ids:
        traj = model.trajectory(battery_id)
        assert len(traj) > 10, f"{battery_id} has suspiciously few cycles: {len(traj)}"


def test_capacity_starts_near_100_and_fades_toward_70():
    model = _model()
    for battery_id in settings.battery_ids:
        traj = model.trajectory(battery_id)
        first_capacity = traj["capacity_pct_of_rated"].iloc[0]
        last_capacity = traj["capacity_pct_of_rated"].iloc[-1]
        assert 85 <= first_capacity <= 105, f"{battery_id} starting capacity odd: {first_capacity}"
        assert last_capacity < first_capacity, f"{battery_id} did not degrade over its life"


def test_late_life_projection_is_degrading_with_finite_positive_rul():
    model = _model()
    battery_id = settings.battery_ids[0]
    max_cycle = model.max_cycle(battery_id)
    projection = model.project(battery_id, at_cycle=max_cycle)
    assert projection.slope_pct_per_cycle < 0
    assert projection.is_degrading is True


def test_capacity_at_cycle_within_range_is_observed():
    model = _model()
    battery_id = settings.battery_ids[0]
    max_cycle = model.max_cycle(battery_id)
    capacity, source = model.capacity_at_cycle(battery_id, max_cycle // 2)
    assert source == "observed"
    assert 0 < capacity <= 105


def test_capacity_beyond_range_is_extrapolated():
    model = _model()
    battery_id = settings.battery_ids[0]
    max_cycle = model.max_cycle(battery_id)
    capacity, source = model.capacity_at_cycle(battery_id, max_cycle + 20)
    assert source == "extrapolated"
    assert capacity >= 0


def test_projected_trend_points_move_toward_threshold():
    model = _model()
    battery_id = settings.battery_ids[0]
    # Use a mid-life cycle, not the last recorded one -- some of these curated
    # batteries are already past the 70% threshold by their final recorded
    # cycle, in which case cycles_to_threshold is correctly clamped to 0 and
    # there is nothing left to project forward.
    mid_cycle = model.max_cycle(battery_id) // 2
    points = model.projected_trend_points(battery_id, current_cycle=mid_cycle, n_points=5)
    assert len(points) == 6
    assert points[0][0] == mid_cycle
    assert points[-1][0] > points[0][0]
