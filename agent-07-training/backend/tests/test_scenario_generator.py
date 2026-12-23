import random

from app.scenario_generator import generate_scenario, public_decision_points


def test_generate_scenario_explicit_case_type():
    scenario = generate_scenario("cardiac", None, random.Random(1))
    assert scenario.case_type == "cardiac"
    assert scenario.scenario_id.startswith("scn_")
    assert len(scenario.decision_points) == 3


def test_generate_scenario_random_resolves_to_a_real_case_type():
    scenario = generate_scenario("random", None, random.Random(2))
    assert scenario.case_type in ("cardiac", "trauma", "respiratory", "stroke")


def test_generate_scenario_random_personalized_biases_toward_weak_area():
    # Base (unbiased) stroke weight is ~17.5% given the 4 templates' relative
    # weights; with the 2x personalization multiplier it should land near
    # ~30%. Use a large sample and a threshold with generous margin above the
    # unbiased baseline to avoid sampling-noise flakiness (this is a loose
    # plausibility check, not a precise distribution test).
    rng = random.Random(99)
    results = [generate_scenario("random", "Medicine: Neurology", rng).case_type for _ in range(2000)]
    stroke_count = results.count("stroke")
    assert stroke_count / len(results) > 0.24


def test_case_mix_weight_source_carries_raw_pct_and_relative_weight():
    scenario = generate_scenario("cardiac", None, random.Random(3))
    src = scenario.case_mix_weight_source
    assert src["raw_pct"] == 9.2
    assert src["source"] == "real"
    assert 0 < src["relative_sampling_weight"] < 1


def test_stroke_case_mix_weight_source_is_labeled_estimated():
    scenario = generate_scenario("stroke", None, random.Random(4))
    src = scenario.case_mix_weight_source
    assert src["source"] == "estimated"
    assert src["note"] is not None


def test_public_decision_points_strips_recommended_choice_and_note():
    scenario = generate_scenario("trauma", None, random.Random(5))
    public = public_decision_points(scenario.decision_points)
    for dp in public:
        assert "recommended_choice" not in dp
        assert "note" not in dp
        assert "point_id" in dp
        assert "options" in dp
    # original (server-side) list is untouched
    assert all("recommended_choice" in dp for dp in scenario.decision_points)


def test_deterministic_for_same_rng_seed():
    a = generate_scenario("respiratory", None, random.Random(123))
    b = generate_scenario("respiratory", None, random.Random(123))
    assert a.synthea_patient_ref == b.synthea_patient_ref
    assert a.presentation == b.presentation
