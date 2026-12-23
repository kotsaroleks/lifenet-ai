from sqlalchemy import select

from app.hospital_network import list_hospitals, seed_if_empty
from app.models_db import HospitalRow


async def test_seed_if_empty_populates_from_fixture(db_session):
    await seed_if_empty(db_session)
    rows = await list_hospitals(db_session)
    assert len(rows) >= 15
    assert any(r.facility_id == "060011" for r in rows)  # Denver Health


async def test_seed_if_empty_is_idempotent(db_session):
    await seed_if_empty(db_session)
    first_count = len(await list_hospitals(db_session))

    await seed_if_empty(db_session)
    second_count = len(await list_hospitals(db_session))

    assert first_count == second_count


async def test_seeded_hospitals_have_plausible_starting_occupancy(db_session):
    await seed_if_empty(db_session)
    result = await db_session.execute(select(HospitalRow))
    rows = result.scalars().all()
    for row in rows:
        assert 60.0 <= row.ed_occupancy_pct <= 95.0
        assert row.icu_beds_available >= 0
