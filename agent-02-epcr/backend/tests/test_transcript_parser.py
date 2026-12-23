import random

from app.patient_fixtures import PATIENT_FIXTURES
from app.scenario_templates import SCENARIO_TEMPLATE_IDS, render_transcript
from app.transcript_parser import parse_transcript

_FIXTURE_BY_TEMPLATE = {
    "chest_pain": "synthea_pt_004821",
    "mvc_trauma": "synthea_pt_002214",
    "fall": "synthea_pt_007733",
    "respiratory_distress": "synthea_pt_005560",
    "stroke": "synthea_pt_006102",
}


def _rendered(template_id: str, seed: int = 42):
    fixture = PATIENT_FIXTURES[_FIXTURE_BY_TEMPLATE[template_id]]
    return render_transcript(template_id, fixture, rng=random.Random(seed))


def test_span_offsets_slice_back_to_matched_text():
    for template_id in SCENARIO_TEMPLATE_IDS:
        rendered = _rendered(template_id)
        parsed = parse_transcript(rendered.text)
        assert parsed.spans, f"no spans extracted for {template_id}"
        for span in parsed.spans:
            assert rendered.text[span.start : span.end] == span.text


def test_age_sex_extracted_for_every_template():
    for template_id in SCENARIO_TEMPLATE_IDS:
        rendered = _rendered(template_id)
        parsed = parse_transcript(rendered.text)
        assert parsed.age == rendered.ground_truth["age"]
        assert parsed.sex == rendered.ground_truth["sex"]


def test_chief_complaint_matches_ground_truth():
    for template_id in SCENARIO_TEMPLATE_IDS:
        rendered = _rendered(template_id)
        parsed = parse_transcript(rendered.text)
        assert parsed.chief_complaint == rendered.ground_truth["chief_complaint"]


def test_medications_match_ground_truth():
    for template_id in SCENARIO_TEMPLATE_IDS:
        rendered = _rendered(template_id)
        parsed = parse_transcript(rendered.text)
        assert parsed.medications == rendered.ground_truth["medications"]


def test_findings_match_ground_truth_as_a_set():
    for template_id in SCENARIO_TEMPLATE_IDS:
        rendered = _rendered(template_id)
        parsed = parse_transcript(rendered.text)
        assert sorted(parsed.findings) == sorted(rendered.ground_truth["findings"])


def test_disposition_matches_ground_truth():
    for template_id in SCENARIO_TEMPLATE_IDS:
        rendered = _rendered(template_id)
        parsed = parse_transcript(rendered.text)
        assert parsed.priority == rendered.ground_truth["priority"]
        assert parsed.destination == rendered.ground_truth["destination"]
        assert parsed.destination_prenotified == rendered.ground_truth["destination_prenotified"]


def test_fall_template_medication_route_is_iv():
    rendered = _rendered("fall")
    parsed = parse_transcript(rendered.text)
    assert parsed.medications[0]["route"] == "IV"


def test_respiratory_template_nebulizer_route_normalized():
    rendered = _rendered("respiratory_distress")
    parsed = parse_transcript(rendered.text)
    assert parsed.medications[0]["route"] == "Neb"


def test_disposition_across_many_seeds_for_prenotify_variation():
    saw_prenotified = False
    saw_not_prenotified = False
    for seed in range(30):
        rendered = _rendered("chest_pain", seed=seed)
        parsed = parse_transcript(rendered.text)
        if parsed.destination_prenotified:
            saw_prenotified = True
        else:
            saw_not_prenotified = True
    assert saw_prenotified and saw_not_prenotified
