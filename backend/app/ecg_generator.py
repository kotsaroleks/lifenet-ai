"""Synthetic single-lead (Lead II) ECG generator.

Produces a clinically-*shaped* waveform via a sum-of-Gaussians P-QRS-T model
(a simplified, direct time-domain version of the McSharry synthetic-ECG
approach) plus an optional ST-segment elevation shelf for the STEMI-pattern
scenario. This is NOT derived from real patient data or MIMIC-IV-ECG
recordings -- it is a parametric signal chosen to have realistic morphology
for the demo. Only Lead II is modeled; any "12-lead" view is a cosmetic,
client-side derivation of this single signal (see frontend ECGTrace.tsx).
"""

from __future__ import annotations

import bisect
import math
import random
from dataclasses import dataclass

# (name, amplitude_mv, center_s relative to R-peak, width_s)
_NORMAL_SINUS_TEMPLATE: list[tuple[str, float, float, float]] = [
    ("P", 0.15, -0.20, 0.025),
    ("Q", -0.15, -0.05, 0.008),
    ("R", 1.20, 0.00, 0.010),
    ("S", -0.25, 0.04, 0.010),
    ("T", 0.30, 0.27, 0.05),
]

_ST_START_S = 0.06  # J point, relative to R-peak
_ST_END_S = 0.15  # T onset, relative to R-peak
_ST_TAU_S = 0.01  # sigmoid shelf sharpness

_MIN_HR_BPM = 30.0
_MAX_HR_BPM = 220.0
_BEAT_INFLUENCE_S = 0.5  # beats farther than this from t contribute ~0


def _gaussian_sum(t_rel: float, components: list[tuple[str, float, float, float]]) -> float:
    total = 0.0
    for _name, amplitude, center, width in components:
        total += amplitude * math.exp(-((t_rel - center) ** 2) / (2 * width * width))
    return total


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _st_shelf(t_rel: float, elevation_mv: float) -> float:
    if elevation_mv == 0.0:
        return 0.0
    return elevation_mv * (
        _sigmoid((t_rel - _ST_START_S) / _ST_TAU_S) - _sigmoid((t_rel - _ST_END_S) / _ST_TAU_S)
    )


@dataclass
class EcgFrame:
    samples_mv: list[float]
    st_elevation_target_mv: float  # ground-truth generator setting, for test/debug only


class EcgGenerator:
    """Streams a synthetic Lead II waveform, beat-by-beat, in real time.

    Heart rate is driven live by the accompanying vitals generator: callers
    pass the current HR (bpm) into `sample_frame` on every tick, and beats
    are scheduled forward from that.
    """

    def __init__(self, scenario: str, seed: int | None = None) -> None:
        self.scenario = scenario
        self._rng = random.Random(seed)

        self.st_elevation_mv = self._rng.uniform(0.25, 0.40) if scenario == "STEMI" else 0.0
        self._t_wave_gain = 1.3 if scenario == "STEMI" else 1.0

        # R-peak times (seconds since run start), extended lazily as needed.
        self._r_peak_times: list[float] = [0.0]

    def _components(self) -> list[tuple[str, float, float, float]]:
        comps = []
        for name, amplitude, center, width in _NORMAL_SINUS_TEMPLATE:
            if name == "T":
                amplitude = amplitude * self._t_wave_gain
            comps.append((name, amplitude, center, width))
        return comps

    def _ensure_beats_until(self, t_max: float, current_hr_bpm: float) -> None:
        hr = min(max(current_hr_bpm, _MIN_HR_BPM), _MAX_HR_BPM)
        while self._r_peak_times[-1] < t_max:
            last = self._r_peak_times[-1]
            base_rr = 60.0 / hr
            jitter = self._rng.uniform(-0.04, 0.04)
            rr = base_rr * (1.0 + jitter)
            self._r_peak_times.append(last + rr)

    def _sample_at(self, t: float) -> float:
        idx = bisect.bisect_right(self._r_peak_times, t) - 1
        idx = max(0, idx)
        prev_r = self._r_peak_times[idx]
        next_r = (
            self._r_peak_times[idx + 1] if idx + 1 < len(self._r_peak_times) else prev_r + 0.8
        )

        components = self._components()
        value = 0.0
        for r_peak in (prev_r, next_r):
            t_rel = t - r_peak
            if abs(t_rel) > _BEAT_INFLUENCE_S:
                continue
            value += _gaussian_sum(t_rel, components)
            value += _st_shelf(t_rel, self.st_elevation_mv)

        baseline_wander = 0.02 * math.sin(2 * math.pi * 0.3 * t)
        measurement_noise = self._rng.gauss(0, 0.012)
        return value + baseline_wander + measurement_noise

    def sample_frame(
        self,
        t_start: float,
        n_samples: int,
        sample_rate_hz: int,
        current_hr_bpm: float,
    ) -> EcgFrame:
        dt = 1.0 / sample_rate_hz
        t_end = t_start + n_samples * dt
        self._ensure_beats_until(t_end + 2.0, current_hr_bpm)

        samples = [self._sample_at(t_start + i * dt) for i in range(n_samples)]
        return EcgFrame(samples_mv=samples, st_elevation_target_mv=self.st_elevation_mv)
