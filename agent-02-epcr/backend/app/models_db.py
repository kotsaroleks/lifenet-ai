from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


class CallRow(Base):
    __tablename__ = "calls"

    call_id: Mapped[str] = mapped_column(String, primary_key=True)
    scenario_template: Mapped[str] = mapped_column(String)
    patient_ref: Mapped[str] = mapped_column(String)
    unit_id: Mapped[str] = mapped_column(String)
    vitals_timeline_ref: Mapped[str] = mapped_column(String)
    transcript: Mapped[str] = mapped_column(String)
    spans: Mapped[list] = mapped_column(JSON)
    call_metadata: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String, default="open")  # "open" | "cleared"
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    cleared_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class PcrDraftRow(Base):
    __tablename__ = "pcr_drafts"

    pcr_draft_id: Mapped[str] = mapped_column(String, primary_key=True)
    call_id: Mapped[str] = mapped_column(String, index=True)
    nemsis_elements: Mapped[dict] = mapped_column(JSON)
    narrative_draft: Mapped[str] = mapped_column(String)
    vitals_source: Mapped[str] = mapped_column(String)  # "live" | "reference_only"
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime)


class PcrDraftRevisionRow(Base):
    """The draft as it was before a redraft or a field edit replaced it."""

    __tablename__ = "pcr_draft_revisions"

    revision_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    call_id: Mapped[str] = mapped_column(String, index=True)
    nemsis_elements: Mapped[dict] = mapped_column(JSON)
    narrative_draft: Mapped[str] = mapped_column(String)
    replaced_at: Mapped[datetime] = mapped_column(UtcDateTime)
