from app.protocol_library import (
    ALL_COMPETENCY_AREAS,
    CITATION_SOURCE,
    COMPETENCY_AREA_CARDIOVASCULAR,
    citation,
)


def test_citation_includes_source_and_area_and_subitem():
    result = citation(COMPETENCY_AREA_CARDIOVASCULAR, "Acute Coronary Syndrome")
    assert CITATION_SOURCE in result
    assert COMPETENCY_AREA_CARDIOVASCULAR in result
    assert "Acute Coronary Syndrome" in result


def test_citation_does_not_invent_instructional_guideline_numbers():
    result = citation(COMPETENCY_AREA_CARDIOVASCULAR, "Chest pain")
    assert "Instructional Guideline" not in result


def test_all_competency_areas_has_four_real_sections():
    assert len(ALL_COMPETENCY_AREAS) == 4
    assert "Medicine: Cardiovascular" in ALL_COMPETENCY_AREAS
    assert "Trauma" in ALL_COMPETENCY_AREAS
    assert "Medicine: Respiratory" in ALL_COMPETENCY_AREAS
    assert "Medicine: Neurology" in ALL_COMPETENCY_AREAS
