import random

from app.case_mix import (
    CASE_MIX_WEIGHTS,
    PERSONALIZATION_BIAS_MULTIPLIER,
    base_relative_weights,
    effective_weights,
    sample_case_type,
)


def test_real_case_types_cite_real_source():
    for case_type in ("cardiac", "trauma", "respiratory"):
        weight = CASE_MIX_WEIGHTS[case_type]
        assert weight.source == "real"
        assert weight.source_label.startswith("nemsis_2024_national_report")


def test_stroke_is_clearly_labeled_estimated():
    weight = CASE_MIX_WEIGHTS["stroke"]
    assert weight.source == "estimated"
    assert weight.source_label == "documented_estimate_no_exact_nemsis_topline_category"
    assert weight.note is not None
    assert "does not break out" in weight.note or "do not break out" in weight.note


def test_base_relative_weights_sum_to_one():
    weights = base_relative_weights()
    assert abs(sum(weights.values()) - 1.0) < 1e-9
    assert set(weights.keys()) == {"cardiac", "trauma", "respiratory", "stroke"}


def test_effective_weights_unbiased_with_no_history():
    weights = effective_weights(None)
    assert weights == base_relative_weights()


def test_effective_weights_unknown_competency_area_falls_back_to_unbiased():
    weights = effective_weights("Some Unmapped Area")
    assert weights == base_relative_weights()


def test_effective_weights_biases_toward_mapped_case_type():
    base = base_relative_weights()
    biased = effective_weights("Medicine: Neurology")
    assert biased["stroke"] > base["stroke"]
    assert abs(sum(biased.values()) - 1.0) < 1e-9


def test_effective_weights_bias_ratio_matches_multiplier_before_renormalization():
    base = base_relative_weights()
    biased = effective_weights("Trauma")
    # biased[trauma] / base[trauma] should equal roughly the renormalized bias factor
    unnormalized_total = sum(base.values()) - base["trauma"] + base["trauma"] * PERSONALIZATION_BIAS_MULTIPLIER
    expected_trauma = (base["trauma"] * PERSONALIZATION_BIAS_MULTIPLIER) / unnormalized_total
    assert abs(biased["trauma"] - expected_trauma) < 1e-9


def test_sample_case_type_returns_valid_case_type():
    rng = random.Random(1)
    for _ in range(20):
        result = sample_case_type(None, rng)
        assert result in ("cardiac", "trauma", "respiratory", "stroke")


def test_sample_case_type_biased_sampling_shifts_distribution():
    rng_unbiased = random.Random(7)
    rng_biased = random.Random(7)
    unbiased_counts = {}
    biased_counts = {}
    for _ in range(500):
        u = sample_case_type(None, rng_unbiased)
        unbiased_counts[u] = unbiased_counts.get(u, 0) + 1
        b = sample_case_type("Medicine: Respiratory", rng_biased)
        biased_counts[b] = biased_counts.get(b, 0) + 1
    assert biased_counts.get("respiratory", 0) > unbiased_counts.get("respiratory", 0)
