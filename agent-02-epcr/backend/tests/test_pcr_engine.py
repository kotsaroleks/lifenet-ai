import random

from app.patient_fixtures import PATIENT_FIXTURES
from app.pcr_engine import draft_pcr
from app.scenario_templates import render_transcript
from app.transcript_parser import parse_transcript

_FIXTURE_BY_TEMPLATE = {
    "chest_pain": "synthea_pt_004821",
    "mvc_trauma": "synthea_pt_002214",
    "fall": "synthea_pt_007733",
    "respiratory_distress": "synthea_pt_005560",
    "stroke": "synthea_pt_006102",
}


def _draft_for(template_id: str, seed: int = 1, vitals_snapshot=None):
    fixture = PATIENT_FIXTURES[_FIXTURE_BY_TEMPLATE[template_id]]
    rendered = render_transcript(template_id, fixture, rng=random.Random(seed))
    parsed = parse_transcript(rendered.text)
    elements, narrative = draft_pcr(
        parsed=parsed,
        fixture=fixture,
        call_metadata=rendered.call_metadata.as_dict(),
        vitals_timeline_ref="run_2b7a1c",
        vitals_snapshot=vitals_snapshot,
    )
    return elements, narrative, rendered, parsed


def test_always_missing_fields_stay_none():
    for template_id in _FIXTURE_BY_TEMPLATE:
        elements, _, _, _ = _draft_for(template_id)
        assert elements["eScene.11"] is None
        assert elements["eCrew.01"] is None


def test_patient_fields_from_fixture():
    elements, _, _, _ = _draft_for("chest_pain")
    fixture = PATIENT_FIXTURES["synthea_pt_004821"]
    assert elements["ePatient.15"] == fixture.age
    assert elements["ePatient.25"] == "Male"
    assert elements["eHistory.08"] == fixture.past_medical_history
    assert elements["eHistory.12"] == fixture.home_medications


def test_eSituation_mapped_per_scenario():
    elements, _, _, _ = _draft_for("stroke")
    assert elements["eSituation.09"] == "Weakness (Focal)"
    assert elements["eSituation.11"] == "Suspected Acute Stroke/CVA"


def test_vitals_stay_empty_without_a_source():
    elements, _, _, _ = _draft_for("respiratory_distress", vitals_snapshot=None)
    for element_id in ("eVitals.01", "eVitals.06", "eVitals.07", "eVitals.10", "eVitals.12", "eVitals.14"):
        assert elements[element_id] is None
    assert elements["eVitals.source_ref"] is None


def test_live_vitals_used_when_snapshot_provided():
    snapshot = {"heart_rate_bpm": 130, "spo2_pct": 91, "resp_rate_bpm": 24, "bp_systolic": 160, "bp_diastolic": 100}
    elements, _, _, _ = _draft_for("chest_pain", vitals_snapshot=snapshot)
    assert elements["eVitals.10"] == 130
    assert elements["eVitals.source_ref"] == "live:run_2b7a1c"


def test_medications_populated_only_when_given():
    elements, _, _, parsed = _draft_for("chest_pain")
    assert parsed.medications  # chest_pain always has aspirin
    assert elements["eMedications.03"] == "aspirin"
    assert elements["eMedications.04"] == "PO"
    assert elements["eMedications.06"] == "mg"

    elements_stroke, _, _, parsed_stroke = _draft_for("stroke")
    assert not parsed_stroke.medications
    for element_id in ("eMedications.01", "eMedications.03", "eMedications.04", "eMedications.05"):
        assert elements_stroke[element_id] is None


def test_procedure_populated_only_when_ecg_performed():
    elements_chest, _, _, _ = _draft_for("chest_pain")
    assert elements_chest["eProcedures.03"] == "12-Lead ECG Acquisition"

    elements_fall, _, _, _ = _draft_for("fall")
    assert elements_fall["eProcedures.01"] is None
    assert elements_fall["eProcedures.03"] is None


def test_disposition_prenotify_gates_element_24():
    saw_populated = False
    saw_none = False
    for seed in range(20):
        elements, _, rendered, _ = _draft_for("chest_pain", seed=seed)
        if rendered.destination_prenotified:
            assert elements["eDisposition.24"] == "Yes"
            saw_populated = True
        else:
            assert elements["eDisposition.24"] is None
            saw_none = True
    assert saw_populated and saw_none


def test_gcs_only_populated_when_mentioned_in_transcript():
    elements_mvc, _, _, _ = _draft_for("mvc_trauma")
    assert elements_mvc["eVitals.19-22"] is not None

    elements_chest, _, _, _ = _draft_for("chest_pain")
    assert elements_chest["eVitals.19-22"] is None


def test_narrative_contains_key_facts():
    _, narrative, _, parsed = _draft_for("chest_pain")
    assert "58 y/o M" in narrative
    assert "Aspirin" in narrative
    assert f"Transported P{parsed.priority}" in narrative
