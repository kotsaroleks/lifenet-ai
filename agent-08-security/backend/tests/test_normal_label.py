from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import app.detection_service as detection_service
from app.config import settings


BASE_TIME = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _observe(service, index, *, category, anomaly_score):
    return service.observe(
        source_pattern_ref=f"normal-label-{category}-{index}",
        src_endpoint=f"endpoint-{index:02d}.demo.local",
        category=category,
        anomaly_score=anomaly_score,
        now=BASE_TIME + timedelta(seconds=0.25 * index),
    )


def test_ac1_anomaly_type_labels_include_normal_label():
    assert detection_service.ANOMALY_TYPE_LABELS == {
        "normal": "Anomalous Network Traffic Pattern",
        "dos": "Anomalous DoS Traffic Pattern",
        "probe": "Anomalous Network Probing Pattern",
        "r2l": "Anomalous Remote-to-Local Access Pattern",
        "u2r": "Anomalous Privilege-Escalation Pattern",
    }


def test_ac2_anomalous_normal_flows_escalate_with_network_traffic_label(monkeypatch):
    monkeypatch.setattr(detection_service, "get_classifier", lambda: SimpleNamespace(threshold=0.5))
    service = detection_service.DetectionService()
    results = [
        _observe(service, index, category="normal", anomaly_score=0.9)
        for index in range(settings.detection_min_anomalous_floor)
    ]

    escalation = results[-1]
    assert escalation.action == "new_incident"
    assert escalation.anomaly_type == "Anomalous Network Traffic Pattern"


def test_ac3_dominant_dos_anomalies_keep_dos_label(monkeypatch):
    monkeypatch.setattr(detection_service, "get_classifier", lambda: SimpleNamespace(threshold=0.5))
    service = detection_service.DetectionService()
    floor = settings.detection_min_anomalous_floor
    dos_count = floor // 2 + 1
    categories = ["dos"] * dos_count + ["probe"] * (floor - dos_count)
    results = [
        _observe(service, index, category=category, anomaly_score=0.9)
        for index, category in enumerate(categories)
    ]

    escalation = results[-1]
    assert escalation.action == "new_incident"
    assert escalation.anomaly_type == "Anomalous DoS Traffic Pattern"


def test_ac4_normal_score_flows_never_escalate(monkeypatch):
    monkeypatch.setattr(detection_service, "get_classifier", lambda: SimpleNamespace(threshold=0.5))
    service = detection_service.DetectionService()
    results = [
        _observe(service, index, category="normal", anomaly_score=0.1)
        for index in range(settings.detection_min_anomalous_floor * 2)
    ]

    assert all(result.action == "none" for result in results)
