import random

import pytest

from app.flow_simulator import (
    ATTACK_CATEGORIES,
    GATEWAYS,
    SERVER,
    BurstState,
    next_flow,
    sample_attack_flow,
    sample_normal_flow,
    start_burst,
)


def test_sample_normal_flow_shape():
    rng = random.Random(1)
    sample = sample_normal_flow(rng)
    assert sample.category == "normal"
    record = sample.flow_record
    assert record["src_endpoint"] in GATEWAYS
    assert record["dst_endpoint"] == SERVER
    assert record["source_pattern_ref"].startswith("nsl_kdd_normal_")
    assert record["protocol"] in ("TCP", "UDP", "ICMP")
    assert set(sample.feature_row.keys())


@pytest.mark.parametrize("category", ATTACK_CATEGORIES)
def test_sample_attack_flow_pulls_from_correct_category_pool(category):
    rng = random.Random(2)
    sample = sample_attack_flow(rng, category)
    assert sample.category == category
    assert sample.flow_record["source_pattern_ref"].startswith("nsl_kdd_")
    assert sample.flow_record["src_endpoint"] in GATEWAYS
    assert sample.flow_record["dst_endpoint"] == SERVER


def test_start_burst_unknown_category_raises():
    with pytest.raises(ValueError):
        start_burst("infiltration")  # spec's old CICIDS2017 naming, not a real NSL-KDD category


def test_start_burst_known_category():
    burst = start_burst("dos")
    assert burst.category == "dos"
    assert burst.ticks_remaining > 0


def test_next_flow_no_active_burst_always_normal():
    rng = random.Random(3)
    burst = BurstState()
    for _ in range(20):
        sample, burst = next_flow(rng, burst)
        assert sample.category == "normal"
        assert burst.ticks_remaining == 0


def test_next_flow_burst_eventually_clears():
    rng = random.Random(4)
    burst = start_burst("probe")
    categories_seen = set()
    for _ in range(burst.ticks_remaining + 5):
        sample, burst = next_flow(rng, burst)
        categories_seen.add(sample.category)
    assert burst == BurstState()
    # With a burst active and a >0 anomalous-draw probability, we should see
    # at least some "probe" samples mixed in with "normal" ones.
    assert "probe" in categories_seen
    assert "normal" in categories_seen


def test_next_flow_burst_decrements_each_tick_regardless_of_draw():
    rng = random.Random(5)
    burst = start_burst("r2l")
    initial_remaining = burst.ticks_remaining
    _, burst = next_flow(rng, burst)
    assert burst.ticks_remaining in (initial_remaining - 1, 0)
