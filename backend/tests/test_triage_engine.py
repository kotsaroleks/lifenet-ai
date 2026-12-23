from app.ecg_generator import EcgGenerator
from app.triage_engine import can_evaluate, classify, detect_beats, extract_features
from app.vitals_generator import VitalsGenerator

SAMPLE_RATE_HZ = 500
SAMPLES_PER_FRAME = 100
FRAME_DT = SAMPLES_PER_FRAME / SAMPLE_RATE_HZ  # 0.2s


def _simulate(scenario: str, seed: int, duration_s: float = 8.0):
    """Stream a scenario through the real generators + detector for `duration_s`
    seconds and return (timestamps, samples, latest_vitals) covering that window.
    """
    ecg = EcgGenerator(scenario=scenario, seed=seed)
    vitals = VitalsGenerator(scenario=scenario, seed=seed)

    timestamps: list[float] = []
    samples: list[float] = []
    latest_vitals: dict = {}

    n_frames = int(duration_s / FRAME_DT)
    for i in range(n_frames):
        t_start = i * FRAME_DT
        latest_vitals = vitals.step(FRAME_DT)
        frame = ecg.sample_frame(
            t_start=t_start,
            n_samples=SAMPLES_PER_FRAME,
            sample_rate_hz=SAMPLE_RATE_HZ,
            current_hr_bpm=latest_vitals["heart_rate_bpm"],
        )
        for j, value in enumerate(frame.samples_mv):
            timestamps.append(t_start + j / SAMPLE_RATE_HZ)
            samples.append(value)

    return timestamps, samples, latest_vitals


def _no_stroke_context():
    return {"stroke_scale": {"facial_droop": False, "arm_drift": False, "speech_slurred": False}, "last_known_well_minutes": 999}


def _positive_stroke_context():
    return {"stroke_scale": {"facial_droop": True, "arm_drift": True, "speech_slurred": True}, "last_known_well_minutes": 30}


def test_stemi_scenario_classifies_as_stemi():
    timestamps, samples, latest_vitals = _simulate("STEMI", seed=10)
    beats = detect_beats(timestamps, samples)
    assert len(beats) >= 3

    features = extract_features(beats, elapsed_s=timestamps[-1], latest_vitals=latest_vitals)
    assert can_evaluate(features)

    result = classify(features, _no_stroke_context())
    assert result.suspected_condition == "STEMI"
    assert result.confidence > 0.5
    assert any("ST elevation" in flag for flag in result.ecg_flags)


def test_neither_scenario_classifies_as_routine():
    timestamps, samples, latest_vitals = _simulate("Neither", seed=11)
    beats = detect_beats(timestamps, samples)
    features = extract_features(beats, elapsed_s=timestamps[-1], latest_vitals=latest_vitals)

    result = classify(features, _no_stroke_context())
    assert result.suspected_condition == "Routine"


def test_stroke_scenario_classifies_as_stroke_suspect_with_no_ecg_finding():
    timestamps, samples, latest_vitals = _simulate("Stroke", seed=12)
    beats = detect_beats(timestamps, samples)
    features = extract_features(beats, elapsed_s=timestamps[-1], latest_vitals=latest_vitals)

    result = classify(features, _positive_stroke_context())
    assert result.suspected_condition == "Stroke-suspect"
    assert result.ecg_flags == ["No acute ST changes (ECG not diagnostic for stroke)"]
    assert any("last known well" in flag for flag in result.vitals_flags)


def test_stroke_scale_below_threshold_falls_back_to_routine():
    timestamps, samples, latest_vitals = _simulate("Stroke", seed=13)
    beats = detect_beats(timestamps, samples)
    features = extract_features(beats, elapsed_s=timestamps[-1], latest_vitals=latest_vitals)

    weak_context = {
        "stroke_scale": {"facial_droop": True, "arm_drift": False, "speech_slurred": False},
        "last_known_well_minutes": 30,
    }
    result = classify(features, weak_context)
    assert result.suspected_condition == "Routine"


def test_end_to_end_latency_under_five_seconds():
    """First point at which the STEMI scenario becomes classifiable should
    land well inside the demo's <5s success criterion."""
    ecg = EcgGenerator(scenario="STEMI", seed=14)
    vitals = VitalsGenerator(scenario="STEMI", seed=14)

    timestamps: list[float] = []
    samples: list[float] = []
    latest_vitals: dict = {}

    for i in range(int(10.0 / FRAME_DT)):
        t_start = i * FRAME_DT
        latest_vitals = vitals.step(FRAME_DT)
        frame = ecg.sample_frame(
            t_start=t_start,
            n_samples=SAMPLES_PER_FRAME,
            sample_rate_hz=SAMPLE_RATE_HZ,
            current_hr_bpm=latest_vitals["heart_rate_bpm"],
        )
        for j, value in enumerate(frame.samples_mv):
            timestamps.append(t_start + j / SAMPLE_RATE_HZ)
            samples.append(value)

        beats = detect_beats(timestamps, samples)
        features = extract_features(beats, elapsed_s=timestamps[-1], latest_vitals=latest_vitals)
        if can_evaluate(features):
            result = classify(features, _no_stroke_context())
            if result.suspected_condition == "STEMI":
                assert timestamps[-1] < 5.0
                return

    raise AssertionError("STEMI was never classified within the simulated window")


def test_detect_beats_on_a_full_buffer_fits_well_inside_a_frame():
    import random
    import time

    from app.triage_engine import detect_beats

    rng = random.Random(1)
    timestamps = [i / 500 for i in range(2500)]
    samples = [rng.random() for _ in timestamps]
    started = time.perf_counter()
    detect_beats(timestamps, samples)
    assert time.perf_counter() - started < 0.05
