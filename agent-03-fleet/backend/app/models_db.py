from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


class DeviceRow(Base):
    __tablename__ = "devices"

    device_id: Mapped[str] = mapped_column(String, primary_key=True)
    unit_assignment: Mapped[str] = mapped_column(String)
    source_trajectory: Mapped[str] = mapped_column(String)
    sensor_profile_ref: Mapped[int] = mapped_column(Integer)
    firmware_version: Mapped[str] = mapped_column(String)
    firmware_status: Mapped[str] = mapped_column(String)
    cycle_count: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class TelemetryHistoryRow(Base):
    __tablename__ = "telemetry_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String, index=True)
    timestamp: Mapped[datetime] = mapped_column(UtcDateTime)
    cycle_count: Mapped[int] = mapped_column(Integer)
    capacity_pct_of_rated: Mapped[float] = mapped_column(Float)
    capacity_data_source: Mapped[str] = mapped_column(String)
    self_test_result: Mapped[str] = mapped_column(String)
    self_test_flags: Mapped[list] = mapped_column(JSON)
    overall_risk_score: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String)


class TicketRow(Base):
    __tablename__ = "tickets"

    ticket_id: Mapped[str] = mapped_column(String, primary_key=True)
    device_id: Mapped[str] = mapped_column(String, index=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    reason: Mapped[str] = mapped_column(String)
    detail: Mapped[str] = mapped_column(String)
    risk_score: Mapped[float] = mapped_column(Float)
    recommended_action: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="open")
    acknowledged_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
