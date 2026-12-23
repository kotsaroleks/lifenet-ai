from datetime import datetime, timezone

from app import incident_service
from app.detection_service import EscalationResult


def _escalation(action="new_incident", anomalous_flows=6, confidence=0.91) -> EscalationResult:
    return EscalationResult(
        action=action,
        anomaly_type="Anomalous DoS Traffic Pattern",
        confidence=confidence,
        source_pattern_refs=["nsl_kdd_neptune_10", "nsl_kdd_neptune_11"],
        affected_endpoints=["gateway-03.demo.local"],
        flows_analyzed=214,
        anomalous_flows=anomalous_flows,
        anomaly_window_start=datetime(2026, 7, 20, 14, 21, 55, tzinfo=timezone.utc),
        anomaly_window_end=datetime(2026, 7, 20, 14, 22, 40, tzinfo=timezone.utc),
    )


async def test_create_incident_seeds_audit_trail_and_evidence(db_session):
    row = await incident_service.create_incident(db_session, _escalation())
    assert row.incident_id.startswith("inc_")
    assert row.status == "open"
    assert row.anomaly_type == "Anomalous DoS Traffic Pattern"
    assert row.evidence["flows_analyzed"] == 214
    assert row.evidence["anomalous_flows"] == 6
    assert row.evidence["anomaly_window"] == "14:21:55 - 14:22:40"
    actions = [a["action"] for a in row.audit_trail]
    assert actions == ["incident_created", "notification_sent"]


async def test_append_evidence_extends_existing_incident(db_session):
    row = await incident_service.create_incident(db_session, _escalation(anomalous_flows=6))
    updated = await incident_service.append_evidence(db_session, row.incident_id, _escalation(action="incident_updated", anomalous_flows=9))
    assert updated.evidence["anomalous_flows"] == 9
    actions = [a["action"] for a in updated.audit_trail]
    assert actions == ["incident_created", "notification_sent", "evidence_updated"]
    assert updated.updated_at is not None


async def test_append_evidence_unknown_incident_returns_none(db_session):
    result = await incident_service.append_evidence(db_session, "inc_doesnotexist", _escalation())
    assert result is None


async def test_ack_incident_transitions_status_and_appends_audit_entry(db_session):
    row = await incident_service.create_incident(db_session, _escalation())
    acked = await incident_service.ack_incident(db_session, row.incident_id)
    assert acked.status == "acknowledged"
    actions = [a["action"] for a in acked.audit_trail]
    assert actions == ["incident_created", "notification_sent", "incident_acknowledged"]


async def test_ack_incident_is_idempotent_no_duplicate_audit_entries(db_session):
    row = await incident_service.create_incident(db_session, _escalation())
    await incident_service.ack_incident(db_session, row.incident_id)
    twice = await incident_service.ack_incident(db_session, row.incident_id)
    actions = [a["action"] for a in twice.audit_trail]
    assert actions.count("incident_acknowledged") == 1


async def test_ack_unknown_incident_returns_none(db_session):
    result = await incident_service.ack_incident(db_session, "inc_doesnotexist")
    assert result is None


async def test_list_incidents_ordered_desc_by_detected_at(db_session):
    first = await incident_service.create_incident(db_session, _escalation())
    second = await incident_service.create_incident(db_session, _escalation())
    incidents = await incident_service.list_incidents(db_session)

    assert {i.incident_id for i in incidents} == {first.incident_id, second.incident_id}
    detected_ats = [i.detected_at for i in incidents]
    assert detected_ats == sorted(detected_ats, reverse=True)
