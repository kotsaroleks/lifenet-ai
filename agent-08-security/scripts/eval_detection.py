"""Deterministic, offline evaluation harness for the detection service."""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sklearn.model_selection import train_test_split


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app import classifier as classifier_module  # noqa: E402
from app.classifier import AnomalyClassifier  # noqa: E402
from app.config import settings  # noqa: E402
from app.detection_service import DetectionService  # noqa: E402
from app.nsl_kdd_data import FEATURE_COLUMNS, category_of, load_dataframe  # noqa: E402


BURST_COUNT_PER_CATEGORY = 100
BACKGROUND_TICKS = 14400
GAP_TICKS = 240
CATEGORIES = ("dos", "probe", "r2l", "u2r")
T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
FIXED_ENDPOINT = "gateway-eval.demo.local"
CONFIG_KEYS = (
    "detection_window_seconds",
    "detection_anomaly_rate_threshold",
    "detection_min_anomalous_floor",
    "detection_cooldown_seconds",
)

_ROWS_CACHE: dict[str, list[dict[str, Any]]] | None = None


def _classifier_for_repo() -> AnomalyClassifier:
    """Load the committed artifact even when the caller's cwd is not backend/."""
    artifact_path = Path(settings.anomaly_classifier_path)
    meta_path = Path(settings.anomaly_classifier_meta_path)
    if not artifact_path.is_absolute():
        artifact_path = REPO_ROOT / "backend" / artifact_path
    if not meta_path.is_absolute():
        meta_path = REPO_ROOT / "backend" / meta_path

    if classifier_module._classifier is None:
        classifier_module._classifier = AnomalyClassifier(str(artifact_path), str(meta_path))
    return classifier_module._classifier


def _load_half_a() -> dict[str, list[dict[str, Any]]]:
    """Load and score exactly half A of the prescribed KDDTest+ split."""
    global _ROWS_CACHE
    if _ROWS_CACHE is not None:
        return _ROWS_CACHE

    test_path = Path(settings.nsl_kdd_test_path)
    if not test_path.is_absolute():
        test_path = REPO_ROOT / "backend" / test_path
    df = load_dataframe(test_path)
    X = df[FEATURE_COLUMNS]
    y = (df["label"] != "normal").astype(int)
    X_a, _, y_a, _ = train_test_split(X, y, test_size=0.5, stratify=y, random_state=42)

    classifier = _classifier_for_repo()
    scores = classifier._pipeline.predict_proba(X_a)[:, 1]
    normal_rows: list[dict[str, Any]] = []
    attack_rows: dict[str, list[dict[str, Any]]] = {category: [] for category in CATEGORIES}

    for row_index, score in zip(X_a.index, scores):
        label = str(df.at[row_index, "label"])
        category = category_of(label)
        row = {
            "id": f"kddtest_half_a_{row_index}",
            "feature_row": X_a.loc[row_index].to_dict(),
            "score": float(score),
            "category": "normal" if label == "normal" else category,
        }
        if label == "normal":
            normal_rows.append(row)
        else:
            if category not in CATEGORIES:
                raise ValueError(f"unexpected attack category: {category!r}")
            attack_rows[category].append(row)

    _ROWS_CACHE = {"normal": normal_rows, **attack_rows}
    return _ROWS_CACHE


def _observe(service: DetectionService, row: dict[str, Any], now: datetime):
    return service.observe(
        source_pattern_ref=row["id"],
        src_endpoint=FIXED_ENDPOINT,
        category=row["category"],
        anomaly_score=row["score"],
        now=now,
    )


def _run_background(rows: dict[str, list[dict[str, Any]]]) -> int:
    rng = random.Random(42)
    service = DetectionService()
    false_incidents = 0
    tick = float(settings.telemetry_tick_interval_s)
    for k in range(BACKGROUND_TICKS):
        row = rng.choice(rows["normal"])
        result = _observe(service, row, T0 + timedelta(seconds=k * tick))
        if result.action == "new_incident":
            false_incidents += 1
    return false_incidents


def _run_bursts(rows: dict[str, list[dict[str, Any]]]) -> dict[str, float]:
    rng = random.Random(43)
    service = DetectionService()
    detected: dict[str, int] = {category: 0 for category in CATEGORIES}
    tick = float(settings.telemetry_tick_interval_s)
    k = 0

    for category in CATEGORIES:
        for burst_number in range(BURST_COUNT_PER_CATEGORY):
            burst_detected = False
            for _ in range(int(settings.attack_burst_ticks)):
                if rng.random() < float(settings.attack_burst_anomalous_prob):
                    row = rng.choice(rows[category])
                else:
                    row = rng.choice(rows["normal"])
                result = _observe(service, row, T0 + timedelta(seconds=k * tick))
                burst_detected = burst_detected or result.action != "none"
                k += 1
            if burst_detected:
                detected[category] += 1

            if not (category == CATEGORIES[-1] and burst_number == BURST_COUNT_PER_CATEGORY - 1):
                for _ in range(GAP_TICKS):
                    row = rng.choice(rows["normal"])
                    _observe(service, row, T0 + timedelta(seconds=k * tick))
                    k += 1

    return {category: detected[category] / BURST_COUNT_PER_CATEGORY for category in CATEGORIES}


def _validate_config(config: dict[str, Any]) -> None:
    if set(config) != set(CONFIG_KEYS):
        raise ValueError(f"config keys must be exactly: {', '.join(CONFIG_KEYS)}")
    for key in CONFIG_KEYS:
        value = config[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError(f"{key} must be a finite number")
    if config["detection_window_seconds"] < 0:
        raise ValueError("detection_window_seconds must be non-negative")
    if not 0 <= config["detection_anomaly_rate_threshold"] <= 1:
        raise ValueError("detection_anomaly_rate_threshold must be between 0 and 1")
    if config["detection_min_anomalous_floor"] < 0 or int(config["detection_min_anomalous_floor"]) != config["detection_min_anomalous_floor"]:
        raise ValueError("detection_min_anomalous_floor must be a non-negative integer")
    if config["detection_cooldown_seconds"] < 0:
        raise ValueError("detection_cooldown_seconds must be non-negative")


def run_config(config: dict) -> dict:
    """Replay background and burst traffic for one detection configuration."""
    if not isinstance(config, dict):
        raise ValueError("config must be a JSON object")
    _validate_config(config)
    rows = _load_half_a()
    original = {key: getattr(settings, key) for key in CONFIG_KEYS}
    try:
        for key in CONFIG_KEYS:
            setattr(settings, key, config[key])
        background_false_incidents = _run_background(rows)
        detected_share = _run_bursts(rows)
    finally:
        for key, value in original.items():
            setattr(settings, key, value)

    return {
        "config": dict(config),
        "background_false_incidents": int(background_false_incidents),
        "detected_share": detected_share,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config-json", required=True)
    args = parser.parse_args()
    try:
        config = json.loads(args.config_json)
        result = run_config(config)
    except (ValueError, TypeError, json.JSONDecodeError, OSError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, separators=(",", ":"), sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
