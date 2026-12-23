"""Standalone synthetic NEMSIS-shaped closed-PCR generator.

Produces data in the same element-ID convention and shape as Agent 02's real
`pcr_engine.py::draft_pcr` output (eDisposition.18, eProcedures.03,
eMedications.03-06, etc.) so this agent demos fully independently, without
requiring Agent 02 to be running. `eResponse.99` is this PoC's own invention
(not a real NEMSIS element) -- a synthetic-generator-only signal used to
occasionally produce a Specialty Care Transport (SCT) archetype, which
neither Agent 02's real data nor a plausible single-call PCR can otherwise
represent (SCT requires inter-facility critical-care context, not a single
scene response). Clearly commented here and in the mapper that consumes it.

call_ids use the `bill_synth_` prefix -- structurally distinct from Agent
02's real `call_{6-hex}` ids (see call_manager.py::_new_call_id), so a
synthetic PCR can never be mistaken for real Agent 02 output.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from typing import Literal

Archetype = Literal["bls_nonemergent", "bls_emergent", "als1_nonemergent", "als1_emergent", "als2", "sct"]

_ARCHETYPE_WEIGHTS: dict[Archetype, float] = {
    "bls_nonemergent": 0.20,
    "bls_emergent": 0.20,
    "als1_nonemergent": 0.15,
    "als1_emergent": 0.25,
    "als2": 0.12,
    "sct": 0.08,
}

# A representative subset of billing-relevant NEMSIS elements this PoC checks
# for completeness -- not the full required-element set of a real NEMSIS
# submission, just enough to drive a realistic CARC 16 (missing info) signal.
_BILLING_RELEVANT_ELEMENTS = [
    "eDisposition.18",
    "eDisposition.01",
    "eDisposition.24",
    "eTimes.03",
    "eTimes.06",
    "eTimes.11",
    "eCrew.02",
    "ePatient.15",
    "eSituation.11",
    "eVitals.06",
]


@dataclass(frozen=True)
class CompletenessInfo:
    required_total: int
    populated: int
    missing: list[str]


def _new_synthetic_call_id(rng: random.Random) -> str:
    return f"bill_synth_{uuid.UUID(int=rng.getrandbits(128)).hex[:8]}"


def _build_elements(archetype: Archetype, rng: random.Random) -> dict:
    is_emergent = archetype in ("bls_emergent", "als1_emergent", "als2", "sct")
    has_ecg = archetype in ("als1_emergent", "als1_nonemergent", "als2", "sct")
    med_count = {"bls_nonemergent": 0, "bls_emergent": 0, "als1_nonemergent": 1, "als1_emergent": 1, "als2": 3, "sct": 2}[
        archetype
    ]
    is_sct = archetype == "sct"

    elements: dict = {
        "eDisposition.01": "Community Hospital" if not is_sct else "Regional Trauma Center (inter-facility)",
        "eDisposition.12": "Transported by this EMS Unit",
        "eDisposition.17": "Ground Ambulance",
        "eDisposition.18": "Emergent (Lights and Siren)" if is_emergent else "Non-Emergent (No Lights or Siren)",
        "eDisposition.21": "Hospital",
        "eDisposition.24": rng.choice(["Yes", None]),
        "eTimes.03": "2026-07-20T14:00:00Z",
        "eTimes.06": "2026-07-20T14:12:00Z",
        "eTimes.11": "2026-07-20T14:41:00Z",
        "eCrew.02": "Paramedic",
        "ePatient.15": rng.randint(4, 89),
        "eSituation.11": "Chest pain" if has_ecg else "General weakness",
        "eVitals.06": rng.randint(90, 180),
        "eResponse.99": is_sct or None,  # PoC-invented, synthetic-only SCT indicator -- see module docstring
    }

    if med_count > 0:
        iv = med_count >= 2
        elements["eMedications.03"] = "Fentanyl" if iv else "Aspirin"
        elements["eMedications.04"] = "IV" if iv else "PO"
        elements["eMedications.05"] = "50 mcg" if iv else "324 mg"
        elements["eMedications.06"] = "mg"
    else:
        for eid in ("eMedications.03", "eMedications.04", "eMedications.05", "eMedications.06"):
            elements[eid] = None
    # eMedications.99 is this PoC's own invention (not a real NEMSIS element)
    # -- real NEMSIS represents repeating medications as multiple XML
    # instances, which Agent 02's flat single-slot dict shape can't carry.
    # Only the synthetic generator ever sets this; the mapper falls back to
    # counting the single eMedications.03 slot (0 or 1) when it's absent,
    # which is what real Agent 02 data will always look like.
    if med_count >= 2:
        elements["eMedications.99"] = med_count

    elements["eProcedures.01"] = "2026-07-20T14:12:00Z" if has_ecg else None
    elements["eProcedures.03"] = "12-Lead ECG Acquisition" if has_ecg else None

    return elements


def _completeness_for(elements: dict, rng: random.Random) -> CompletenessInfo:
    populated_ids = [eid for eid in _BILLING_RELEVANT_ELEMENTS if elements.get(eid) is not None]
    # Randomly simulate 0-2 real-world documentation gaps among elements that
    # *were* actually populated, so the completeness signal varies call to
    # call the way real crew documentation does.
    gap_count = rng.choices([0, 1, 2], weights=[0.5, 0.35, 0.15])[0]
    missing = rng.sample(populated_ids, k=min(gap_count, len(populated_ids))) if gap_count else []
    return CompletenessInfo(
        required_total=len(_BILLING_RELEVANT_ELEMENTS),
        populated=len(_BILLING_RELEVANT_ELEMENTS) - len(missing),
        missing=sorted(missing),
    )


def generate_closed_pcr(seed: str | None = None) -> tuple[str, dict, CompletenessInfo]:
    """Returns (call_id, nemsis_elements, completeness). Deterministic for a
    given seed string (so a repeated call_id lookup is stable); unseeded
    (seed=None) uses true randomness, matching this series' established
    "demo batches should genuinely vary" pattern."""
    rng = random.Random(seed) if seed else random.Random()
    archetype = rng.choices(list(_ARCHETYPE_WEIGHTS), weights=list(_ARCHETYPE_WEIGHTS.values()))[0]
    call_id = _new_synthetic_call_id(rng)
    elements = _build_elements(archetype, rng)
    completeness = _completeness_for(elements, rng)
    return call_id, elements, completeness
