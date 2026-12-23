from app.measure_library import MEASURE_REGISTRY, Case, not_applicable

_M1, _M2, _M3, _M4, _M5 = MEASURE_REGISTRY


def _get(measure_id: str):
    return next(m for m in MEASURE_REGISTRY if m.measure_id == measure_id)


# --- Measure 1: FMC -> ECG <= 10 min -----------------------------------------


def test_m1_passes_within_10_minutes():
    case = Case(
        case_id="c1", chief_complaint="Chest Pain", impression="STEMI",
        times={"patient_contact": "2026-01-01T09:00:00Z", "ecg_acquired": "2026-01-01T09:08:00Z"},
    )
    measure = _get("fmc_to_ecg_10min")
    assert measure.applies(case)
    result = measure.score(case)
    assert result.result == "PASS"
    assert result.evidence["elapsed_minutes"] == 8


def test_m1_fails_over_10_minutes_review_recommended():
    case = Case(
        case_id="c2", chief_complaint="Chest Pain", impression="STEMI",
        times={"patient_contact": "2026-01-01T09:00:00Z", "ecg_acquired": "2026-01-01T09:13:00Z"},
    )
    result = _get("fmc_to_ecg_10min").score(case)
    assert result.result == "FAIL"
    assert result.severity == "review_recommended"


def test_m1_severe_overshoot_is_urgent_review():
    case = Case(
        case_id="c3", chief_complaint="Chest Pain", impression="STEMI",
        times={"patient_contact": "2026-01-01T09:00:00Z", "ecg_acquired": "2026-01-01T09:25:00Z"},
    )
    result = _get("fmc_to_ecg_10min").score(case)
    assert result.result == "FAIL"
    assert result.severity == "urgent_review"


def test_m1_not_applicable_to_stroke_case():
    case = Case(case_id="c4", chief_complaint="Suspected Stroke", impression="Stroke", times={})
    assert not _get("fmc_to_ecg_10min").applies(case)


# --- Measure 2: Aspirin for STEMI --------------------------------------------


def test_m2_passes_when_aspirin_given():
    case = Case(
        case_id="c5", chief_complaint="Chest Pain", impression="STEMI", times={},
        medications=[{"name": "Aspirin", "dose": "324mg", "route": "PO"}],
    )
    result = _get("aspirin_stemi").score(case)
    assert result.result == "PASS"


def test_m2_fails_when_no_aspirin():
    case = Case(case_id="c6", chief_complaint="Chest Pain", impression="STEMI", times={}, medications=[])
    result = _get("aspirin_stemi").score(case)
    assert result.result == "FAIL"
    assert result.severity == "review_recommended"


def test_m2_not_applicable_to_cardiac_arrest():
    case = Case(case_id="c7", chief_complaint="Cardiac Arrest", impression="Cardiac Arrest", times={})
    assert not _get("aspirin_stemi").applies(case)


# --- Measure 3: Stroke on-scene <= 15 min ------------------------------------


def test_m3_passes_within_15_minutes():
    case = Case(
        case_id="c8", chief_complaint="Suspected Stroke", impression="Stroke",
        times={"scene_arrival": "2026-01-01T10:00:00Z", "scene_departure": "2026-01-01T10:12:00Z"},
    )
    result = _get("stroke_on_scene_15min").score(case)
    assert result.result == "PASS"


def test_m3_severe_overshoot_urgent_review():
    case = Case(
        case_id="c9", chief_complaint="Suspected Stroke", impression="Stroke",
        times={"scene_arrival": "2026-01-01T10:00:00Z", "scene_departure": "2026-01-01T10:35:00Z"},
    )
    result = _get("stroke_on_scene_15min").score(case)
    assert result.result == "FAIL"
    assert result.severity == "urgent_review"


# --- Measure 4: Stroke prehospital notification ------------------------------


def test_m4_passes_when_notified_before_arrival():
    case = Case(
        case_id="c10", chief_complaint="Suspected Stroke", impression="Stroke",
        times={"hospital_notified": "2026-01-01T10:20:00Z", "at_destination": "2026-01-01T10:40:00Z"},
    )
    result = _get("stroke_prehospital_notification").score(case)
    assert result.result == "PASS"


def test_m4_fails_when_never_notified():
    case = Case(
        case_id="c11", chief_complaint="Suspected Stroke", impression="Stroke",
        times={"at_destination": "2026-01-01T10:40:00Z"},
    )
    result = _get("stroke_prehospital_notification").score(case)
    assert result.result == "FAIL"


# --- Measure 5: Call to first compressions <= 150s ---------------------------


def test_m5_high_performance_tier():
    case = Case(
        case_id="c12", chief_complaint="Cardiac Arrest", impression="Cardiac Arrest",
        times={"unit_notified": "2026-01-01T11:00:00Z", "first_compression": "2026-01-01T11:01:20Z"},
    )
    result = _get("arrest_call_to_compressions_150s").score(case)
    assert result.result == "PASS"
    assert result.evidence["performance_tier"] == "high_performance"


def test_m5_minimal_standard_tier():
    case = Case(
        case_id="c13", chief_complaint="Cardiac Arrest", impression="Cardiac Arrest",
        times={"unit_notified": "2026-01-01T11:00:00Z", "first_compression": "2026-01-01T11:02:15Z"},
    )
    result = _get("arrest_call_to_compressions_150s").score(case)
    assert result.result == "PASS"
    assert result.evidence["performance_tier"] == "minimal_standard"


def test_m5_fails_and_urgent_review_over_300s():
    case = Case(
        case_id="c14", chief_complaint="Cardiac Arrest", impression="Cardiac Arrest",
        times={"unit_notified": "2026-01-01T11:00:00Z", "first_compression": "2026-01-01T11:06:00Z"},
    )
    result = _get("arrest_call_to_compressions_150s").score(case)
    assert result.result == "FAIL"
    assert result.severity == "urgent_review"
    assert result.evidence["performance_tier"] == "fail"


# --- Cross-cutting: N/A representation ---------------------------------------


def test_not_applicable_helper_shape():
    measure = _get("fmc_to_ecg_10min")
    result = not_applicable(measure)
    assert result.applicable is False
    assert result.result is None
    assert result.severity is None


def test_all_five_measures_registered_with_unique_ids():
    ids = [m.measure_id for m in MEASURE_REGISTRY]
    assert len(ids) == 5
    assert len(set(ids)) == 5


def test_other_noncardiac_case_has_no_applicable_measures():
    case = Case(case_id="c15", chief_complaint="Abdominal Pain", impression="Abdominal Pain", times={})
    assert not any(m.applies(case) for m in MEASURE_REGISTRY)
