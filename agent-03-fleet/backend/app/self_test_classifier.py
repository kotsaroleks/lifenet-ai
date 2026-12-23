"""Self-test / mechanical-subsystem failure-mode classifier.

Trained once, at process startup, on the real UCI AI4I 2020 Predictive
Maintenance Dataset (archive.ics.uci.edu, dataset 601, CC BY 4.0). AI4I's
features are literally industrial milling-machine sensor readings, not
defibrillator telemetry -- no public dataset of real EMS device self-test
failures exists. This is an honest structural analog: the same
feature-to-failure-label relationship shape, reframed with generic
subsystem-sensor names -- not a claim that these are literal LIFEPAK readings.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from app.config import settings

FEATURE_COLUMNS = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
TARGET_COLUMN = "Machine failure"

# AI4I's own failure-mode indicator columns, renamed to generic device-subsystem
# analogs for the self-test payload (see module docstring on why).
FLAG_COLUMNS = {
    "TWF": "wear_pattern_flag",
    "HDF": "thermal_flag",
    "PWF": "power_subsystem_flag",
    "OSF": "strain_flag",
    "RNF": "random_flag",
}


@dataclass
class SelfTestResult:
    risk_score: float
    result: str  # "PASS" | "FAIL"
    flags: list[str] = field(default_factory=list)


class SelfTestClassifier:
    def __init__(self, csv_path: str, seed: int = 42) -> None:
        self._df = pd.read_csv(csv_path)
        self._model = GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=seed)
        self._model.fit(self._df[FEATURE_COLUMNS], self._df[TARGET_COLUMN])

    @property
    def row_count(self) -> int:
        return len(self._df)

    def evaluate_holdout_auc(self, seed: int = 42) -> float:
        """Trains a fresh model on a held-out split -- decoupled from the
        production model above, which trains on the full dataset since its
        job is to score assigned rows, not to demonstrate generalization."""
        X, y = self._df[FEATURE_COLUMNS], self._df[TARGET_COLUMN]
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=seed, stratify=y
        )
        model = GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=seed)
        model.fit(X_train, y_train)
        preds = model.predict_proba(X_test)[:, 1]
        return roc_auc_score(y_test, preds)

    def evaluate_row(self, row_index: int) -> SelfTestResult:
        row = self._df.iloc[row_index % len(self._df)]
        features = row[FEATURE_COLUMNS].to_frame().T
        risk_score = float(self._model.predict_proba(features)[0, 1])
        result = "FAIL" if risk_score >= settings.self_test_fail_threshold else "PASS"
        flags = [label for col, label in FLAG_COLUMNS.items() if row[col] == 1]
        return SelfTestResult(risk_score=risk_score, result=result, flags=flags)


_classifier: SelfTestClassifier | None = None


def get_classifier() -> SelfTestClassifier:
    global _classifier
    if _classifier is None:
        _classifier = SelfTestClassifier(settings.ai4i_csv)
    return _classifier
