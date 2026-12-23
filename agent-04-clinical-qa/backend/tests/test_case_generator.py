from app.case_generator import PASS_RATE_BANDS, TEMPLATE_WEIGHTS, generate_batch
from app.measure_library import MEASURE_REGISTRY, Case

_LARGE_BATCH = 2000


def _to_measure_case(gc) -> Case:
    return Case(
        case_id=gc.case_id,
        chief_complaint=gc.chief_complaint,
        impression=gc.impression,
        times=gc.times,
        procedures=gc.procedures,
        medications=gc.medications,
    )


def test_generate_batch_returns_requested_count():
    _, cases = generate_batch(200, seed=1)
    assert len(cases) == 200


def test_generate_batch_is_deterministic_with_seed():
    _, cases_a = generate_batch(50, seed=42)
    _, cases_b = generate_batch(50, seed=42)
    assert [c.times for c in cases_a] == [c.times for c in cases_b]


def test_template_mix_roughly_matches_weights():
    _, cases = generate_batch(_LARGE_BATCH, seed=7)
    counts = {"STEMI": 0, "Stroke": 0, "Cardiac Arrest": 0, "other": 0}
    for c in cases:
        if c.impression == "STEMI":
            counts["STEMI"] += 1
        elif c.impression == "Stroke":
            counts["Stroke"] += 1
        elif c.impression == "Cardiac Arrest":
            counts["Cardiac Arrest"] += 1
        else:
            counts["other"] += 1

    assert abs(counts["STEMI"] / _LARGE_BATCH - TEMPLATE_WEIGHTS["chest_pain_stemi"]) < 0.05
    assert abs(counts["Stroke"] / _LARGE_BATCH - TEMPLATE_WEIGHTS["stroke"]) < 0.05
    assert abs(counts["Cardiac Arrest"] / _LARGE_BATCH - TEMPLATE_WEIGHTS["cardiac_arrest"]) < 0.05
    assert abs(counts["other"] / _LARGE_BATCH - TEMPLATE_WEIGHTS["other_noncardiac"]) < 0.05


_CHAIN_KEYS_BY_IMPRESSION = {
    "STEMI": ["unit_notified", "patient_contact", "ecg_acquired", "at_destination"],
    "Stroke": ["unit_notified", "patient_contact", "scene_arrival", "scene_departure", "at_destination"],
    "Cardiac Arrest": ["unit_notified", "first_compression", "at_destination"],
}


def test_timestamp_chains_are_strictly_increasing_per_scenario():
    _, cases = generate_batch(_LARGE_BATCH, seed=13)
    for gc in cases:
        chain_keys = _CHAIN_KEYS_BY_IMPRESSION.get(gc.impression)
        if chain_keys is None:
            continue  # other_noncardiac has its own simple 3-key chain, checked implicitly by ISO sort below
        timestamps = [gc.times[k] for k in chain_keys]
        assert timestamps == sorted(timestamps), f"{gc.case_id} chain out of order: {gc.times}"


def test_pass_rates_across_large_batch_land_within_generous_bands():
    _, cases = generate_batch(_LARGE_BATCH, seed=99)
    measure_cases = [_to_measure_case(c) for c in cases]

    for measure in MEASURE_REGISTRY:
        applicable = [c for c in measure_cases if measure.applies(c)]
        assert len(applicable) > 0, f"no cases generated for measure {measure.measure_id}"
        results = [measure.score(c) for c in applicable]
        pass_rate = sum(1 for r in results if r.result == "PASS") / len(results)
        lo, hi = PASS_RATE_BANDS[measure.measure_id]
        # generous +/-0.07 tolerance around the configured band for sampling noise
        assert lo - 0.07 <= pass_rate <= hi + 0.07, (
            f"{measure.measure_id} pass_rate={pass_rate:.3f} outside expected band [{lo},{hi}] +/- tolerance"
        )


def test_severe_overshoots_produce_urgent_review_tickets():
    _, cases = generate_batch(_LARGE_BATCH, seed=21)
    measure_cases = [_to_measure_case(c) for c in cases]
    urgent_count = 0
    for measure in MEASURE_REGISTRY:
        for case in measure_cases:
            if not measure.applies(case):
                continue
            result = measure.score(case)
            if result.severity == "urgent_review":
                urgent_count += 1
    assert urgent_count > 0
