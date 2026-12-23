"""Combines battery RUL risk, self-test failure risk, and a firmware
compliance nudge into one overall risk score / green-amber-red status, and
decides which ticket reasons apply. Uses max() rather than an average across
battery/self-test risk deliberately: one severe factor (a battery about to
die) shouldn't get diluted by an otherwise-healthy subsystem, matching how a
fleet manager would actually triage.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.config import settings

FIRMWARE_BUMP = {
    "current": 0.0,
    "one_behind": 0.05,
    "two_behind_noncompliant": 0.2,
}


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


@dataclass
class RiskAssessment:
    battery_risk: float
    self_test_risk: float
    firmware_bump: float
    overall_risk_score: float
    status: str  # "green" | "amber" | "red"


def battery_risk_from_days(days_to_threshold: float | None) -> float:
    if days_to_threshold is None:
        return 0.0
    return clamp01((60.0 - days_to_threshold) / 60.0)


def status_from_score(score: float) -> str:
    if score >= 0.7:
        return "red"
    if score >= 0.4:
        return "amber"
    return "green"


def assess(days_to_threshold: float | None, self_test_risk_score: float, firmware_status: str) -> RiskAssessment:
    battery_risk = battery_risk_from_days(days_to_threshold)
    firmware_bump = FIRMWARE_BUMP[firmware_status]
    overall = clamp01(max(battery_risk, self_test_risk_score) + firmware_bump)
    return RiskAssessment(
        battery_risk=battery_risk,
        self_test_risk=self_test_risk_score,
        firmware_bump=firmware_bump,
        overall_risk_score=overall,
        status=status_from_score(overall),
    )


def ticket_triggers(
    days_to_threshold: float | None, self_test_risk_score: float, firmware_status: str
) -> list[tuple[str, dict]]:
    """(reason, context) pairs for every condition currently met. The caller
    (ticket_service) is responsible for deduping against already-open
    tickets so a device sitting above threshold across many ticks gets one
    open ticket per reason, not one per tick."""
    triggers: list[tuple[str, dict]] = []
    if days_to_threshold is not None and days_to_threshold <= settings.battery_rul_ticket_days:
        triggers.append(("battery_rul_risk", {"days_to_threshold": days_to_threshold}))
    if self_test_risk_score >= settings.self_test_ticket_threshold:
        triggers.append(("self_test_failure", {"self_test_risk_score": self_test_risk_score}))
    if firmware_status == "two_behind_noncompliant":
        triggers.append(("firmware_noncompliance", {}))
    return triggers
