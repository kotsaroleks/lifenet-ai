"""Loads the committed, pre-trained anomaly classifier artifact (see
scripts/train_classifier.py -- a real RandomForestClassifier fit on the real
NSL-KDD benchmark). Never retrains at request time or container startup
beyond a one-time joblib.load(); see README for why."""

from __future__ import annotations

import json
import math
from numbers import Real
from pathlib import Path
from typing import Sequence

import joblib
import pandas as pd

from app.config import settings
from app.nsl_kdd_data import FEATURE_COLUMNS


class AnomalyClassifier:
    def __init__(self, artifact_path: str, meta_path: str) -> None:
        self._pipeline = joblib.load(artifact_path)
        self._meta: dict = json.loads(Path(meta_path).read_text())

    @property
    def meta(self) -> dict:
        return self._meta

    @property
    def threshold(self) -> float:
        value = self._meta.get("threshold")
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(float(value)):
            raise ValueError("Classifier meta threshold must be a number in [0.0, 1.0]")
        threshold = float(value)
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Classifier meta threshold must be a number in [0.0, 1.0]")
        return threshold

    def score(self, feature_row: dict) -> float:
        """Returns predict_proba for the anomalous class, in [0, 1]."""
        row_df = pd.DataFrame([feature_row])[FEATURE_COLUMNS]
        return float(self._pipeline.predict_proba(row_df)[0, 1])


def select_lowest_threshold(
    scores: Sequence[float], labels: Sequence[int], min_precision: float
) -> float | None:
    if len(scores) == 0:
        return None

    for threshold in sorted(set(scores)):
        predicted = [score >= threshold for score in scores]
        predicted_positive = sum(predicted)
        if not predicted_positive:
            continue
        true_positive = sum(pred and label == 1 for pred, label in zip(predicted, labels))
        precision = true_positive / predicted_positive
        if precision >= min_precision:
            return float(threshold)
    return None


def binary_metrics(scores: Sequence[float], labels: Sequence[int], threshold: float) -> dict[str, float]:
    predictions = [score >= threshold for score in scores]
    true_positive = sum(pred and label == 1 for pred, label in zip(predictions, labels))
    false_positive = sum(pred and label != 1 for pred, label in zip(predictions, labels))
    false_negative = sum(not pred and label == 1 for pred, label in zip(predictions, labels))
    true_negative = sum(not pred and label != 1 for pred, label in zip(predictions, labels))

    total = len(predictions)
    predicted_positive = true_positive + false_positive
    actual_positive = true_positive + false_negative
    precision = true_positive / predicted_positive if predicted_positive else 0.0
    recall = true_positive / actual_positive if actual_positive else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "accuracy": (true_positive + true_negative) / total if total else 0.0,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


_classifier: AnomalyClassifier | None = None


def get_classifier() -> AnomalyClassifier:
    global _classifier
    if _classifier is None:
        _classifier = AnomalyClassifier(settings.anomaly_classifier_path, settings.anomaly_classifier_meta_path)
    return _classifier
