from app.pcr_generator import CompletenessInfo, generate_closed_pcr


def test_call_id_uses_synthetic_prefix():
    call_id, _, _ = generate_closed_pcr(seed="test-seed-1")
    assert call_id.startswith("bill_synth_")
    assert not call_id.startswith("call_")


def test_deterministic_for_given_seed():
    result_a = generate_closed_pcr(seed="fixed-seed")
    result_b = generate_closed_pcr(seed="fixed-seed")
    assert result_a == result_b


def test_unseeded_calls_vary():
    call_ids = {generate_closed_pcr(seed=None)[0] for _ in range(20)}
    assert len(call_ids) > 1


def test_completeness_shape_matches_agent02_convention():
    _, _, completeness = generate_closed_pcr(seed="shape-check")
    assert isinstance(completeness, CompletenessInfo)
    assert completeness.required_total > 0
    assert completeness.populated <= completeness.required_total
    assert isinstance(completeness.missing, list)


def test_across_many_seeds_all_archetypes_appear():
    seen_ecg = seen_no_ecg = seen_emergent = seen_nonemergent = seen_multi_med = False
    for i in range(200):
        _, elements, _ = generate_closed_pcr(seed=f"seed-{i}")
        if elements.get("eProcedures.03") == "12-Lead ECG Acquisition":
            seen_ecg = True
        else:
            seen_no_ecg = True
        if elements.get("eDisposition.18") == "Emergent (Lights and Siren)":
            seen_emergent = True
        else:
            seen_nonemergent = True
        if elements.get("eMedications.99", 0) and elements["eMedications.99"] >= 2:
            seen_multi_med = True
    assert seen_ecg and seen_no_ecg
    assert seen_emergent and seen_nonemergent
    assert seen_multi_med


def test_sct_archetype_sets_invented_indicator_when_present():
    found_sct = False
    for i in range(200):
        _, elements, _ = generate_closed_pcr(seed=f"sct-seed-{i}")
        if elements.get("eResponse.99"):
            found_sct = True
            assert elements["eMedications.99"] >= 2
            assert elements["eProcedures.03"] == "12-Lead ECG Acquisition"
    assert found_sct
