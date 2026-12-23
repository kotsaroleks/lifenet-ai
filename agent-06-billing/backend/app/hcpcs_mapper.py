"""Pure billable-line-item extraction: maps a closed PCR's NEMSIS elements to
real HCPCS ambulance transport codes + a mileage line item. No ML, no LLM --
an explicit, auditable decision tree so every mapping is traceable back to a
specific real NEMSIS element (or, for mileage, an honest "no source" label).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Literal

TransportLevel = Literal["BLS", "ALS1", "ALS2", "SCT"]

_TRANSPORT_CODE_TABLE: dict[tuple[TransportLevel, bool], str] = {
    ("BLS", False): "A0428",
    ("BLS", True): "A0429",
    ("ALS1", False): "A0426",
    ("ALS1", True): "A0427",
    ("ALS2", False): "A0433",
    ("ALS2", True): "A0433",  # real HCPCS code set has no emergency/non-emergency split for ALS2
    ("SCT", False): "A0434",
    ("SCT", True): "A0434",  # nor for SCT
}

_TRANSPORT_DESCRIPTIONS: dict[str, str] = {
    "A0426": "ALS1 non-emergency transport",
    "A0427": "ALS1 emergency transport",
    "A0428": "BLS non-emergency transport",
    "A0429": "BLS emergency transport",
    "A0433": "ALS2",
    "A0434": "Specialty care transport (SCT)",
}

# CMS Benefit Policy Manual ch. 10, 30.1.1: ALS2 needs at least three separate
# IV push/bolus or infusion administrations, or an ALS2 procedure (an
# intraosseous line is one). Oral and nebulized doses never count toward it.
ALS2_IV_ADMINISTRATION_THRESHOLD = 3
# Routes treated as beyond basic life support scope. Scope of practice is set
# by each state, so this errs toward the cheaper code.
_ALS_ROUTES = {"IV", "IO", "IM"}

# A0432 (rural paramedic ALS intercept) is deliberately never auto-selected --
# it depends on a two-unit dispatch/organizational fact (a volunteer BLS unit
# met by a separate paramedic intercept unit) that neither Agent 02's real
# NEMSIS subset nor a plausible single-call synthetic PCR can represent. It
# stays priced in the fee schedule fixture (a biller can apply it manually)
# but this mapper will never emit it.


@dataclass(frozen=True)
class ExtractedLineItem:
    hcpcs_code: str
    description: str
    quantity: float | None
    source_nemsis_field: str
    mileage_source: Literal["estimated"] | None = None


def _is_emergent(nemsis_elements: dict) -> bool:
    # eDisposition.18 is the only priority signal either data source exposes.
    # Missing/anything else defaults to non-emergent -- a conservative,
    # documented default rather than assuming the more expensive code.
    return nemsis_elements.get("eDisposition.18") == "Emergent (Lights and Siren)"


def _medication_count(nemsis_elements: dict) -> int:
    # eMedications.99 is this PoC's own invention (see pcr_generator.py) for
    # a 2+ medication count; real Agent 02 data never sets it, so this falls
    # back to counting the single eMedications.03 slot (0 or 1).
    if "eMedications.99" in nemsis_elements:
        return int(nemsis_elements["eMedications.99"])
    return 1 if nemsis_elements.get("eMedications.03") is not None else 0


def _has_ecg(nemsis_elements: dict) -> bool:
    return nemsis_elements.get("eProcedures.03") == "12-Lead ECG Acquisition"


def _has_sct_indicator(nemsis_elements: dict) -> bool:
    # eResponse.99 is this PoC's own invention (see pcr_generator.py) --
    # NOT a real NEMSIS element. Only the synthetic generator ever sets it;
    # real Agent 02 data will never carry an SCT signal at all.
    return bool(nemsis_elements.get("eResponse.99"))


def _determine_transport_level(nemsis_elements: dict) -> tuple[TransportLevel, str]:
    if _has_sct_indicator(nemsis_elements):
        return "SCT", "eResponse.99 (PoC-invented SCT indicator, synthetic PCRs only)"

    route = nemsis_elements.get("eMedications.04")
    med_count = _medication_count(nemsis_elements)
    if route == "IV" and med_count >= ALS2_IV_ADMINISTRATION_THRESHOLD:
        source = "eMedications.99" if "eMedications.99" in nemsis_elements else "eMedications.03"
        return "ALS2", f"{source} ({med_count} IV administrations)"
    if route == "IO":
        return "ALS2", "eMedications.04 (intraosseous line)"

    als_medication = med_count >= 1 and route in _ALS_ROUTES
    if _has_ecg(nemsis_elements):
        source = "eProcedures.03 (12-Lead ECG Acquisition)"
        return "ALS1", f"{source} + eMedications.04" if als_medication else source
    if als_medication:
        return "ALS1", f"eMedications.04 ({route} medication)"

    return "BLS", "no ALS-level procedures or medications documented"


def _synthesize_mileage(call_id: str) -> float:
    digest = int(hashlib.sha256(call_id.encode()).hexdigest(), 16)
    return round(3.0 + (digest % 1500) / 100.0, 1)  # 3.0-17.9 mi, plausible ground-EMS range


def extract_line_items(nemsis_elements: dict, call_id: str) -> list[ExtractedLineItem]:
    emergent = _is_emergent(nemsis_elements)
    level, level_source = _determine_transport_level(nemsis_elements)
    transport_code = _TRANSPORT_CODE_TABLE[(level, emergent)]
    emergent_source = (
        "eDisposition.18 (Emergent)" if emergent else "eDisposition.18 (Non-Emergent, or not documented)"
    )

    transport_item = ExtractedLineItem(
        hcpcs_code=transport_code,
        description=_TRANSPORT_DESCRIPTIONS[transport_code],
        quantity=None,
        source_nemsis_field=f"{emergent_source} + {level_source}",
    )
    mileage_item = ExtractedLineItem(
        hcpcs_code="A0425",
        description="Ground mileage, per statute mile",
        quantity=_synthesize_mileage(call_id),
        source_nemsis_field="synthesized -- no NEMSIS mileage field is available from either data source (see README)",
        mileage_source="estimated",
    )
    return [transport_item, mileage_item]
