"""PCR Drafting Engine.

Maps parser output + a patient fixture + a live vitals snapshot (if any)
+ call metadata onto the curated NEMSIS element table, and builds a concise
narrative draft in the same clinical-shorthand tone as the spec's own sample.

Two elements are always left unpopulated by design (`eScene.11` Scene GPS,
`eCrew.01` Crew Member ID) -- the crew must fill these in via the review UI.
`eDisposition.24` and the eVitals GCS composite are populated only when the
transcript actually supports them, so completeness gaps vary realistically
across scenarios and runs rather than being hardcoded to the same 3 fields
every time.
"""

from __future__ import annotations

import re

from app.patient_fixtures import PatientFixture
from app.transcript_parser import ParsedTranscript

# Keyed by what the transcript actually says, never by the scenario the call was
# started with: text that names no complaint yields no impression.
_SITUATIONS: list[tuple[str, dict[str, str]]] = [
    (r"\bMVC\b", {
        "anatomic_location": "Multiple/Other",
        "organ_system": "Musculoskeletal/Trauma",
        "primary_symptom": "Traumatic Injury",
        "primary_impression": "Blunt Trauma, Motor Vehicle Collision",
    }),
    (r"\bfall\b", {
        "anatomic_location": "Hip/Pelvis",
        "organ_system": "Musculoskeletal/Trauma",
        "primary_symptom": "Traumatic Injury",
        "primary_impression": "Fall Injury",
    }),
    (r"\bweakness\b", {
        "anatomic_location": "Head/Neurological",
        "organ_system": "Neurological",
        "primary_symptom": "Weakness (Focal)",
        "primary_impression": "Suspected Acute Stroke/CVA",
    }),
    (r"\bshortness of breath\b", {
        "anatomic_location": "Chest",
        "organ_system": "Respiratory",
        "primary_symptom": "Shortness of Breath / Dyspnea",
        "primary_impression": "Acute Exacerbation of COPD",
    }),
    (r"\bchest pain\b", {
        "anatomic_location": "Chest",
        "organ_system": "Cardiovascular",
        "primary_symptom": "Chest Pain",
        "primary_impression": "Suspected Acute Coronary Syndrome",
    }),
]


def _situation_for(chief_complaint: str | None) -> dict[str, str]:
    for pattern, situation in _SITUATIONS:
        if chief_complaint and re.search(pattern, chief_complaint, re.IGNORECASE):
            return situation
    return {}


_DOSAGE_UNIT_RE = re.compile(r"[\d.]+\s?([A-Za-z]+)")


def _dosage_unit(dose: str) -> str | None:
    match = _DOSAGE_UNIT_RE.match(dose)
    return match.group(1) if match else None


def draft_pcr(
    parsed: ParsedTranscript,
    fixture: PatientFixture,
    call_metadata: dict[str, str],
    vitals_timeline_ref: str,
    vitals_snapshot: dict | None,
) -> tuple[dict[str, object], str]:
    situation = _situation_for(parsed.chief_complaint)
    vitals = vitals_snapshot or {}
    source_ref = f"live:{vitals_timeline_ref}" if vitals_snapshot else None
    transported = parsed.priority is not None

    has_medication = len(parsed.medications) > 0
    has_procedure = parsed.ecg_finding is not None

    elements: dict[str, object] = {
        "eScene.11": None,
        "eScene.15": None,
        "eTimes.03": call_metadata["unit_notified"],
        "eTimes.05": call_metadata["unit_en_route"],
        "eTimes.06": call_metadata["unit_arrived_scene"],
        "eTimes.09": call_metadata["unit_left_scene"],
        "eTimes.11": call_metadata["patient_arrived_destination"],
        "eCrew.01": None,
        "eCrew.02": "Paramedic",
        "eCrew.03": None,
        "ePatient.15": fixture.age,
        "ePatient.16": "Years",
        "ePatient.25": fixture.sex.capitalize(),
        "eSituation.07": situation.get("anatomic_location"),
        "eSituation.08": situation.get("organ_system"),
        "eSituation.09": situation.get("primary_symptom"),
        "eSituation.10": None,
        "eSituation.11": situation.get("primary_impression"),
        # This PoC's fixtures don't distinguish allergy categories, so the same
        # list is used for both medication and environmental/food allergies.
        "eHistory.06": list(fixture.allergies),
        "eHistory.07": list(fixture.allergies),
        "eHistory.08": list(fixture.past_medical_history),
        "eHistory.12": list(fixture.home_medications),
        "eVitals.01": call_metadata["unit_arrived_scene"] if vitals_snapshot else None,
        "eVitals.06": vitals.get("bp_systolic"),
        "eVitals.07": vitals.get("bp_diastolic"),
        "eVitals.10": vitals.get("heart_rate_bpm"),
        "eVitals.12": vitals.get("spo2_pct"),
        "eVitals.14": vitals.get("resp_rate_bpm"),
        "eVitals.19-22": next((f for f in parsed.findings if f.startswith("GCS ")), None),
        "eVitals.source_ref": source_ref,
        "eDisposition.01": parsed.destination,
        "eDisposition.12": "Transported by this EMS Unit" if transported else None,
        "eDisposition.17": "Ground Ambulance" if transported else None,
        "eDisposition.18": (
            None if not transported
            else "Emergent (Lights and Siren)" if parsed.priority == 1
            else "Non-Emergent (No Lights or Siren)"
        ),
        "eDisposition.21": "Hospital" if parsed.destination else None,
        "eDisposition.24": "Yes" if parsed.destination_prenotified else None,
        "eDisposition.25": call_metadata["unit_left_scene"] if parsed.destination_prenotified else None,
    }

    if has_medication:
        med = parsed.medications[0]
        elements.update(
            {
                "eMedications.01": med["time"],
                "eMedications.02": "No",
                "eMedications.03": med["name"],
                "eMedications.04": med["route"],
                "eMedications.05": med["dose"],
                "eMedications.06": _dosage_unit(med["dose"]),
            }
        )
    else:
        for element_id in (
            "eMedications.01", "eMedications.02", "eMedications.03",
            "eMedications.04", "eMedications.05", "eMedications.06",
        ):
            elements[element_id] = None
    elements["eMedications.07"] = None

    if has_procedure:
        elements["eProcedures.01"] = call_metadata["unit_arrived_scene"]
        elements["eProcedures.03"] = "12-Lead ECG Acquisition"
    else:
        elements["eProcedures.01"] = None
        elements["eProcedures.03"] = None
    elements["eProcedures.06"] = None

    narrative = _build_narrative(parsed, fixture)
    return elements, narrative


def _build_narrative(parsed: ParsedTranscript, fixture: PatientFixture) -> str:
    age_sex = f"{fixture.age} y/o {fixture.sex[0].upper()}"
    parts = [f"{age_sex}, {parsed.chief_complaint}." if parsed.chief_complaint else f"{age_sex}."]

    for med in parsed.medications:
        parts.append(f"{med['name'].capitalize()} {med['dose']} {med['route']} given {med['time']}.")

    if parsed.findings:
        parts.append("; ".join(parsed.findings) + ".")

    if parsed.priority is not None:
        disposition = f"Transported P{parsed.priority}"
        if parsed.destination_prenotified and parsed.prenotify_text:
            disposition += f", {parsed.prenotify_text}"
        parts.append(disposition + ".")

    return " ".join(parts)
