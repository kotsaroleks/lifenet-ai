import random

import pytest

from app.patient_fixtures import PATIENT_FIXTURES
from app.protocol_library import ALL_COMPETENCY_AREAS, CITATION_SOURCE
from app.scenario_templates import TEMPLATES, build_presentation, get_template

ALL_CASE_TYPES = list(TEMPLATES.keys())


def test_four_templates_registered():
    assert set(ALL_CASE_TYPES) == {"cardiac", "trauma", "respiratory", "stroke"}


@pytest.mark.parametrize("case_type", ALL_CASE_TYPES)
def test_each_template_has_exactly_three_decision_points(case_type):
    template = get_template(case_type)
    assert len(template.decision_points) == 3


@pytest.mark.parametrize("case_type", ALL_CASE_TYPES)
def test_each_decision_point_has_exactly_one_recommended_choice_among_its_options(case_type):
    template = get_template(case_type)
    for dp in template.decision_points:
        assert len(dp.options) >= 2
        assert dp.recommended_choice in dp.options
        assert dp.options.count(dp.recommended_choice) == 1


@pytest.mark.parametrize("case_type", ALL_CASE_TYPES)
def test_each_decision_point_has_nonempty_citation_and_competency_area(case_type):
    template = get_template(case_type)
    for dp in template.decision_points:
        assert dp.competency_area in ALL_COMPETENCY_AREAS
        assert dp.protocol_reference.strip() != ""
        assert CITATION_SOURCE in dp.protocol_reference
        assert dp.note.strip() != ""


@pytest.mark.parametrize("case_type", ALL_CASE_TYPES)
def test_template_competency_area_matches_all_its_decision_points(case_type):
    template = get_template(case_type)
    for dp in template.decision_points:
        assert dp.competency_area == template.competency_area


@pytest.mark.parametrize("case_type", ALL_CASE_TYPES)
def test_build_presentation_nonempty_for_every_fixture(case_type):
    rng = random.Random(42)
    for fixture in PATIENT_FIXTURES.values():
        text = build_presentation(case_type, fixture, rng)
        assert text.strip() != ""
        assert str(fixture.age) in text
        assert fixture.sex in text


def test_build_presentation_varies_with_rng_seed():
    fixture = next(iter(PATIENT_FIXTURES.values()))
    texts = {build_presentation("cardiac", fixture, random.Random(i)) for i in range(10)}
    assert len(texts) > 1
