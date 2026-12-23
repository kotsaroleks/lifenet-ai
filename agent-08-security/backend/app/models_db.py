from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Float, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utc import UtcDateTime

class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IncidentRow(Base):
    __tablename__ = "incidents"

    incident_id: Mapped[str] = mapped_column(String, primary_key=True)
    detected_at: Mapped[datetime] = mapped_column(UtcDateTime(timezone=True), default=_utcnow)
    anomaly_type: Mapped[str] = mapped_column(String)
    source_pattern_refs: Mapped[list] = mapped_column(JSON)
    affected_endpoints: Mapped[list] = mapped_column(JSON)
    confidence: Mapped[float] = mapped_column(Float)
    evidence: Mapped[dict] = mapped_column(JSON)  # {flows_analyzed, anomalous_flows, anomaly_window}
    audit_trail: Mapped[list] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String, default="open")  # "open" | "acknowledged"
    updated_at: Mapped[datetime | None] = mapped_column(UtcDateTime(timezone=True), nullable=True)
