"""Curated NEMSIS v3 data element table.

This is a hand-curated, representative SUBSET (~47 elements) of real, publicly
documented NEMSIS v3 Data Dictionary element IDs and names -- NOT the full
official standard, and NOT downloaded/parsed from the nemsis.org XSD. It exists
to give the completeness checker something structurally real to check against
for a PoC demo. A real MVP would validate against the actual published XSD.

`applies_if_medication_given` / `applies_if_procedure_performed` mark the two
genuinely conditional groups in this subset: NEMSIS medication/procedure
elements are repeating groups that legitimately have zero entries when no
medication or procedure occurred on a call, so they should not count toward
`required_total` for a call where none applies. Every other required element
is required on every call.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Datatype = Literal["string", "number", "coded", "list", "datetime"]


@dataclass(frozen=True)
class NemsisElement:
    element_id: str
    section: str
    label: str
    required: bool
    datatype: Datatype
    applies_if_medication_given: bool = False
    applies_if_procedure_performed: bool = False


NEMSIS_ELEMENTS: list[NemsisElement] = [
    # eScene
    NemsisElement("eScene.11", "eScene", "Scene GPS Location", True, "string"),
    NemsisElement("eScene.15", "eScene", "Scene Safety Concerns Noted", False, "string"),
    # eTimes
    NemsisElement("eTimes.03", "eTimes", "Unit Notified by Dispatch Date/Time", True, "datetime"),
    NemsisElement("eTimes.05", "eTimes", "Unit En Route Date/Time", True, "datetime"),
    NemsisElement("eTimes.06", "eTimes", "Unit Arrived on Scene Date/Time", True, "datetime"),
    NemsisElement("eTimes.09", "eTimes", "Unit Left Scene Date/Time", True, "datetime"),
    NemsisElement("eTimes.11", "eTimes", "Patient Arrived at Destination Date/Time", True, "datetime"),
    # eCrew
    NemsisElement("eCrew.01", "eCrew", "Crew Member ID", True, "string"),
    NemsisElement("eCrew.02", "eCrew", "Crew Member Level", True, "coded"),
    NemsisElement("eCrew.03", "eCrew", "Crew Member Response Role", False, "coded"),
    # ePatient
    NemsisElement("ePatient.15", "ePatient", "Age", True, "number"),
    NemsisElement("ePatient.16", "ePatient", "Age Units", True, "coded"),
    NemsisElement("ePatient.25", "ePatient", "Sex", True, "coded"),
    # eSituation
    NemsisElement("eSituation.07", "eSituation", "Chief Complaint Anatomic Location", True, "coded"),
    NemsisElement("eSituation.08", "eSituation", "Chief Complaint Organ System", True, "coded"),
    NemsisElement("eSituation.09", "eSituation", "Primary Symptom", True, "coded"),
    NemsisElement("eSituation.10", "eSituation", "Other Associated Symptoms", False, "list"),
    NemsisElement("eSituation.11", "eSituation", "Provider's Primary Impression", True, "coded"),
    # eHistory
    NemsisElement("eHistory.06", "eHistory", "Medication Allergies", True, "list"),
    NemsisElement("eHistory.07", "eHistory", "Environmental/Food Allergies", True, "list"),
    NemsisElement("eHistory.08", "eHistory", "Medical/Surgical History", True, "list"),
    NemsisElement("eHistory.12", "eHistory", "Current Medications", True, "list"),
    # eVitals
    NemsisElement("eVitals.01", "eVitals", "Vitals Signs Taken Date/Time", True, "datetime"),
    NemsisElement("eVitals.06", "eVitals", "Systolic Blood Pressure (SBP)", True, "number"),
    NemsisElement("eVitals.07", "eVitals", "Diastolic Blood Pressure (DBP)", True, "number"),
    NemsisElement("eVitals.10", "eVitals", "Heart Rate", True, "number"),
    NemsisElement("eVitals.12", "eVitals", "Pulse Oximetry (SpO2)", True, "number"),
    NemsisElement("eVitals.14", "eVitals", "Respiratory Rate", True, "number"),
    NemsisElement("eVitals.19-22", "eVitals", "Glasgow Coma Score (E/V/M/Total)", True, "coded"),
    NemsisElement(
        "eVitals.source_ref", "eVitals", "Vitals Timeline Reference (PoC-only, not a real NEMSIS ID)", False, "string"
    ),
    # eMedications (repeating group: 0+ entries per call)
    NemsisElement(
        "eMedications.01", "eMedications", "Date/Time Medication Administered", True, "datetime",
        applies_if_medication_given=True,
    ),
    NemsisElement(
        "eMedications.02", "eMedications", "Medication Administered Prior to this Unit's EMS Care", True, "coded",
        applies_if_medication_given=True,
    ),
    NemsisElement(
        "eMedications.03", "eMedications", "Medication Administered", True, "coded",
        applies_if_medication_given=True,
    ),
    NemsisElement(
        "eMedications.04", "eMedications", "Medication Administered Route", True, "coded",
        applies_if_medication_given=True,
    ),
    NemsisElement(
        "eMedications.05", "eMedications", "Medication Dosage", True, "number",
        applies_if_medication_given=True,
    ),
    NemsisElement(
        "eMedications.06", "eMedications", "Medication Dosage Units", True, "coded",
        applies_if_medication_given=True,
    ),
    NemsisElement("eMedications.07", "eMedications", "Response to Medication", False, "coded"),
    # eProcedures (repeating group: 0+ entries per call)
    NemsisElement(
        "eProcedures.01", "eProcedures", "Date/Time Procedure Performed", True, "datetime",
        applies_if_procedure_performed=True,
    ),
    NemsisElement(
        "eProcedures.03", "eProcedures", "Procedure", True, "coded",
        applies_if_procedure_performed=True,
    ),
    NemsisElement("eProcedures.06", "eProcedures", "Procedure Successful", False, "coded"),
    # eDisposition
    NemsisElement("eDisposition.01", "eDisposition", "Destination/Transferred To, Name", True, "string"),
    NemsisElement("eDisposition.12", "eDisposition", "Incident/Patient Disposition", True, "coded"),
    NemsisElement("eDisposition.17", "eDisposition", "Transport Mode from Scene", True, "coded"),
    NemsisElement("eDisposition.18", "eDisposition", "Additional Transport Mode Descriptors", True, "coded"),
    NemsisElement("eDisposition.21", "eDisposition", "Type of Destination", True, "coded"),
    NemsisElement("eDisposition.24", "eDisposition", "Destination Team Pre-Arrival Alert or Activation", True, "coded"),
    NemsisElement("eDisposition.25", "eDisposition", "Date/Time of Destination Prearrival Alert", False, "datetime"),
]


def get_element(element_id: str) -> NemsisElement | None:
    for element in NEMSIS_ELEMENTS:
        if element.element_id == element_id:
            return element
    return None
