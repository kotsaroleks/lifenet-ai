from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, Float, Index, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ScenarioRow(Base):
    __tablename__ = "scenarios"

    scenario_id: Mapped[str] = mapped_column(String, primary_key=True)
    synthea_patient_ref: Mapped[str] = mapped_column(String)
    case_type: Mapped[str] = mapped_column(String, index=True)
    case_mix_weight_source: Mapped[dict] = mapped_column(JSON)
    presentation: Mapped[str] = mapped_column(String)
    # Each item: {point_id, prompt, options, competency_area, protocol_reference,
    # recommended_choice, note}. recommended_choice/note are server-side only --
    # never returned by GET/generate responses, only via post-completion feedback.
    decision_points: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True), default=_utcnow)


class SessionRow(Base):
    __tablename__ = "sessions"

    session_id: Mapped[str] = mapped_column(String, primary_key=True)
    scenario_id: Mapped[str] = mapped_column(String, index=True)
    trainee_id: Mapped[str] = mapped_column(String, index=True)
    status: Mapped[str] = mapped_column(String, default="in_progress")  # "in_progress" | "completed"
    current_index: Mapped[int] = mapped_column(Integer, default=0)
    score_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    weakest_competency_area: Mapped[str | None] = mapped_column(String, nullable=True)
    started_at: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True), default=_utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(UtcDateTime(timezone=True), nullable=True)


class DecisionRow(Base):
    __tablename__ = "decisions"
    __table_args__ = (Index("ux_decisions_point", "session_id", "decision_point", unique=True),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String, index=True)
    decision_point: Mapped[str] = mapped_column(String)
    trainee_choice: Mapped[str] = mapped_column(String)
    recommended_choice: Mapped[str] = mapped_column(String)
    is_correct: Mapped[bool] = mapped_column(Boolean)
    competency_area: Mapped[str] = mapped_column(String, index=True)
    answered_at: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True), default=_utcnow)
