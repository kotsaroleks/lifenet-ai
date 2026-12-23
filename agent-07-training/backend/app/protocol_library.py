"""Real protocol-citation registry: the actual, current, public-domain NHTSA
National EMS Education Standards (2021 revision), downloaded and verified
against `coaemsp.org/wp-content/uploads/2025/11/EMS_Education-Standards_2021_FNL1.pdf`.

The 2021 revision merged the old separate "Instructional Guidelines" directly
into the Standards text (there is no longer a distinct numbered IG like
"Instructional Guideline 3.1" -- that numbering scheme is retired). Citations
here use the real section/sub-item names verbatim, as extracted from the
actual document, not an invented guideline number.
"""

from __future__ import annotations

CITATION_SOURCE = "National EMS Education Standards (NHTSA, 2021 revision)"

# competency_area labels used throughout this agent (scenario templates,
# session scoring, cohort aggregation) are these real top-level/sub-level
# section names from the actual Standards document -- not invented labels.
COMPETENCY_AREA_CARDIOVASCULAR = "Medicine: Cardiovascular"
COMPETENCY_AREA_TRAUMA = "Trauma"
COMPETENCY_AREA_RESPIRATORY = "Medicine: Respiratory"
COMPETENCY_AREA_NEUROLOGY = "Medicine: Neurology"

ALL_COMPETENCY_AREAS = [
    COMPETENCY_AREA_CARDIOVASCULAR,
    COMPETENCY_AREA_TRAUMA,
    COMPETENCY_AREA_RESPIRATORY,
    COMPETENCY_AREA_NEUROLOGY,
]


def citation(competency_area: str, sub_item: str) -> str:
    """Builds a protocol_reference string, e.g.
    'National EMS Education Standards (NHTSA, 2021 revision) — Medicine:
    Cardiovascular (Acute Coronary Syndrome)'."""
    return f"{CITATION_SOURCE} — {competency_area} ({sub_item})"
