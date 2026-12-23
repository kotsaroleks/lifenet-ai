from app.risk_scoring import assess, status_from_score, ticket_triggers


def test_status_thresholds():
    assert status_from_score(0.0) == "green"
    assert status_from_score(0.39) == "green"
    assert status_from_score(0.4) == "amber"
    assert status_from_score(0.69) == "amber"
    assert status_from_score(0.7) == "red"
    assert status_from_score(1.0) == "red"


def test_assess_healthy_device_is_green():
    result = assess(days_to_threshold=90, self_test_risk_score=0.05, firmware_status="current")
    assert result.status == "green"


def test_assess_battery_dominates_over_average():
    # A severe battery risk (few days left) shouldn't get diluted just
    # because self-test risk is low -- max(), not average.
    result = assess(days_to_threshold=1, self_test_risk_score=0.0, firmware_status="current")
    assert result.overall_risk_score >= 0.9
    assert result.status == "red"


def test_firmware_bump_alone_does_not_redline_a_healthy_device():
    result = assess(days_to_threshold=90, self_test_risk_score=0.05, firmware_status="two_behind_noncompliant")
    assert result.status != "red"


def test_no_rul_projection_contributes_zero_battery_risk():
    result = assess(days_to_threshold=None, self_test_risk_score=0.1, firmware_status="current")
    assert result.battery_risk == 0.0


def test_ticket_triggers_battery_rul():
    triggers = ticket_triggers(days_to_threshold=10, self_test_risk_score=0.0, firmware_status="current")
    reasons = [r for r, _ in triggers]
    assert "battery_rul_risk" in reasons
    assert "self_test_failure" not in reasons


def test_ticket_triggers_self_test_failure():
    triggers = ticket_triggers(days_to_threshold=None, self_test_risk_score=0.8, firmware_status="current")
    reasons = [r for r, _ in triggers]
    assert "self_test_failure" in reasons


def test_ticket_triggers_firmware_noncompliance():
    triggers = ticket_triggers(days_to_threshold=None, self_test_risk_score=0.0, firmware_status="two_behind_noncompliant")
    reasons = [r for r, _ in triggers]
    assert "firmware_noncompliance" in reasons


def test_ticket_triggers_none_when_all_healthy():
    triggers = ticket_triggers(days_to_threshold=90, self_test_risk_score=0.1, firmware_status="one_behind")
    assert triggers == []


def test_ticket_triggers_can_stack():
    triggers = ticket_triggers(days_to_threshold=5, self_test_risk_score=0.9, firmware_status="two_behind_noncompliant")
    reasons = {r for r, _ in triggers}
    assert reasons == {"battery_rul_risk", "self_test_failure", "firmware_noncompliance"}
