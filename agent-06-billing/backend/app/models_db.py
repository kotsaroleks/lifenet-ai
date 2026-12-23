from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Float, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ClaimRow(Base):
    __tablename__ = "claims"

    claim_id: Mapped[str] = mapped_column(String, primary_key=True)
    call_id: Mapped[str] = mapped_column(String, index=True)
    requested_call_id: Mapped[str | None] = mapped_column(String, nullable=True)
    pcr_source: Mapped[str] = mapped_column(String)  # "agent02_live" | "synthetic"
    line_items: Mapped[list] = mapped_column(JSON)
    total_allowed_usd: Mapped[float] = mapped_column(Float)
    denial_risk_flags: Mapped[list] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String, default="ready_for_review")
    review_notes: Mapped[str | None] = mapped_column(String, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(UtcDateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True), default=_utcnow)


class ClaimReviewRow(Base):
    """Every review decision, in order; ClaimRow only holds the latest one."""

    __tablename__ = "claim_reviews"

    review_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    claim_id: Mapped[str] = mapped_column(String, index=True)
    action: Mapped[str] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True))
