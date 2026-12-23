"""Explainable rules/feature-threshold triage engine.

Reads the actual synthetic Lead II waveform (not oracle metadata from the
generator) plus live vitals and a per-run patient/stroke-scale context, and
classifies STEMI / Stroke-suspect / Routine with a concrete, documented
confidence formula and human-readable explain flags.

This is NOT a trained ML model and is NOT clinically validated -- see the
project README for the full disclaimer. It is a deliberately transparent
threshold cascade, chosen so a clinician reviewer can see exactly why an
alert was drafted.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import deque
from dataclasses import dataclass, field

from app.config import settings

# --- Beat detection -------------------------------------------------------

_REFRACTORY_S = 0.30  # caps detectable HR at ~200bpm
_RUNNING_MAX_WINDOW_S = 3.0
_PEAK_FRACTION_OF_RUNNING_MAX = 0.5

_J_POINT_OFFSET_S = 0.06
_ST_WINDOW_START_S = 0.02  # relative to J point
_ST_WINDOW_END_S = 0.08  # relative to J point
_PR_BASELINE_START_S = -0.12  # relative to R peak
_PR_BASELINE_END_S = -0.08  # relative to R peak


@dataclass
class Beat:
    r_peak_time_s: float
    st_elevation_mv: float


def detect_beats(timestamps_s: list[float], samples_mv: list[float]) -> list[Beat]:
    """Simple real-time-friendly R-peak detector with a refractory period.

    One pass: `window` holds the indices that can still be the running maximum,
    largest first. Timestamps must be ascending.
    """
    beats: list[Beat] = []
    last_peak_time: float | None = None
    window: deque[int] = deque()

    for i in range(len(samples_mv) - 1):
        while window and samples_mv[window[-1]] <= samples_mv[i]:
            window.pop()
        window.append(i)
        t = timestamps_s[i]
        while timestamps_s[window[0]] < t - _RUNNING_MAX_WINDOW_S:
            window.popleft()
        if i == 0:
            continue

        running_max = samples_mv[window[0]]
        if running_max <= 0:
            continue

        is_local_max = samples_mv[i] >= samples_mv[i - 1] and samples_mv[i] >= samples_mv[i + 1]
        above_threshold = samples_mv[i] >= _PEAK_FRACTION_OF_RUNNING_MAX * running_max

        if is_local_max and above_threshold:
            if last_peak_time is not None and (t - last_peak_time) < _REFRACTORY_S:
                continue
            st_elevation = _measure_st_elevation(t, timestamps_s, samples_mv)
            beats.append(Beat(r_peak_time_s=t, st_elevation_mv=st_elevation))
            last_peak_time = t

    return beats


def _mean_in_window(
    center_t: float, start_offset_s: float, end_offset_s: float, timestamps_s: list[float], samples_mv: list[float]
) -> float | None:
    window_start = center_t + start_offset_s
    window_end = center_t + end_offset_s
    values = samples_mv[bisect_left(timestamps_s, window_start) : bisect_right(timestamps_s, window_end)]
    if not values:
        return None
    return sum(values) / len(values)


def _measure_st_elevation(r_peak_time: float, timestamps_s: list[float], samples_mv: list[float]) -> float:
    j_point = r_peak_time + _J_POINT_OFFSET_S
    raw_st = _mean_in_window(j_point, _ST_WINDOW_START_S, _ST_WINDOW_END_S, timestamps_s, samples_mv)
    isoelectric = _mean_in_window(
        r_peak_time, _PR_BASELINE_START_S, _PR_BASELINE_END_S, timestamps_s, samples_mv
    )
    if raw_st is None or isoelectric is None:
        return 0.0
    return raw_st - isoelectric


# --- Feature aggregation ---------------------------------------------------


@dataclass
class FeatureSnapshot:
    beat_count: int
    elapsed_s: float
    mean_st_elevation_mv: float
    st_elevation_consistency: float
    mean_hr_bpm: float
    smoothed_vitals: dict


def extract_features(
    beats: list[Beat],
    elapsed_s: float,
    latest_vitals: dict,
    previous_smoothed_vitals: dict | None = None,
    ema_alpha: float = 0.3,
) -> FeatureSnapshot:
    window_beats = [
        b
        for b in beats
        if (elapsed_s - b.r_peak_time_s) <= settings.triage_window_s
    ][-settings.triage_window_beats :]

    if len(window_beats) >= 2:
        rr_intervals = [
            b.r_peak_time_s - a.r_peak_time_s for a, b in zip(window_beats[:-1], window_beats[1:])
        ]
        mean_rr = sum(rr_intervals) / len(rr_intervals)
        mean_hr_bpm = 60.0 / mean_rr if mean_rr > 0 else latest_vitals.get("heart_rate_bpm", 0.0)
    else:
        mean_hr_bpm = latest_vitals.get("heart_rate_bpm", 0.0)

    if window_beats:
        st_values = [b.st_elevation_mv for b in window_beats]
        mean_st = sum(st_values) / len(st_values)
        consistent = sum(1 for v in st_values if v >= settings.st_elevation_threshold_mv)
        consistency = consistent / len(st_values)
    else:
        mean_st = 0.0
        consistency = 0.0

    smoothed = dict(latest_vitals)
    if previous_smoothed_vitals:
        for key, value in smoothed.items():
            prev = previous_smoothed_vitals.get(key, value)
            smoothed[key] = ema_alpha * value + (1 - ema_alpha) * prev

    return FeatureSnapshot(
        beat_count=len(beats),
        elapsed_s=elapsed_s,
        mean_st_elevation_mv=mean_st,
        st_elevation_consistency=consistency,
        mean_hr_bpm=mean_hr_bpm,
        smoothed_vitals=smoothed,
    )


# --- Classification ---------------------------------------------------------


@dataclass
class TriageResult:
    suspected_condition: str  # "STEMI" | "Stroke-suspect" | "Routine"
    confidence: float
    recommended_pathway: str
    ecg_flags: list[str] = field(default_factory=list)
    vitals_flags: list[str] = field(default_factory=list)


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def can_evaluate(features: FeatureSnapshot) -> bool:
    return features.beat_count >= settings.triage_min_beats or features.elapsed_s >= settings.triage_min_elapsed_s


def classify(features: FeatureSnapshot, patient_context: dict) -> TriageResult:
    vitals = features.smoothed_vitals
    hr = vitals.get("heart_rate_bpm", 0.0)
    spo2 = vitals.get("spo2_pct", 100.0)
    bp_sys = vitals.get("bp_systolic", 0.0)

    if (
        features.mean_st_elevation_mv >= settings.st_elevation_threshold_mv
        and features.st_elevation_consistency >= settings.st_elevation_consistency_min
    ):
        return _classify_stemi(features, hr, spo2, bp_sys)

    stroke_flags = patient_context.get("stroke_scale", {})
    positive_count = sum(1 for v in stroke_flags.values() if v)
    if positive_count >= settings.stroke_scale_positive_count:
        return _classify_stroke(features, patient_context, hr, bp_sys, positive_count)

    return _classify_routine(hr, spo2, bp_sys)


def _classify_stemi(features: FeatureSnapshot, hr: float, spo2: float, bp_sys: float) -> TriageResult:
    normalized_st = _clamp(
        (features.mean_st_elevation_mv - settings.st_elevation_threshold_mv)
        / (settings.st_elevation_range_max_mv - settings.st_elevation_threshold_mv)
    )
    vitals_support = sum(
        [
            hr >= settings.tachycardia_hr_bpm,
            bp_sys >= settings.hypertension_systolic_stemi,
            spo2 <= settings.low_spo2_pct,
        ]
    ) / 3.0
    confidence = _clamp(
        0.5 * normalized_st + 0.3 * features.st_elevation_consistency + 0.2 * vitals_support
    )

    ecg_flags = [f"ST elevation {features.mean_st_elevation_mv:.2f} mV (lead II, synthetic)"]
    vitals_flags = []
    if hr >= settings.tachycardia_hr_bpm:
        vitals_flags.append("tachycardia")
    if bp_sys >= settings.hypertension_systolic_stemi:
        vitals_flags.append("hypertensive")
    if spo2 <= settings.low_spo2_pct:
        vitals_flags.append("hypoxic")

    return TriageResult(
        suspected_condition="STEMI",
        confidence=confidence,
        recommended_pathway="Cath Lab Activation — STEMI Protocol",
        ecg_flags=ecg_flags,
        vitals_flags=vitals_flags,
    )


def _classify_stroke(
    features: FeatureSnapshot, patient_context: dict, hr: float, bp_sys: float, positive_count: int
) -> TriageResult:
    neuro_score = positive_count / 3.0
    vitals_support = sum(
        [
            bp_sys >= settings.hypertension_systolic_stroke,
            70 <= hr <= 105,
        ]
    ) / 2.0
    last_known_well = patient_context.get("last_known_well_minutes", 999)
    onset_recency = 1.0 if last_known_well <= 60 else 0.5
    confidence = _clamp(0.6 * neuro_score + 0.25 * vitals_support + 0.15 * onset_recency)

    vitals_flags = []
    if bp_sys >= settings.hypertension_systolic_stroke:
        vitals_flags.append("hypertensive")
    vitals_flags.append(f"last known well {last_known_well} min")

    return TriageResult(
        suspected_condition="Stroke-suspect",
        confidence=confidence,
        recommended_pathway="Stroke Alert — CT/Neuro Activation",
        ecg_flags=["No acute ST changes (ECG not diagnostic for stroke)"],
        vitals_flags=vitals_flags,
    )


def _classify_routine(hr: float, spo2: float, bp_sys: float) -> TriageResult:
    normal_checks = [
        60 <= hr <= 100,
        spo2 >= 95,
        90 <= bp_sys <= 140,
    ]
    normal_fraction = sum(normal_checks) / len(normal_checks)
    confidence = _clamp(0.5 + 0.5 * normal_fraction)

    vitals_flags = ["within normal limits"] if normal_fraction == 1.0 else []
    if hr > 100:
        vitals_flags.append("mild tachycardia")
    if bp_sys > 140:
        vitals_flags.append("mild hypertension")

    return TriageResult(
        suspected_condition="Routine",
        confidence=confidence,
        recommended_pathway="Routine Transport — Standard ED Intake",
        ecg_flags=["No significant ST elevation detected"],
        vitals_flags=vitals_flags,
    )
