"""Battery remaining-useful-life (RUL) model.

Fits a rolling-window ordinary-least-squares linear regression directly on
the real, curated NASA PCoE Li-ion Battery Aging capacity-fade curves
(Saha & Goebel, 2007 -- see backend/app/data/nasa_pcoe_capacity_fade.csv and
scripts/fetch_and_curate_datasets.py for provenance). A rigid global
exponential-decay fit was deliberately avoided: these curves are close to
linear over most of their life with well-documented "capacity regeneration"
noise bumps (an artifact of rest periods between test batches in the original
experiment) that a global exponential would over/underfit -- a local rolling
window is simpler and more robust to that noise.

These are 18650-class lab cells cycled in a NASA test rig, NOT LIFEPAK's
actual battery chemistry/pack design -- the degradation *shape* is a
legitimate real-world physics analog; absolute days-to-failure numbers here
are illustrative, calibrated to these lab cells, not real defibrillator
batteries. See the project README.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.config import settings


@dataclass
class RulProjection:
    slope_pct_per_cycle: float
    is_degrading: bool
    cycles_to_threshold: float | None  # None if not currently degrading
    days_to_threshold: float | None


class BatteryRulModel:
    def __init__(self, csv_path: str) -> None:
        self._df = pd.read_csv(csv_path)

    def trajectory(self, battery_id: str) -> pd.DataFrame:
        return self._df[self._df["battery_id"] == battery_id].sort_values("cycle_number")

    def max_cycle(self, battery_id: str) -> int:
        return int(self.trajectory(battery_id)["cycle_number"].max())

    def capacity_at_cycle(self, battery_id: str, cycle_number: float) -> tuple[float, str]:
        """Real (interpolated) capacity if within the recorded range, else
        extrapolated from the current rolling-window fit. Returns
        (capacity_pct_of_rated, data_source)."""
        traj = self.trajectory(battery_id)
        max_recorded = traj["cycle_number"].max()

        if cycle_number <= max_recorded:
            capacity = float(np.interp(cycle_number, traj["cycle_number"], traj["capacity_pct_of_rated"]))
            return capacity, "observed"

        projection = self.project(battery_id, at_cycle=max_recorded)
        last_capacity = float(traj["capacity_pct_of_rated"].iloc[-1])
        extrapolated = last_capacity + projection.slope_pct_per_cycle * (cycle_number - max_recorded)
        return max(extrapolated, 0.0), "extrapolated"

    def project(self, battery_id: str, at_cycle: float) -> RulProjection:
        """Rolling-window linear fit using the last `rul_rolling_window` real
        observations up to (and including) `at_cycle`, projecting when
        capacity crosses the replacement threshold."""
        traj = self.trajectory(battery_id)
        window = traj[traj["cycle_number"] <= at_cycle].tail(settings.rul_rolling_window)

        if len(window) < 2:
            return RulProjection(0.0, False, None, None)

        slope, intercept = np.polyfit(window["cycle_number"], window["capacity_pct_of_rated"], 1)

        if slope >= -0.01:
            return RulProjection(float(slope), False, None, None)

        current_capacity = float(window["capacity_pct_of_rated"].iloc[-1])
        threshold = settings.capacity_replacement_threshold_pct
        cycles_to_threshold = max((threshold - current_capacity) / slope, 0.0)
        days_to_threshold = cycles_to_threshold / settings.cycles_per_day

        return RulProjection(float(slope), True, cycles_to_threshold, days_to_threshold)

    def projected_trend_points(self, battery_id: str, current_cycle: float, n_points: int = 10) -> list[tuple[float, float]]:
        """Points for the dashed projected-trend chart series, from the
        device's current position out to the threshold crossing (or a fixed
        horizon if not currently degrading)."""
        projection = self.project(battery_id, at_cycle=current_cycle)
        current_capacity, _ = self.capacity_at_cycle(battery_id, current_cycle)

        if not projection.is_degrading or projection.cycles_to_threshold is None:
            horizon = 20.0
        else:
            horizon = projection.cycles_to_threshold

        points = []
        for i in range(n_points + 1):
            cycle = current_cycle + horizon * (i / n_points)
            capacity = current_capacity + projection.slope_pct_per_cycle * (cycle - current_cycle)
            points.append((cycle, max(capacity, 0.0)))
        return points


_model: BatteryRulModel | None = None


def get_model() -> BatteryRulModel:
    global _model
    if _model is None:
        _model = BatteryRulModel(settings.nasa_capacity_fade_csv)
    return _model
