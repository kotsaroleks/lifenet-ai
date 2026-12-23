from app.denial_risk_engine import evaluate_denial_risk
from app.hcpcs_mapper import ExtractedLineItem
from app.pcr_generator import CompletenessInfo

MILEAGE_ITEM = ExtractedLineItem(
    hcpcs_code="A0425",
    description="Ground mileage, per statute mile",
    quantity=8.4,
    source_nemsis_field="synthesized",
    mileage_source="estimated",
)
CLEAN_COMPLETENESS = CompletenessInfo(required_total=10, populated=10, missing=[])


def _transport(hcpcs_code: str, source: str = "") -> ExtractedLineItem:
    return ExtractedLineItem(hcpcs_code=hcpcs_code, description="", quantity=None, source_nemsis_field=source)


def test_completeness_gap_flag_scales_with_missing_count():
    low = evaluate_denial_risk(
        [_transport("A0427"), MILEAGE_ITEM], CompletenessInfo(10, 9, ["eVitals.06"])
    )
    high = evaluate_denial_risk(
        [_transport("A0427"), MILEAGE_ITEM],
        CompletenessInfo(10, 4, ["a", "b", "c", "d", "e", "f"]),
    )
    low_flag = next(f for f in low if f.carc_category.startswith("CARC 16") and "not populated" in f.detail)
    high_flag = next(f for f in high if f.carc_category.startswith("CARC 16") and "not populated" in f.detail)
    assert low_flag.risk == "low"
    assert high_flag.risk == "high"


def test_no_completeness_flag_when_nothing_missing():
    flags = evaluate_denial_risk([_transport("A0429"), MILEAGE_ITEM], CLEAN_COMPLETENESS)
    assert not any("not populated" in f.detail for f in flags)


def test_nonemergency_codes_trigger_physician_cert_and_prior_auth():
    for code in ("A0426", "A0428"):
        flags = evaluate_denial_risk([_transport(code), MILEAGE_ITEM], CLEAN_COMPLETENESS)
        categories = [f.carc_category for f in flags]
        assert any("physician certification" in f.detail for f in flags)
        assert any(c.startswith("CARC 197") for c in categories)


def test_emergency_codes_do_not_trigger_nonemergency_rules():
    for code in ("A0427", "A0429"):
        flags = evaluate_denial_risk([_transport(code, "eProcedures.03 (12-Lead ECG Acquisition)"), MILEAGE_ITEM], CLEAN_COMPLETENESS)
        assert not any("physician certification" in f.detail for f in flags)
        assert not any(f.carc_category.startswith("CARC 197") for f in flags)


def test_als1_emergency_weak_support_fires_without_ecg():
    flags = evaluate_denial_risk(
        [_transport("A0427", "eMedications.03 (medication administered)"), MILEAGE_ITEM], CLEAN_COMPLETENESS
    )
    assert any("supported only by medication" in f.detail for f in flags)


def test_als1_emergency_weak_support_absent_with_ecg():
    flags = evaluate_denial_risk(
        [_transport("A0427", "eProcedures.03 (12-Lead ECG Acquisition)"), MILEAGE_ITEM], CLEAN_COMPLETENESS
    )
    assert not any("supported only by medication" in f.detail for f in flags)


def test_sct_documentation_gap_always_fires_for_a0434():
    flags = evaluate_denial_risk([_transport("A0434"), MILEAGE_ITEM], CLEAN_COMPLETENESS)
    assert any(f.carc_category.startswith("CARC 50") and "critical-care-level" in f.detail for f in flags)
    sct_flag = next(f for f in flags if "critical-care-level" in f.detail)
    assert sct_flag.risk == "high"


def test_mileage_estimate_disclosure_always_fires():
    flags = evaluate_denial_risk([_transport("A0429"), MILEAGE_ITEM], CLEAN_COMPLETENESS)
    assert any(f.carc_category.startswith("CARC 151") for f in flags)


def test_flags_sorted_high_to_low():
    flags = evaluate_denial_risk(
        [_transport("A0434"), MILEAGE_ITEM],
        CompletenessInfo(10, 3, ["a", "b", "c", "d", "e", "f", "g"]),
    )
    risk_order = {"high": 0, "medium": 1, "low": 2}
    ranks = [risk_order[f.risk] for f in flags]
    assert ranks == sorted(ranks)
