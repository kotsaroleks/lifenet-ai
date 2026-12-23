"""Rolling-window anomaly-rate detection + escalation-trigger logic.

Stateful across ticks (one instance lives for the process's lifetime, owned
by telemetry_producer.py), but every method takes an explicit `now` so this
is fully unit-testable with synthetic timestamps -- no real sleeping needed.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal

from app.classifier import get_classifier
from app.config import settings

AttackCategory = Literal["dos", "probe", "r2l", "u2r"]
EscalationAction = Literal["none", "new_incident", "incident_updated"]

ANOMALY_TYPE_LABELS: dict[str, str] = {
    "dos": "Anomalous DoS Traffic Pattern",
    "probe": "Anomalous Network Probing Pattern",
    "r2l": "Anomalous Remote-to-Local Access Pattern",
    "u2r": "Anomalous Privilege-Escalation Pattern",
    "normal": "Anomalous Network Traffic Pattern",
}


def is_anomalous(score: float) -> bool:
    return score >= get_classifier().threshold


@dataclass(frozen=True)
class _Observation:
    timestamp: datetime
    is_anomalous: bool
    source_pattern_ref: str
    src_endpoint: str
    category: str


@dataclass(frozen=True)
class EscalationResult:
    action: EscalationAction
    anomaly_type: str | None = None
    confidence: float | None = None
    source_pattern_refs: list[str] = field(default_factory=list)
    affected_endpoints: list[str] = field(default_factory=list)
    flows_analyzed: int = 0
    anomalous_flows: int = 0
    anomaly_window_start: datetime | None = None
    anomaly_window_end: datetime | None = None


class DetectionService:
    def __init__(self) -> None:
        self._window: deque[_Observation] = deque()
        self._open_incident: bool = False
        self._last_anomalous_at: datetime | None = None
        self._streak_start_at: datetime | None = None
        self._streak_source_refs: list[str] = []
        self._streak_affected_endpoints: set[str] = set()
        self._streak_scores: list[float] = []
        self._streak_categories: set[str] = set()
        self._acknowledged = False

    def observe(
        self,
        *,
        source_pattern_ref: str,
        src_endpoint: str,
        category: str,
        anomaly_score: float,
        now: datetime,
    ) -> EscalationResult:
        anomalous = is_anomalous(anomaly_score)
        self._window.append(
            _Observation(
                timestamp=now,
                is_anomalous=anomalous,
                source_pattern_ref=source_pattern_ref,
                src_endpoint=src_endpoint,
                category=category,
            )
        )
        self._evict_old(now)

        if anomalous:
            # A different kind of attack is news even while the acknowledged one goes on.
            if self._acknowledged and category not in self._streak_categories:
                seen = sum(1 for o in self._window if o.is_anomalous and o.category == category)
                if seen >= settings.detection_min_anomalous_floor:
                    self._reset_streak()
            cooldown_expired = (
                self._last_anomalous_at is not None
                and (now - self._last_anomalous_at).total_seconds() > settings.detection_cooldown_seconds
            )
            if self._last_anomalous_at is None or cooldown_expired:
                self._reset_streak()
            if self._streak_start_at is None:
                self._streak_start_at = now

            self._last_anomalous_at = now
            if not self._acknowledged:
                self._streak_categories.add(category)
            self._streak_source_refs.append(source_pattern_ref)
            self._streak_affected_endpoints.add(src_endpoint)
            self._streak_scores.append(anomaly_score)

        total = len(self._window)
        anomalous_count = sum(1 for o in self._window if o.is_anomalous)
        rate = anomalous_count / total if total else 0.0
        breach = rate >= settings.detection_anomaly_rate_threshold and anomalous_count >= settings.detection_min_anomalous_floor

        if breach and anomalous and not self._acknowledged:
            action: EscalationAction = "new_incident" if not self._open_incident else "incident_updated"
            self._open_incident = True
            return EscalationResult(
                action=action,
                anomaly_type=ANOMALY_TYPE_LABELS[self._dominant_category()],
                confidence=round(sum(self._streak_scores) / len(self._streak_scores), 4),
                source_pattern_refs=list(dict.fromkeys(self._streak_source_refs)),
                affected_endpoints=sorted(self._streak_affected_endpoints),
                flows_analyzed=total,
                anomalous_flows=anomalous_count,
                anomaly_window_start=self._streak_start_at,
                anomaly_window_end=now,
            )
        return EscalationResult(action="none")

    def ack(self) -> None:
        """The current streak has been seen: it opens no further incident until
        it goes quiet for the cooldown, or a different attack shows up."""
        self._acknowledged = True
        self._open_incident = False

    def expect_new_attack(self) -> None:
        """For a deliberately injected attack, which is new by definition."""
        if self._acknowledged:
            self._reset_streak()

    def _reset_streak(self) -> None:
        self._open_incident = False
        self._acknowledged = False
        self._last_anomalous_at = None
        self._streak_start_at = None
        self._streak_source_refs = []
        self._streak_affected_endpoints = set()
        self._streak_scores = []
        self._streak_categories = set()

    def _evict_old(self, now: datetime) -> None:
        cutoff = now - timedelta(seconds=settings.detection_window_seconds)
        while self._window and self._window[0].timestamp < cutoff:
            self._window.popleft()

    def _dominant_category(self) -> str:
        counts = Counter(o.category for o in self._window if o.is_anomalous)
        return counts.most_common(1)[0][0] if counts else "dos"
