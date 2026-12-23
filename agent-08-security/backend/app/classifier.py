"""Loads the committed, pre-trained anomaly classifier artifact (see
scripts/train_classifier.py -- a real RandomForestClassifier fit on the real
NSL-KDD benchmark). Never retrains at request time or container startup
beyond a one-time joblib.load(); see README for why."""

from __future__ import annotations

import json
from pathlib import Path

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

    def score(self, feature_row: dict) -> float:
        """Returns predict_proba for the anomalous class, in [0, 1]."""
        row_df = pd.DataFrame([feature_row])[FEATURE_COLUMNS]
        return float(self._pipeline.predict_proba(row_df)[0, 1])


_classifier: AnomalyClassifier | None = None


def get_classifier() -> AnomalyClassifier:
    global _classifier
    if _classifier is None:
        _classifier = AnomalyClassifier(settings.anomaly_classifier_path, settings.anomaly_classifier_meta_path)
    return _classifier
