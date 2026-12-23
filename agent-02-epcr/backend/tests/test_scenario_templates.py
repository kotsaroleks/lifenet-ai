import random

from app.patient_fixtures import PATIENT_FIXTURES
from app.scenario_templates import SCENARIO_TEMPLATE_IDS, render_transcript

_FIXTURE_BY_TEMPLATE = {
    "chest_pain": "synthea_pt_004821",
    "mvc_trauma": "synthea_pt_002214",
    "fall": "synthea_pt_007733",
    "respiratory_distress": "synthea_pt_005560",
    "stroke": "synthea_pt_006102",
}


def test_all_five_templates_covered():
    assert set(SCENARIO_TEMPLATE_IDS) == set(_FIXTURE_BY_TEMPLATE.keys())


def test_each_template_renders_consistently_with_ground_truth():
    for template_id in SCENARIO_TEMPLATE_IDS:
        fixture = PATIENT_FIXTURES[_FIXTURE_BY_TEMPLATE[template_id]]
        rendered = render_transcript(template_id, fixture, rng=random.Random(42))

        assert f"{fixture.age}-year-old {fixture.sex}" in rendered.text
        assert rendered.ground_truth["chief_complaint"] in rendered.text
        assert f"Transporting priority {rendered.priority} to {rendered.destination}" in rendered.text

        if rendered.has_medication:
            assert len(rendered.ground_truth["medications"]) >= 1
            med = rendered.ground_truth["medications"][0]
            assert f"Administered {med['dose']} {med['name']}" in rendered.text
            assert f"at {med['time']}" in rendered.text
        else:
            assert rendered.ground_truth["medications"] == []
            assert "Administered" not in rendered.text

        if rendered.destination_prenotified:
            assert rendered.prenotify_text in rendered.text
        else:
            assert rendered.prenotify_text not in rendered.text or rendered.prenotify_text == ""


def test_fall_template_never_prenotifies():
    fixture = PATIENT_FIXTURES["synthea_pt_007733"]
    for seed in range(10):
        rendered = render_transcript("fall", fixture, rng=random.Random(seed))
        assert rendered.destination_prenotified is False
        assert rendered.priority == 2


def test_call_metadata_times_are_sequential():
    fixture = PATIENT_FIXTURES["synthea_pt_004821"]
    rendered = render_transcript("chest_pain", fixture, rng=random.Random(7))
    m = rendered.call_metadata
    assert m.unit_notified < m.unit_en_route < m.unit_arrived_scene < m.unit_left_scene < m.patient_arrived_destination


def test_unknown_template_raises():
    import pytest

    with pytest.raises(ValueError):
        render_transcript("not_a_template", PATIENT_FIXTURES["synthea_pt_004821"])
