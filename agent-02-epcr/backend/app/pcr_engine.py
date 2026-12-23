"""PCR Drafting Engine.

Maps parser output + a patient fixture + a vitals snapshot (live or baseline)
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

_SCENARIO_SITUATION: dict[str, dict[str, str]] = {
    "chest_pain": {
        "anatomic_location": "Chest",
        "organ_system": "Cardiovascular",
        "primary_symptom": "Chest Pain",
        "primary_impression": "Suspected Acute Coronary Syndrome",
    },
    "mvc_trauma": {
        "anatomic_location": "Multiple/Other",
        "organ_system": "Musculoskeletal/Trauma",
        "primary_symptom": "Traumatic Injury",
        "primary_impression": "Blunt Trauma, Motor Vehicle Collision",
    },
    "fall": {
        "anatomic_location": "Hip/Pelvis",
        "organ_system": "Musculoskeletal/Trauma",
        "primary_symptom": "Traumatic Injury",
        "primary_impression": "Fall Injury",
    },
    "respiratory_distress": {
        "anatomic_location": "Chest",
        "organ_system": "Respiratory",
        "primary_symptom": "Shortness of Breath / Dyspnea",
        "primary_impression": "Acute Exacerbation of COPD",
    },
    "stroke": {
        "anatomic_location": "Head/Neurological",
        "organ_system": "Neurological",
        "primary_symptom": "Weakness (Focal)",
        "primary_impression": "Suspected Acute Stroke/CVA",
    },
}

_BASELINE_VITALS: dict[str, dict[str, float]] = {
    "chest_pain": {"heart_rate_bpm": 110, "spo2_pct": 94, "resp_rate_bpm": 22, "bp_systolic": 155, "bp_diastolic": 95},
    "mvc_trauma": {"heart_rate_bpm": 105, "spo2_pct": 96, "resp_rate_bpm": 20, "bp_systolic": 110, "bp_diastolic": 70},
    "fall": {"heart_rate_bpm": 88, "spo2_pct": 96, "resp_rate_bpm": 18, "bp_systolic": 128, "bp_diastolic": 78},
    "respiratory_distress": {
        "heart_rate_bpm": 112, "spo2_pct": 88, "resp_rate_bpm": 26, "bp_systolic": 138, "bp_diastolic": 84,
    },
    "stroke": {"heart_rate_bpm": 82, "spo2_pct": 97, "resp_rate_bpm": 18, "bp_systolic": 172, "bp_diastolic": 96},
}

_DOSAGE_UNIT_RE = re.compile(r"[\d.]+\s?([A-Za-z]+)")


def _dosage_unit(dose: str) -> str | None:
    match = _DOSAGE_UNIT_RE.match(dose)
    return match.group(1) if match else None


def draft_pcr(
    parsed: ParsedTranscript,
    fixture: PatientFixture,
    call_metadata: dict[str, str],
    scenario_template: str,
    vitals_timeline_ref: str,
    vitals_snapshot: dict | None,
) -> tuple[dict[str, object], str]:
    situation = _SCENARIO_SITUATION[scenario_template]
    vitals = vitals_snapshot if vitals_snapshot else _BASELINE_VITALS[scenario_template]
    source_ref = f"live:{vitals_timeline_ref}" if vitals_snapshot else f"vitals_timeline_ref:{vitals_timeline_ref}"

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
        "eSituation.07": situation["anatomic_location"],
        "eSituation.08": situation["organ_system"],
        "eSituation.09": situation["primary_symptom"],
        "eSituation.10": None,
        "eSituation.11": situation["primary_impression"],
        # This PoC's fixtures don't distinguish allergy categories, so the same
        # list is used for both medication and environmental/food allergies.
        "eHistory.06": list(fixture.allergies),
        "eHistory.07": list(fixture.allergies),
        "eHistory.08": list(fixture.past_medical_history),
        "eHistory.12": list(fixture.home_medications),
        "eVitals.01": call_metadata["unit_arrived_scene"],
        "eVitals.06": vitals["bp_systolic"],
        "eVitals.07": vitals["bp_diastolic"],
        "eVitals.10": vitals["heart_rate_bpm"],
        "eVitals.12": vitals["spo2_pct"],
        "eVitals.14": vitals["resp_rate_bpm"],
        "eVitals.19-22": next((f for f in parsed.findings if f.startswith("GCS ")), None),
        "eVitals.source_ref": source_ref,
        "eDisposition.01": parsed.destination,
        "eDisposition.12": "Transported by this EMS Unit",
        "eDisposition.17": "Ground Ambulance",
        "eDisposition.18": "Emergent (Lights and Siren)" if parsed.priority == 1 else "Non-Emergent (No Lights or Siren)",
        "eDisposition.21": "Hospital",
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
    parts = [f"{age_sex}, {parsed.chief_complaint}."]

    for med in parsed.medications:
        parts.append(f"{med['name'].capitalize()} {med['dose']} {med['route']} given {med['time']}.")

    if parsed.findings:
        parts.append("; ".join(parsed.findings) + ".")

    disposition = f"Transported P{parsed.priority}"
    if parsed.destination_prenotified and parsed.prenotify_text:
        disposition += f", {parsed.prenotify_text}"
    parts.append(disposition + ".")

    return " ".join(parts)
