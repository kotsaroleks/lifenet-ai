from datetime import datetime, timedelta, timezone

from app.detection_service import DetectionService

BASE_TIME = datetime(2026, 7, 20, 12, 0, 0, tzinfo=timezone.utc)


def _tick(service, i, *, anomalous, category="normal", now=None):
    return service.observe(
        source_pattern_ref=f"nsl_kdd_{category}_{i}",
        src_endpoint=f"gateway-{(i % 8) + 1:02d}.demo.local",
        category=category,
        anomaly_score=0.9 if anomalous else 0.1,
        now=now if now is not None else BASE_TIME + timedelta(seconds=i),
    )


def test_below_threshold_never_escalates():
    service = DetectionService()
    # 20 normal + 3 anomalous -- count=3 stays below the floor of 5.
    for i in range(20):
        result = _tick(service, i, anomalous=False)
        assert result.action == "none"
    for i in range(20, 23):
        result = _tick(service, i, anomalous=True, category="dos")
        assert result.action == "none"


def test_qualifying_burst_escalates_exactly_once_then_updates():
    service = DetectionService()
    for i in range(10):
        _tick(service, i, anomalous=False)

    # 5th anomalous flow crosses both the floor (>=5) and the rate (>=0.15) thresholds.
    results = [_tick(service, 10 + j, anomalous=True, category="dos") for j in range(3)]
    assert all(r.action == "none" for r in results)  # counts 1,2,3 -- below floor

    result_4 = _tick(service, 13, anomalous=True, category="dos")
    assert result_4.action == "none"  # count=4, still below floor

    result_5 = _tick(service, 14, anomalous=True, category="dos")
    assert result_5.action == "new_incident"
    assert result_5.anomaly_type == "Anomalous DoS Traffic Pattern"
    assert result_5.anomalous_flows == 5
    assert 0.0 < result_5.confidence <= 1.0

    result_6 = _tick(service, 15, anomalous=True, category="dos")
    assert result_6.action == "incident_updated"
    assert result_6.anomalous_flows == 6


def test_sustained_anomalies_do_not_create_a_second_incident():
    service = DetectionService()
    for i in range(10):
        _tick(service, i, anomalous=False)
    for i in range(10, 15):
        _tick(service, i, anomalous=True, category="probe")

    # Several more anomalous flows in the same streak -- all should update, none re-escalate as new.
    for i in range(15, 25):
        result = _tick(service, i, anomalous=True, category="probe")
        assert result.action == "incident_updated"


def test_gap_longer_than_window_and_cooldown_allows_fresh_escalation():
    service = DetectionService()
    for i in range(10):
        _tick(service, i, anomalous=False)
    for i in range(10, 15):
        result = _tick(service, i, anomalous=True, category="r2l")
    assert result.action == "new_incident"

    # Jump time far enough that the rolling window (60s) fully evicts the old
    # observations and the cooldown (20s) has long since expired.
    jump_base = BASE_TIME + timedelta(seconds=200)
    for i in range(10):
        _tick(service, 100 + i, anomalous=False, now=jump_base + timedelta(seconds=i))
    results = []
    for i in range(10, 15):
        results.append(_tick(service, 100 + i, anomalous=True, category="u2r", now=jump_base + timedelta(seconds=i)))
    assert results[-1].action == "new_incident"
    assert results[-1].anomaly_type == "Anomalous Privilege-Escalation Pattern"


def _acked_dos_attack() -> DetectionService:
    service = DetectionService()
    for i in range(10):
        _tick(service, i, anomalous=False)
    for i in range(10, 15):
        result = _tick(service, i, anomalous=True, category="dos")
    assert result.action == "new_incident"
    service.ack()
    return service


def test_ack_does_not_reopen_the_same_ongoing_attack():
    service = _acked_dos_attack()
    results = [_tick(service, i, anomalous=True, category="dos") for i in range(15, 30)]
    assert {r.action for r in results} == {"none"}


def test_a_different_attack_after_ack_is_a_new_incident():
    service = _acked_dos_attack()
    results = [_tick(service, i, anomalous=True, category="probe") for i in range(15, 20)]
    assert results[-1].action == "new_incident"


def test_a_deliberately_started_attack_after_ack_is_a_new_incident():
    service = _acked_dos_attack()
    service.expect_new_attack()
    result = _tick(service, 15, anomalous=True, category="dos")
    assert result.action == "new_incident"


def test_none_result_has_empty_defaults():
    service = DetectionService()
    result = _tick(service, 0, anomalous=False)
    assert result.action == "none"
    assert result.source_pattern_refs == []
    assert result.affected_endpoints == []
    assert result.anomaly_type is None
