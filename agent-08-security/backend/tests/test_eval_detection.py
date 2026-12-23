from __future__ import annotations

import importlib
import inspect
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config import settings


SCRIPT_DIR = Path("/w/scripts")
if not SCRIPT_DIR.exists():
    SCRIPT_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

eval_detection = importlib.import_module("eval_detection")

BASELINE_CONFIG = {
    "detection_window_seconds": 15,
    "detection_anomaly_rate_threshold": 0.15,
    "detection_min_anomalous_floor": 5,
    "detection_cooldown_seconds": 20,
}


@pytest.fixture(scope="module")
def baseline_runs():
    return (
        eval_detection.run_config(dict(BASELINE_CONFIG)),
        eval_detection.run_config(dict(BASELINE_CONFIG)),
    )


def test_ac1_run_config_is_deterministic(baseline_runs):
    assert baseline_runs[0] == baseline_runs[1]


def test_ac2_attack_rows_use_declared_categories_and_non_demo_source():
    source = inspect.getsource(eval_detection)
    assert "demo_attack_pool.json" not in source
    assert "KDDTest+" in source or "nsl_kdd_test_path" in source
    assert tuple(eval_detection.CATEGORIES) == ("dos", "probe", "r2l", "u2r")

    # If the harness exposes its loaded/sample rows, validate them directly.
    exposed_rows = None
    for name in ("attack_rows", "ATTACK_ROWS", "sampled_attack_rows"):
        candidate = getattr(eval_detection, name, None)
        if candidate is not None:
            exposed_rows = candidate
            break
    if exposed_rows is None:
        return
    for row in exposed_rows:
        category = row.get("category") if isinstance(row, dict) else getattr(row, "category", None)
        assert category in eval_detection.CATEGORIES


def test_ac3_baseline_result_shape_and_ranges(baseline_runs):
    result = baseline_runs[0]
    assert isinstance(result["background_false_incidents"], int)
    assert result["background_false_incidents"] >= 0
    assert set(result["detected_share"]) == set(eval_detection.CATEGORIES)
    assert all(0 <= value <= 1 for value in result["detected_share"].values())


def test_ac4_run_config_restores_settings_after_success(monkeypatch):
    before = {key: getattr(settings, key) for key in BASELINE_CONFIG}

    monkeypatch.setattr(eval_detection, "BACKGROUND_TICKS", 1)
    monkeypatch.setattr(eval_detection, "BURST_COUNT_PER_CATEGORY", 1)
    changed = {
        "detection_window_seconds": 20.0,
        "detection_anomaly_rate_threshold": 0.2,
        "detection_min_anomalous_floor": 6,
        "detection_cooldown_seconds": 30.0,
    }
    eval_detection.run_config(changed)

    assert {key: getattr(settings, key) for key in BASELINE_CONFIG} == before


def test_ac4_run_config_restores_settings_when_run_raises(monkeypatch):
    before = {key: getattr(settings, key) for key in BASELINE_CONFIG}

    def fail_observe(self, **kwargs):
        raise RuntimeError("forced observe failure")

    monkeypatch.setattr(eval_detection.DetectionService, "observe", fail_observe)
    monkeypatch.setattr(eval_detection, "BACKGROUND_TICKS", 1)
    monkeypatch.setattr(eval_detection, "BURST_COUNT_PER_CATEGORY", 1)
    changed = {
        "detection_window_seconds": 20.0,
        "detection_anomaly_rate_threshold": 0.2,
        "detection_min_anomalous_floor": 6,
        "detection_cooldown_seconds": 30.0,
    }
    with pytest.raises(RuntimeError, match="forced observe failure"):
        eval_detection.run_config(changed)

    assert {key: getattr(settings, key) for key in BASELINE_CONFIG} == before


@pytest.mark.parametrize(
    "payload",
    ["{", "{}", json.dumps({"detection_window_seconds": "not-a-number"}), json.dumps({"unexpected": 1})],
)
def test_ac5_cli_rejects_invalid_empty_non_numeric_and_unknown_input(payload):
    completed = subprocess.run(
        [sys.executable, "/w/scripts/eval_detection.py", "--config-json", payload],
        cwd="/w/backend",
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2
    assert completed.stderr.strip()


def test_ac6_background_has_exact_tick_count_and_quarter_second_clock(monkeypatch):
    calls: list[tuple[int, datetime]] = []

    def observe(self, **kwargs):
        calls.append((0, kwargs["now"]))
        return SimpleNamespace(action="none")

    monkeypatch.setattr(eval_detection.DetectionService, "observe", observe)
    monkeypatch.setattr(eval_detection, "BURST_COUNT_PER_CATEGORY", 1)
    eval_detection.run_config(dict(BASELINE_CONFIG))

    assert len(calls) > eval_detection.BACKGROUND_TICKS
    times = [now for _, now in calls[:eval_detection.BACKGROUND_TICKS]]
    assert len(times) == eval_detection.BACKGROUND_TICKS
    assert all((later - earlier).total_seconds() == pytest.approx(0.25) for earlier, later in zip(times, times[1:]))
