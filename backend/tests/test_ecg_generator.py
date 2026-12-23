from app.ecg_generator import EcgGenerator
from app.vitals_generator import VitalsGenerator


def test_sample_frame_returns_expected_sample_count():
    gen = EcgGenerator(scenario="Neither", seed=1)
    frame = gen.sample_frame(t_start=0.0, n_samples=100, sample_rate_hz=500, current_hr_bpm=78)
    assert len(frame.samples_mv) == 100


def test_stemi_scenario_has_positive_st_elevation_in_expected_range():
    gen = EcgGenerator(scenario="STEMI", seed=2)
    assert 0.25 <= gen.st_elevation_mv <= 0.40


def test_non_stemi_scenarios_have_no_st_elevation():
    for scenario in ("Neither", "Stroke"):
        gen = EcgGenerator(scenario=scenario, seed=3)
        assert gen.st_elevation_mv == 0.0


def test_r_peak_spacing_tracks_target_heart_rate():
    gen = EcgGenerator(scenario="Neither", seed=4)
    hr_bpm = 60.0
    # Stream ~10s of frames at a fixed HR and let beats get scheduled forward.
    n_frames = 50
    samples_per_frame = 100
    sample_rate_hz = 500
    for i in range(n_frames):
        gen.sample_frame(
            t_start=i * samples_per_frame / sample_rate_hz,
            n_samples=samples_per_frame,
            sample_rate_hz=sample_rate_hz,
            current_hr_bpm=hr_bpm,
        )

    r_peaks = gen._r_peak_times  # noqa: SLF001 -- intentional white-box check
    rr_intervals = [b - a for a, b in zip(r_peaks[:-1], r_peaks[1:])]
    mean_rr = sum(rr_intervals) / len(rr_intervals)
    expected_rr = 60.0 / hr_bpm
    assert abs(mean_rr - expected_rr) / expected_rr < 0.05


def test_r_wave_peak_amplitude_is_near_template_value():
    gen = EcgGenerator(scenario="Neither", seed=5)
    # First R peak is at t=0; the QRS complex should reach close to the 1.2mV template amplitude.
    frame = gen.sample_frame(t_start=-0.02, n_samples=41, sample_rate_hz=1000, current_hr_bpm=70)
    assert max(frame.samples_mv) > 1.0


def test_vitals_generator_settles_near_scenario_targets():
    gen = VitalsGenerator(scenario="STEMI", seed=6)
    dt = 0.2
    last = None
    for _ in range(200):  # 40s simulated, well past the ~2-3s settling time
        last = gen.step(dt)

    assert 100 <= last["heart_rate_bpm"] <= 125
    assert 90 <= last["spo2_pct"] <= 97
    assert 140 <= last["bp_systolic"] <= 175


def test_vitals_generator_rejects_unknown_scenario():
    import pytest

    with pytest.raises(ValueError):
        VitalsGenerator(scenario="not-a-scenario")
