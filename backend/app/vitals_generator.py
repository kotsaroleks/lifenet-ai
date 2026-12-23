"""Synthetic vitals generator.

Each vital sign follows an Ornstein-Uhlenbeck (mean-reverting random walk)
process toward a per-scenario target, so values look like a real monitor
feed (noisy, but drifting toward a clinically plausible steady state)
rather than a pure random walk or a static number. Targets are chosen for
clinical plausibility, not fit to any real dataset (NEMSIS/CARES distributions
from the original spec are not used in this PoC).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

_KAPPA = 1.2  # mean-reversion rate (1/s) -- settles near target within ~2-3s


@dataclass(frozen=True)
class VitalTarget:
    mean: float
    std: float
    min_clamp: float
    max_clamp: float


@dataclass(frozen=True)
class ScenarioVitalsConfig:
    heart_rate_bpm: VitalTarget
    spo2_pct: VitalTarget
    resp_rate_bpm: VitalTarget
    bp_systolic: VitalTarget
    bp_diastolic: VitalTarget


SCENARIO_CONFIGS: dict[str, ScenarioVitalsConfig] = {
    "STEMI": ScenarioVitalsConfig(
        heart_rate_bpm=VitalTarget(112, 4, 40, 220),
        spo2_pct=VitalTarget(94, 1, 70, 100),
        resp_rate_bpm=VitalTarget(23, 1.5, 6, 50),
        bp_systolic=VitalTarget(156, 6, 60, 260),
        bp_diastolic=VitalTarget(97, 4, 30, 160),
    ),
    "Neither": ScenarioVitalsConfig(
        heart_rate_bpm=VitalTarget(78, 6, 40, 220),
        spo2_pct=VitalTarget(98, 0.7, 70, 100),
        resp_rate_bpm=VitalTarget(15, 1.5, 6, 50),
        bp_systolic=VitalTarget(122, 6, 60, 260),
        bp_diastolic=VitalTarget(78, 4, 30, 160),
    ),
    "Stroke": ScenarioVitalsConfig(
        heart_rate_bpm=VitalTarget(85, 6, 40, 220),
        spo2_pct=VitalTarget(96, 1, 70, 100),
        resp_rate_bpm=VitalTarget(17, 1.5, 6, 50),
        bp_systolic=VitalTarget(175, 8, 60, 260),
        bp_diastolic=VitalTarget(100, 5, 30, 160),
    ),
}


class _VitalProcess:
    def __init__(self, target: VitalTarget, rng: random.Random) -> None:
        self._target = target
        self._rng = rng
        # steady-state variance of an OU process = sigma^2 / (2*kappa)
        # => process sigma so the *steady-state* std matches target.std
        self._process_sigma = target.std * math.sqrt(2 * _KAPPA)
        self.value = target.mean

    def step(self, dt: float) -> float:
        drift = _KAPPA * (self._target.mean - self.value) * dt
        diffusion = self._process_sigma * math.sqrt(dt) * self._rng.gauss(0, 1)
        self.value = min(max(self.value + drift + diffusion, self._target.min_clamp), self._target.max_clamp)
        return self.value


class VitalsGenerator:
    def __init__(self, scenario: str, seed: int | None = None) -> None:
        if scenario not in SCENARIO_CONFIGS:
            raise ValueError(f"Unknown scenario: {scenario!r}")
        config = SCENARIO_CONFIGS[scenario]
        rng = random.Random(seed)
        self._heart_rate = _VitalProcess(config.heart_rate_bpm, rng)
        self._spo2 = _VitalProcess(config.spo2_pct, rng)
        self._resp_rate = _VitalProcess(config.resp_rate_bpm, rng)
        self._bp_systolic = _VitalProcess(config.bp_systolic, rng)
        self._bp_diastolic = _VitalProcess(config.bp_diastolic, rng)

    def step(self, dt: float) -> dict:
        return {
            "heart_rate_bpm": round(self._heart_rate.step(dt), 1),
            "spo2_pct": round(self._spo2.step(dt), 1),
            "resp_rate_bpm": round(self._resp_rate.step(dt), 1),
            "bp_systolic": round(self._bp_systolic.step(dt), 1),
            "bp_diastolic": round(self._bp_diastolic.step(dt), 1),
        }
