from app.completeness import compute_completeness
from app.nemsis_elements import NEMSIS_ELEMENTS


def _all_populated_draft() -> dict:
    draft = {}
    for e in NEMSIS_ELEMENTS:
        if e.datatype == "number":
            draft[e.element_id] = 0
        elif e.datatype == "list":
            draft[e.element_id] = ["x"]
        else:
            draft[e.element_id] = "x"
    return draft


def test_fully_populated_draft_has_zero_missing():
    draft = _all_populated_draft()
    result = compute_completeness(draft, has_medication=True, has_procedure=True)
    assert result["populated"] == result["required_total"]
    assert result["missing"] == []


def test_empty_draft_missing_equals_required_total():
    result = compute_completeness({}, has_medication=True, has_procedure=True)
    assert result["populated"] == 0
    assert len(result["missing"]) == result["required_total"]


def test_medication_elements_excluded_when_no_medication_given():
    with_med = compute_completeness({}, has_medication=True, has_procedure=True)
    without_med = compute_completeness({}, has_medication=False, has_procedure=True)
    assert without_med["required_total"] < with_med["required_total"]


def test_procedure_elements_excluded_when_no_procedure_performed():
    with_proc = compute_completeness({}, has_medication=True, has_procedure=True)
    without_proc = compute_completeness({}, has_medication=True, has_procedure=False)
    assert without_proc["required_total"] < with_proc["required_total"]


def test_zero_is_a_valid_populated_numeric_value():
    draft = _all_populated_draft()
    draft["eVitals.06"] = 0  # legitimately zero SBP reading should still count as populated
    result = compute_completeness(draft, has_medication=True, has_procedure=True)
    assert result["missing"] == []


def test_missing_field_named_with_label():
    draft = _all_populated_draft()
    del draft["eScene.11"]
    result = compute_completeness(draft, has_medication=True, has_procedure=True)
    assert any("eScene.11" in m for m in result["missing"])
