"""Case-mix weighting for scenario generation.

The real NEMSIS Public-Release Research Dataset is request-form gated (same
blocking friction as Agents 01/02/04's sources), so this doesn't use the raw
microdata. Instead, three of the four case types are weighted using real,
exact percentages extracted from the actual, freely-public **NEMSIS 2024
National EMS Data Report** (nemsis.org/wp-content/uploads/2025/08/NEMSIS-End-
of-Year-Report-2024.pdf), Provider's Primary Impression table: Chest Pain
Unspecified 9.2%, Injury Unspecified 8.0%, Shortness of Breath 6.4%.

**Stroke has no exact real top-line percentage** in that report -- its
top-20 Provider's Primary Impression categories don't break Stroke out as a
distinct line item (it's likely absorbed into "Altered Mental Status
Unspecified" / "Weakness" in aggregate impression coding). Stroke's weight
below is a documented, clearly-labeled estimate, never presented as if it
were the same kind of real cited statistic as the other three.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from app.scenario_templates import CaseType

Source = Literal["real", "estimated"]

PERSONALIZATION_BIAS_MULTIPLIER = 2.0

# Maps each scenario template's dominant competency area to the case_type
# that would remediate it -- used by effective_weights() below.
_COMPETENCY_AREA_TO_CASE_TYPE = {
    "Medicine: Cardiovascular": "cardiac",
    "Trauma": "trauma",
    "Medicine: Respiratory": "respiratory",
    "Medicine: Neurology": "stroke",
}


@dataclass(frozen=True)
class CaseMixWeight:
    case_type: CaseType
    raw_pct: float
    source: Source
    source_label: str
    note: str | None = None


CASE_MIX_WEIGHTS: dict[CaseType, CaseMixWeight] = {
    "cardiac": CaseMixWeight(
        case_type="cardiac",
        raw_pct=9.2,
        source="real",
        source_label="nemsis_2024_national_report_provider_primary_impression:chest_pain_unspecified",
    ),
    "trauma": CaseMixWeight(
        case_type="trauma",
        raw_pct=8.0,
        source="real",
        source_label="nemsis_2024_national_report_provider_primary_impression:injury_unspecified",
    ),
    "respiratory": CaseMixWeight(
        case_type="respiratory",
        raw_pct=6.4,
        source="real",
        source_label="nemsis_2024_national_report_provider_primary_impression:shortness_of_breath",
    ),
    "stroke": CaseMixWeight(
        case_type="stroke",
        raw_pct=5.0,
        source="estimated",
        source_label="documented_estimate_no_exact_nemsis_topline_category",
        note=(
            "The NEMSIS 2024 national report's top-line Provider's Primary Impression "
            "categories do not break out Stroke as a distinct line item (likely absorbed "
            "into Altered Mental Status Unspecified / Weakness); this weight is a "
            "documented placeholder, not derived from an exact published percentage."
        ),
    ),
}

_ALL_CASE_TYPES: list[CaseType] = ["cardiac", "trauma", "respiratory", "stroke"]


def base_relative_weights() -> dict[CaseType, float]:
    """This PoC library's own relative-sampling weight given only these 4
    templates -- NOT itself a NEMSIS statistic, even for the 3 real-cited
    case types (their raw_pct values don't sum to 100% on their own; they're
    each a fraction of the full national impression distribution, most of
    which isn't represented by these 4 templates)."""
    total = sum(w.raw_pct for w in CASE_MIX_WEIGHTS.values())
    return {ct: CASE_MIX_WEIGHTS[ct].raw_pct / total for ct in _ALL_CASE_TYPES}


def effective_weights(weakest_competency_area: str | None) -> dict[CaseType, float]:
    """Pure rule-based personalization: if the trainee has a known weakest
    competency area, bias sampling toward the case_type that would give them
    more practice in it. No trainee history (weakest_competency_area is
    None) -> unbiased base weights."""
    weights = dict(base_relative_weights())
    if weakest_competency_area is None:
        return weights

    target_case_type = _COMPETENCY_AREA_TO_CASE_TYPE.get(weakest_competency_area)
    if target_case_type is None:
        return weights

    weights[target_case_type] *= PERSONALIZATION_BIAS_MULTIPLIER
    total = sum(weights.values())
    return {ct: w / total for ct, w in weights.items()}


def sample_case_type(weakest_competency_area: str | None, rng: random.Random) -> CaseType:
    weights = effective_weights(weakest_competency_area)
    case_types = list(weights.keys())
    return rng.choices(case_types, weights=[weights[ct] for ct in case_types], k=1)[0]
