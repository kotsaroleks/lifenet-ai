from app.nemsis_elements import NEMSIS_ELEMENTS, get_element


def test_all_element_ids_unique():
    ids = [e.element_id for e in NEMSIS_ELEMENTS]
    assert len(ids) == len(set(ids))


def test_element_count_and_required_breakdown():
    assert len(NEMSIS_ELEMENTS) >= 40
    required = [e for e in NEMSIS_ELEMENTS if e.required]
    unconditional_required = [
        e for e in required if not e.applies_if_medication_given and not e.applies_if_procedure_performed
    ]
    assert len(unconditional_required) >= 25


def test_valid_sections_and_datatypes():
    valid_sections = {
        "eScene", "eTimes", "eCrew", "ePatient", "eSituation",
        "eHistory", "eVitals", "eMedications", "eProcedures", "eDisposition",
    }
    valid_datatypes = {"string", "number", "coded", "list", "datetime"}
    for element in NEMSIS_ELEMENTS:
        assert element.section in valid_sections
        assert element.datatype in valid_datatypes


def test_deliberately_unpopulated_defaults_are_required():
    for element_id in ("eScene.11", "eCrew.01", "eDisposition.24"):
        element = get_element(element_id)
        assert element is not None
        assert element.required is True


def test_get_element_returns_none_for_unknown_id():
    assert get_element("eNotReal.99") is None


def test_medication_and_procedure_elements_are_conditional():
    med_elements = [e for e in NEMSIS_ELEMENTS if e.section == "eMedications" and e.required]
    assert all(e.applies_if_medication_given for e in med_elements)

    proc_elements = [e for e in NEMSIS_ELEMENTS if e.section == "eProcedures" and e.required]
    assert all(e.applies_if_procedure_performed for e in proc_elements)
