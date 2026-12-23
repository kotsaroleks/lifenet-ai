"""Rule-based denial-risk engine, informed by real X12 Claim Adjustment
Reason Code (CARC) categories (hand-curated from public CMS/payer guidance --
not the paid WPC full code list, per the spec's own PoC scoping). No ML, no
LLM: each rule is a small pure function, independently testable, so every
flag is traceable to a specific real PCR-derived signal.

The recurring pattern below (rules 2, 4, 6) is deliberate, not three
unrelated hacks: this engine is honest about exactly where its two data
sources (Agent 02's real-but-incomplete NEMSIS subset, or this PoC's own
synthetic generator) have documentation blind spots that real payers care
about -- no physician certification statement field, no critical-care
monitoring documentation for SCT, no real mileage log.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal

from app.hcpcs_mapper import ExtractedLineItem
from app.pcr_generator import CompletenessInfo

Risk = Literal["low", "medium", "high"]
_RISK_ORDER: dict[Risk, int] = {"high": 0, "medium": 1, "low": 2}

_NONEMERGENCY_CODES = {"A0426", "A0428"}


@dataclass(frozen=True)
class DenialRiskFlag:
    carc_category: str
    detail: str
    risk: Risk


@dataclass(frozen=True)
class RuleContext:
    line_items: list[ExtractedLineItem]
    completeness: CompletenessInfo

    @property
    def transport_code(self) -> str:
        return self.line_items[0].hcpcs_code


def _rule_completeness_gaps(ctx: RuleContext) -> DenialRiskFlag | None:
    if not ctx.completeness.missing:
        return None
    count = len(ctx.completeness.missing)
    risk: Risk = "high" if count >= 6 else "medium" if count >= 3 else "low"
    shown = ", ".join(ctx.completeness.missing[:3])
    return DenialRiskFlag(
        carc_category="CARC 16 — Missing/Incomplete Information",
        detail=f"{count} required documentation element(s) not populated: {shown}.",
        risk=risk,
    )


def _rule_missing_physician_certification(ctx: RuleContext) -> DenialRiskFlag | None:
    if ctx.transport_code not in _NONEMERGENCY_CODES:
        return None
    return DenialRiskFlag(
        carc_category="CARC 16 — Missing/Incomplete Information",
        detail="No documented physician certification statement found for this non-emergency transport level.",
        risk="medium",
    )


def _rule_als_emergency_weak_support(ctx: RuleContext) -> DenialRiskFlag | None:
    if ctx.transport_code != "A0427":
        return None
    if "12-Lead ECG" in ctx.line_items[0].source_nemsis_field:
        return None
    return DenialRiskFlag(
        carc_category="CARC 50 — Not Medically Necessary Per Documentation",
        detail="Billed as ALS1 emergency transport, but the classification is supported only by medication "
        "administration, not by a 12-lead ECG or other diagnostic finding.",
        risk="medium",
    )


def _rule_sct_documentation_gap(ctx: RuleContext) -> DenialRiskFlag | None:
    if ctx.transport_code != "A0434":
        return None
    return DenialRiskFlag(
        carc_category="CARC 50 — Not Medically Necessary Per Documentation",
        detail="Billed as specialty care transport (SCT), but neither data source captures the critical-care-level "
        "monitoring documentation real payers require to support this level.",
        risk="high",
    )


def _rule_nonemergency_prior_auth(ctx: RuleContext) -> DenialRiskFlag | None:
    if ctx.transport_code not in _NONEMERGENCY_CODES:
        return None
    return DenialRiskFlag(
        carc_category="CARC 197 — Precertification/Authorization Absent",
        detail="Non-emergency ambulance transports are commonly subject to CMS's Prior Authorization Model for "
        "Repetitive Scheduled Non-Emergent Ambulance Transport; no authorization reference is on file.",
        risk="medium",
    )


def _rule_mileage_estimate_disclosure(ctx: RuleContext) -> DenialRiskFlag | None:
    mileage_item = next((i for i in ctx.line_items if i.mileage_source == "estimated"), None)
    if mileage_item is None:
        return None
    return DenialRiskFlag(
        carc_category="CARC 151 — Payment Adjusted; Does Not Support This Many/Frequency of Services",
        detail=f"Mileage ({mileage_item.quantity} mi) is an estimate, not a documented run-sheet odometer/GPS log.",
        risk="low",
    )


RULE_REGISTRY: list[Callable[[RuleContext], DenialRiskFlag | None]] = [
    _rule_completeness_gaps,
    _rule_missing_physician_certification,
    _rule_als_emergency_weak_support,
    _rule_sct_documentation_gap,
    _rule_nonemergency_prior_auth,
    _rule_mileage_estimate_disclosure,
]


def evaluate_denial_risk(line_items: list[ExtractedLineItem], completeness: CompletenessInfo) -> list[DenialRiskFlag]:
    ctx = RuleContext(line_items=line_items, completeness=completeness)
    flags = [flag for rule in RULE_REGISTRY if (flag := rule(ctx)) is not None]
    flags.sort(key=lambda f: _RISK_ORDER[f.risk])
    return flags
