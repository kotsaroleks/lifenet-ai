from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, DateTime, Integer, MetaData, Table, create_engine, insert, select

from app.models_db import Base
from app.utc import UtcDateTime


def test_no_model_column_loses_the_time_zone():
    plain = [
        f"{table.name}.{column.name}"
        for table in Base.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, DateTime)
    ]
    assert plain == []


def test_datetimes_read_back_as_utc():
    table = Table("t", MetaData(), Column("id", Integer, primary_key=True), Column("at", UtcDateTime))
    engine = create_engine("sqlite://")
    table.metadata.create_all(engine)
    kyiv = timezone(timedelta(hours=3))
    with engine.begin() as conn:
        conn.execute(insert(table).values(at=datetime(2026, 1, 1, 12, 0, tzinfo=kyiv)))
        value = conn.execute(select(table.c.at)).scalar_one()
    assert value == datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
    assert value.utcoffset() == timedelta(0)
