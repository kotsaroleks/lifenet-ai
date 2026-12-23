from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class RunRow(Base):
    __tablename__ = "runs"

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    scenario: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="running")
    started_at: Mapped[datetime] = mapped_column(DateTime)
    unit_id: Mapped[str] = mapped_column(String)
    eta_minutes: Mapped[int] = mapped_column(Integer)
    patient_context: Mapped[dict] = mapped_column(JSON)


class AlertRow(Base):
    __tablename__ = "alerts"

    alert_id: Mapped[str] = mapped_column(String, primary_key=True)
    run_id: Mapped[str] = mapped_column(String, index=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime)
    suspected_condition: Mapped[str] = mapped_column(String)
    confidence: Mapped[float] = mapped_column(Float)
    eta_minutes: Mapped[int] = mapped_column(Integer)
    patient_snapshot: Mapped[dict] = mapped_column(JSON)
    recommended_pathway: Mapped[str] = mapped_column(String)
    reviewer_status: Mapped[str] = mapped_column(String, default="pending")
    reviewer_notes: Mapped[str | None] = mapped_column(String, nullable=True)
    explain: Mapped[dict] = mapped_column(JSON)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
