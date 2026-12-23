import json
from pathlib import Path

import pytest

from app.classifier import AnomalyClassifier, binary_metrics, select_lowest_threshold


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _artifact_path() -> Path:
    artifacts = sorted(BACKEND_DIR.rglob("*.joblib"))
    assert artifacts, "No committed joblib artifact found"
    return artifacts[0]


def _meta_path() -> Path:
    matches = sorted(BACKEND_DIR.rglob("anomaly_classifier_meta.json"))
    assert matches, "No committed anomaly_classifier_meta.json found"
    return matches[0]


def _write_meta(tmp_path, payload):
    path = tmp_path / "meta.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_ac1_threshold_is_float_from_meta(tmp_path):
    classifier = AnomalyClassifier(
        _artifact_path(), _write_meta(tmp_path, {"threshold": 0.3})
    )

    assert classifier.threshold == 0.3
    assert isinstance(classifier.threshold, float)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"threshold": 1.5},
        {"threshold": -0.1},
        {"threshold": "abc"},
    ],
)
def test_ac2_invalid_or_missing_threshold_raises_value_error(tmp_path, payload):
    classifier = AnomalyClassifier(_artifact_path(), _write_meta(tmp_path, payload))

    with pytest.raises(ValueError):
        _ = classifier.threshold


def test_ac3_is_anomalous_uses_inclusive_classifier_threshold(monkeypatch):
    from app import detection_service

    threshold = 0.3
    monkeypatch.setattr(
        detection_service, "get_classifier", lambda: type("Classifier", (), {"threshold": threshold})()
    )

    assert detection_service.is_anomalous(threshold) is True
    assert detection_service.is_anomalous(threshold - 1e-9) is False


def test_ac4_select_lowest_qualifying_threshold_with_ties_and_exact_precision():
    scores = [0.2, 0.2, 0.5, 0.8]
    labels = [1, 0, 1, 0]

    assert select_lowest_threshold(scores, labels, min_precision=0.5) == 0.2


@pytest.mark.parametrize(
    ("scores", "labels", "min_precision"),
    [([], [], 0.5), ([0.1, 0.2], [0, 0], 0.5), ([0.1, 0.2], [1, 0], 1.1)],
)
def test_ac5_select_lowest_threshold_returns_none_when_no_candidate_qualifies(
    scores, labels, min_precision
):
    assert select_lowest_threshold(scores, labels, min_precision) is None


def test_ac6_binary_metrics_match_hand_computed_values():
    # Predictions at 0.5: TP=1, FP=1, FN=1, TN=1.
    metrics = binary_metrics([0.9, 0.8, 0.2, 0.1], [1, 0, 1, 0], 0.5)

    assert metrics["accuracy"] == pytest.approx(0.5)
    assert metrics["precision"] == pytest.approx(0.5)
    assert metrics["recall"] == pytest.approx(0.5)
    assert metrics["f1"] == pytest.approx(0.5)


def test_ac6_binary_metrics_zero_cases_are_zero_without_exception():
    no_predicted_positives = binary_metrics([0.1, 0.2], [0, 1], 0.5)
    no_true_positives = binary_metrics([0.9, 0.1], [0, 0], 0.5)

    assert no_predicted_positives["precision"] == 0.0
    assert no_true_positives["recall"] == 0.0
    assert no_true_positives["f1"] == 0.0


def test_ac7_committed_meta_has_valid_threshold_and_test_row_metadata():
    meta = json.loads(_meta_path().read_text(encoding="utf-8"))
    threshold = meta["threshold"]

    assert isinstance(threshold, float)
    assert 0.0 < threshold <= 1.0
    assert meta["test_rows"] == 11272
    assert meta["threshold_selection"]["acceptance"] in {"PASS", "FAIL"}
    if meta["threshold_selection"]["acceptance"] == "FAIL":
        assert threshold == 0.5
