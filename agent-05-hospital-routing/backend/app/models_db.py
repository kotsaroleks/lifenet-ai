from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class HospitalRow(Base):
    __tablename__ = "hospitals"

    facility_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    cms_overall_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_emergency_department: Mapped[bool] = mapped_column(default=True)
    capabilities: Mapped[dict] = mapped_column(JSON)  # {stroke_center_level, cath_lab, trauma_level}
    bed_count: Mapped[int] = mapped_column(Integer, default=200)

    # Current simulated capacity, updated in place on each tick.
    ed_occupancy_pct: Mapped[float] = mapped_column(Float, default=70.0)
    icu_beds_available: Mapped[int] = mapped_column(Integer, default=5)
    capacity_updated_at: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True), default=_utcnow)


class CapacityHistoryRow(Base):
    __tablename__ = "capacity_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    facility_id: Mapped[str] = mapped_column(String, index=True)
    tick_number: Mapped[int] = mapped_column(Integer)
    ed_occupancy_pct: Mapped[float] = mapped_column(Float)
    icu_beds_available: Mapped[int] = mapped_column(Integer)
    timestamp: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True), default=_utcnow)


class SimulatorStateRow(Base):
    """Single-row table tracking the global tick counter across restarts."""

    __tablename__ = "simulator_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    tick_number: Mapped[int] = mapped_column(Integer, default=0)
