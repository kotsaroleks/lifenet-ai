from datetime import datetime, timedelta, timezone

from app import ticket_service


async def test_maybe_create_ticket_creates_when_none_open(db_session):
    ticket = await ticket_service.maybe_create_ticket(
        db_session, "LP-1000", "battery_rul_risk", {"days_to_threshold": 9.0, "capacity_pct": 71.4}, 0.82
    )
    await db_session.commit()
    assert ticket is not None
    assert ticket.status == "open"
    assert "9 days" in ticket.detail


async def test_maybe_create_ticket_deduped_when_already_open(db_session):
    ctx = {"days_to_threshold": 9.0, "capacity_pct": 71.4}
    first = await ticket_service.maybe_create_ticket(db_session, "LP-1000", "battery_rul_risk", ctx, 0.82)
    await db_session.commit()
    second = await ticket_service.maybe_create_ticket(db_session, "LP-1000", "battery_rul_risk", ctx, 0.82)
    await db_session.commit()

    assert first is not None
    assert second is None

    all_tickets = await ticket_service.list_tickets(db_session)
    assert len(all_tickets) == 1


async def test_different_reasons_both_get_tickets(db_session):
    await ticket_service.maybe_create_ticket(
        db_session, "LP-1000", "battery_rul_risk", {"days_to_threshold": 9.0, "capacity_pct": 71.4}, 0.82
    )
    await ticket_service.maybe_create_ticket(
        db_session, "LP-1000", "self_test_failure", {"self_test_risk_score": 0.9}, 0.9
    )
    await db_session.commit()

    all_tickets = await ticket_service.list_tickets(db_session)
    assert len(all_tickets) == 2


async def test_acknowledge_ticket_updates_status(db_session):
    ticket = await ticket_service.maybe_create_ticket(
        db_session, "LP-1000", "firmware_noncompliance", {}, 0.2
    )
    await db_session.commit()

    acked = await ticket_service.acknowledge_ticket(db_session, ticket.ticket_id)
    await db_session.commit()

    assert acked.status == "acknowledged"
    assert acked.acknowledged_at is not None


async def test_acknowledge_twice_does_not_error(db_session):
    ticket = await ticket_service.maybe_create_ticket(
        db_session, "LP-1000", "firmware_noncompliance", {}, 0.2
    )
    await db_session.commit()

    first = await ticket_service.acknowledge_ticket(db_session, ticket.ticket_id)
    await db_session.commit()
    first_ack_time = first.acknowledged_at

    second = await ticket_service.acknowledge_ticket(db_session, ticket.ticket_id)
    await db_session.commit()

    assert second.status == "acknowledged"
    assert second.acknowledged_at == first_ack_time


async def test_acknowledge_unknown_ticket_returns_none(db_session):
    result = await ticket_service.acknowledge_ticket(db_session, "svc_doesnotexist")
    assert result is None


async def test_list_tickets_filters_by_status(db_session):
    t1 = await ticket_service.maybe_create_ticket(
        db_session, "LP-1000", "battery_rul_risk", {"days_to_threshold": 9.0, "capacity_pct": 71.4}, 0.82
    )
    await db_session.commit()
    await ticket_service.acknowledge_ticket(db_session, t1.ticket_id)
    await ticket_service.maybe_create_ticket(
        db_session, "LP-1001", "firmware_noncompliance", {}, 0.2
    )
    await db_session.commit()

    open_tickets = await ticket_service.list_tickets(db_session, status="open")
    acked_tickets = await ticket_service.list_tickets(db_session, status="acknowledged")
    assert len(open_tickets) == 1
    assert len(acked_tickets) == 1


async def test_acknowledged_problem_is_not_ticketed_again_right_away(db_session):
    first = await ticket_service.maybe_create_ticket(db_session, "LP-1000", "firmware_noncompliance", {}, 0.2)
    await db_session.commit()
    await ticket_service.acknowledge_ticket(db_session, first.ticket_id)
    await db_session.commit()

    again = await ticket_service.maybe_create_ticket(db_session, "LP-1000", "firmware_noncompliance", {}, 0.2)
    assert again is None


async def test_problem_still_there_after_the_snooze_gets_a_new_ticket(db_session):
    first = await ticket_service.maybe_create_ticket(db_session, "LP-1000", "firmware_noncompliance", {}, 0.2)
    await db_session.commit()
    await ticket_service.acknowledge_ticket(db_session, first.ticket_id)
    first.acknowledged_at = datetime.now(timezone.utc) - timedelta(hours=25)
    await db_session.commit()

    again = await ticket_service.maybe_create_ticket(db_session, "LP-1000", "firmware_noncompliance", {}, 0.2)
    assert again is not None
