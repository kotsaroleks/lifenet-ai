from app.hcpcs_mapper import extract_line_items

CALL_ID = "bill_synth_deadbeef"


def _elements(**overrides) -> dict:
    base = {
        "eDisposition.18": "Non-Emergent (No Lights or Siren)",
        "eProcedures.03": None,
        "eMedications.03": None,
    }
    base.update(overrides)
    return base


def test_bls_nonemergent():
    items = extract_line_items(_elements(), CALL_ID)
    assert items[0].hcpcs_code == "A0428"


def test_bls_emergent():
    items = extract_line_items(_elements(**{"eDisposition.18": "Emergent (Lights and Siren)"}), CALL_ID)
    assert items[0].hcpcs_code == "A0429"


def test_als1_nonemergent_via_ecg():
    items = extract_line_items(_elements(**{"eProcedures.03": "12-Lead ECG Acquisition"}), CALL_ID)
    assert items[0].hcpcs_code == "A0426"
    assert "eProcedures.03" in items[0].source_nemsis_field


def _emergent(**overrides) -> dict:
    return _elements(**{"eDisposition.18": "Emergent (Lights and Siren)", **overrides})


def test_oral_aspirin_alone_is_not_an_als_intervention():
    items = extract_line_items(_emergent(**{"eMedications.03": "Aspirin", "eMedications.04": "PO"}), CALL_ID)
    assert items[0].hcpcs_code == "A0429"


def test_als1_emergent_via_iv_medication():
    items = extract_line_items(_emergent(**{"eMedications.03": "Morphine", "eMedications.04": "IV"}), CALL_ID)
    assert items[0].hcpcs_code == "A0427"
    assert "eMedications.04" in items[0].source_nemsis_field


def test_als2_needs_three_iv_administrations():
    two = _emergent(**{"eMedications.03": "Fentanyl", "eMedications.04": "IV", "eMedications.99": 2})
    assert extract_line_items(two, CALL_ID)[0].hcpcs_code == "A0427"
    three = {**two, "eMedications.99": 3}
    assert extract_line_items(three, CALL_ID)[0].hcpcs_code == "A0433"


def test_three_oral_medications_are_not_als2():
    elements = _emergent(**{"eMedications.03": "Aspirin", "eMedications.04": "PO", "eMedications.99": 3})
    assert extract_line_items(elements, CALL_ID)[0].hcpcs_code == "A0429"


def test_intraosseous_line_is_als2():
    items = extract_line_items(_emergent(**{"eMedications.03": "Epinephrine", "eMedications.04": "IO"}), CALL_ID)
    assert items[0].hcpcs_code == "A0433"


def test_sct_via_invented_indicator_overrides_everything():
    items = extract_line_items(
        _elements(**{"eDisposition.18": "Emergent (Lights and Siren)", "eResponse.99": True, "eMedications.99": 2}),
        CALL_ID,
    )
    assert items[0].hcpcs_code == "A0434"


def test_a0432_is_never_auto_selected():
    # Sweep every plausible input combination -- A0432 must never appear.
    for emergent in ("Emergent (Lights and Siren)", "Non-Emergent (No Lights or Siren)"):
        for ecg in (None, "12-Lead ECG Acquisition"):
            for meds in (None, "Aspirin"):
                for med_count in (None, 2, 3):
                    elements = _elements(**{"eDisposition.18": emergent, "eProcedures.03": ecg, "eMedications.03": meds})
                    if med_count:
                        elements["eMedications.99"] = med_count
                    items = extract_line_items(elements, CALL_ID)
                    assert items[0].hcpcs_code != "A0432"


def test_mileage_line_item_always_present_and_labeled_estimated():
    items = extract_line_items(_elements(), CALL_ID)
    mileage = items[1]
    assert mileage.hcpcs_code == "A0425"
    assert mileage.mileage_source == "estimated"
    assert 3.0 <= mileage.quantity <= 17.9


def test_mileage_deterministic_per_call_id():
    items_a = extract_line_items(_elements(), CALL_ID)
    items_b = extract_line_items(_elements(), CALL_ID)
    assert items_a[1].quantity == items_b[1].quantity


def test_mileage_varies_across_call_ids():
    quantities = {extract_line_items(_elements(), f"bill_synth_{i:08x}")[1].quantity for i in range(20)}
    assert len(quantities) > 1


def test_missing_disposition_defaults_to_nonemergent():
    elements = {"eProcedures.03": None, "eMedications.03": None}  # no eDisposition.18 key at all
    items = extract_line_items(elements, CALL_ID)
    assert items[0].hcpcs_code == "A0428"
