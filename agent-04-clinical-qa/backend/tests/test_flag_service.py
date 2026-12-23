from app import flag_service, scoring_engine
from app.case_generator import generate_batch


async def _seed_flags(db_session, batch_size=200, seed=3):
    batch_id, cases = generate_batch(batch_size, seed=seed)
    await scoring_engine.import_cases(db_session, batch_id, cases)
    return batch_id


async def test_list_flags_defaults_to_all_pending(db_session):
    await _seed_flags(db_session)
    flags = await flag_service.list_flags(db_session)
    assert len(flags) > 0
    assert all(f.review_status == "pending" for f in flags)


async def test_list_flags_filters_by_status(db_session):
    await _seed_flags(db_session)
    all_flags = await flag_service.list_flags(db_session)
    first = all_flags[0]

    await flag_service.review_flag(db_session, first.flag_id, "justified", "looks fine")

    pending = await flag_service.list_flags(db_session, status="pending")
    justified = await flag_service.list_flags(db_session, status="justified")
    assert first.flag_id not in [f.flag_id for f in pending]
    assert first.flag_id in [f.flag_id for f in justified]


async def test_list_flags_filters_by_batch_id(db_session):
    batch_a = await _seed_flags(db_session, batch_size=100, seed=1)
    batch_b = await _seed_flags(db_session, batch_size=100, seed=2)

    flags_a = await flag_service.list_flags(db_session, batch_id=batch_a)
    flags_b = await flag_service.list_flags(db_session, batch_id=batch_b)
    assert all(f.batch_id == batch_a for f in flags_a)
    assert all(f.batch_id == batch_b for f in flags_b)
    assert len(flags_a) + len(flags_b) == len(await flag_service.list_flags(db_session))


async def test_review_flag_transitions_status(db_session):
    await _seed_flags(db_session)
    flag = (await flag_service.list_flags(db_session))[0]

    updated = await flag_service.review_flag(db_session, flag.flag_id, "deviation_confirmed", "confirmed deviation")
    assert updated.review_status == "deviation_confirmed"
    assert updated.review_notes == "confirmed deviation"
    assert updated.reviewed_at is not None


async def test_re_review_overwrites_prior_decision(db_session):
    await _seed_flags(db_session)
    flag = (await flag_service.list_flags(db_session))[0]

    first_pass = await flag_service.review_flag(db_session, flag.flag_id, "justified", "initial note")
    second_pass = await flag_service.review_flag(db_session, flag.flag_id, "deviation_confirmed", "revised note")

    assert second_pass.review_status == "deviation_confirmed"
    assert second_pass.review_notes == "revised note"
    assert second_pass.reviewed_at >= first_pass.reviewed_at


async def test_review_unknown_flag_returns_none(db_session):
    result = await flag_service.review_flag(db_session, "flag_doesnotexist", "justified", None)
    assert result is None


async def test_get_flag_returns_none_for_unknown(db_session):
    result = await flag_service.get_flag(db_session, "flag_doesnotexist")
    assert result is None


async def test_notes_are_optional(db_session):
    await _seed_flags(db_session)
    flag = (await flag_service.list_flags(db_session))[0]
    updated = await flag_service.review_flag(db_session, flag.flag_id, "justified", None)
    assert updated.review_notes is None
    assert updated.review_status == "justified"
