from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


class RunRow(Base):
    __tablename__ = "runs"

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    scenario: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="running")
    started_at: Mapped[datetime] = mapped_column(UtcDateTime)
    unit_id: Mapped[str] = mapped_column(String)
    eta_minutes: Mapped[int] = mapped_column(Integer)
    patient_context: Mapped[dict] = mapped_column(JSON)


class AlertRow(Base):
    __tablename__ = "alerts"

    alert_id: Mapped[str] = mapped_column(String, primary_key=True)
    run_id: Mapped[str] = mapped_column(String, index=True)
    generated_at: Mapped[datetime] = mapped_column(UtcDateTime)
    suspected_condition: Mapped[str] = mapped_column(String)
    confidence: Mapped[float] = mapped_column(Float)
    eta_minutes: Mapped[int] = mapped_column(Integer)
    patient_snapshot: Mapped[dict] = mapped_column(JSON)
    recommended_pathway: Mapped[str] = mapped_column(String)
    reviewer_status: Mapped[str] = mapped_column(String, default="pending")
    reviewer_notes: Mapped[str | None] = mapped_column(String, nullable=True)
    explain: Mapped[dict] = mapped_column(JSON)
    reviewed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class AlertReviewRow(Base):
    """Every review of an alert, with what it said afterwards."""

    __tablename__ = "alert_reviews"

    review_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id: Mapped[str] = mapped_column(String, index=True)
    action: Mapped[str] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    suspected_condition: Mapped[str] = mapped_column(String)
    recommended_pathway: Mapped[str] = mapped_column(String)
    reviewed_at: Mapped[datetime] = mapped_column(UtcDateTime)
