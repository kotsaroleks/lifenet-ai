from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


class CaseRow(Base):
    __tablename__ = "cases"

    case_id: Mapped[str] = mapped_column(String, primary_key=True)
    batch_id: Mapped[str] = mapped_column(String, index=True)
    chief_complaint: Mapped[str] = mapped_column(String)
    impression: Mapped[str] = mapped_column(String)
    times: Mapped[dict] = mapped_column(JSON)
    procedures: Mapped[list] = mapped_column(JSON)
    medications: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class DeviationFlagRow(Base):
    __tablename__ = "deviation_flags"

    flag_id: Mapped[str] = mapped_column(String, primary_key=True)
    case_id: Mapped[str] = mapped_column(String, index=True)
    batch_id: Mapped[str] = mapped_column(String, index=True)
    measure_id: Mapped[str] = mapped_column(String)
    measure_name: Mapped[str] = mapped_column(String)
    measure_source: Mapped[str] = mapped_column(String)
    evidence: Mapped[dict] = mapped_column(JSON)
    severity: Mapped[str] = mapped_column(String)
    review_status: Mapped[str] = mapped_column(String, default="pending")
    review_notes: Mapped[str | None] = mapped_column(String, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class FlagReviewRow(Base):
    """Every review decision; DeviationFlagRow only holds the latest one."""

    __tablename__ = "flag_reviews"

    review_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    flag_id: Mapped[str] = mapped_column(String, index=True)
    status: Mapped[str] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(UtcDateTime)
