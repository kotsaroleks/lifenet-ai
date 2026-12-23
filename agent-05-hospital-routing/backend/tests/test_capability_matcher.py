import pytest

from app.capability_matcher import capability_match, is_candidate


@pytest.mark.parametrize(
    "level,expected_score,expected_label",
    [
        ("Comprehensive", 1.0, "Comprehensive Stroke Center"),
        ("Primary", 0.6, "Primary Stroke Center"),
        (None, 0.0, "No stroke designation"),
    ],
)
def test_stroke_capability_match(level, expected_score, expected_label):
    result = capability_match("stroke", {"stroke_center_level": level})
    assert result.sub_score == expected_score
    assert result.label == expected_label


@pytest.mark.parametrize(
    "cath_lab,expected_score,expected_label",
    [
        (True, 1.0, "Cath lab available"),
        (False, 0.0, "No cath lab"),
    ],
)
def test_stemi_capability_match(cath_lab, expected_score, expected_label):
    result = capability_match("STEMI", {"cath_lab": cath_lab})
    assert result.sub_score == expected_score
    assert result.label == expected_label


@pytest.mark.parametrize(
    "level,expected_score",
    [
        ("I", 1.0),
        ("II", 0.75),
        ("III", 0.4),
        ("IV", 0.4),
        (None, 0.0),
    ],
)
def test_trauma_capability_match(level, expected_score):
    result = capability_match("trauma", {"trauma_level": level})
    assert result.sub_score == expected_score
    expected_label = f"Level {level} Trauma Center" if level else "No trauma designation"
    assert result.label == expected_label


def test_unknown_condition_raises():
    with pytest.raises(ValueError):
        capability_match("flu", {})


def test_is_candidate_true_when_has_ed():
    assert is_candidate({"has_emergency_department": True}) is True


def test_is_candidate_false_when_no_ed():
    assert is_candidate({"has_emergency_department": False}) is False


def test_is_candidate_defaults_true_when_field_missing():
    assert is_candidate({}) is True
