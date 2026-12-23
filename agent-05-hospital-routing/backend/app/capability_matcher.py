"""Pure capability-matching logic: how well a hospital's real capability tags
(stroke center level / trauma level / cath lab) fit a given suspected
condition. No ML, no LLM -- an explicit, auditable lookup so the resulting
`explain` text is always traceable back to a real capability field."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SuspectedCondition = Literal["stroke", "STEMI", "trauma"]

STROKE_LEVEL_SCORE = {"Comprehensive": 1.0, "Primary": 0.6}
TRAUMA_LEVEL_SCORE = {"I": 1.0, "II": 0.75, "III": 0.4, "IV": 0.4}


@dataclass(frozen=True)
class CapabilityMatch:
    sub_score: float  # 0.0-1.0
    label: str  # e.g. "Comprehensive Stroke Center", "No stroke designation"


def capability_match(condition: SuspectedCondition, capabilities: dict) -> CapabilityMatch:
    if condition == "stroke":
        level = capabilities.get("stroke_center_level")
        score = STROKE_LEVEL_SCORE.get(level, 0.0)
        label = f"{level} Stroke Center" if level else "No stroke designation"
        return CapabilityMatch(score, label)

    if condition == "STEMI":
        has_cath_lab = bool(capabilities.get("cath_lab"))
        label = "Cath lab available" if has_cath_lab else "No cath lab"
        return CapabilityMatch(1.0 if has_cath_lab else 0.0, label)

    if condition == "trauma":
        level = capabilities.get("trauma_level")
        score = TRAUMA_LEVEL_SCORE.get(level, 0.0)
        label = f"Level {level} Trauma Center" if level else "No trauma designation"
        return CapabilityMatch(score, label)

    raise ValueError(f"Unknown suspected_condition: {condition}")


def is_candidate(hospital: dict) -> bool:
    """Hospitals without an emergency department are never routing candidates
    for any acute scenario -- a real, CMS-reported exclusion gate, not a
    scored-and-shown-as-zero case."""
    return bool(hospital.get("has_emergency_department", True))
