import pytest

from app.fee_schedule import lookup, price

# Real CY2026 CMS Ambulance Fee Schedule rates, Colorado (contractor 04112,
# locality 01, GPCI 1.064), transcribed from the actual downloaded public file.
REAL_RATES = {
    "A0425": 9.33,
    "A0426": 363.90,
    "A0427": 576.18,
    "A0428": 303.25,
    "A0429": 485.21,
    "A0432": 530.69,
    "A0433": 833.95,
    "A0434": 985.58,
}


@pytest.mark.parametrize("hcpcs_code,expected_rate", REAL_RATES.items())
def test_lookup_returns_real_rate(hcpcs_code, expected_rate):
    entry = lookup(hcpcs_code)
    assert entry is not None
    assert entry.allowed_amount_usd == expected_rate
    assert entry.fee_schedule_year == 2026
    assert entry.contractor == "04112"
    assert entry.locality == "01"


def test_lookup_unknown_code_returns_none():
    assert lookup("A9999") is None


def test_lookup_air_ambulance_codes_not_present():
    # Ground-EMS only per this PoC's scope -- air codes are real but excluded.
    for air_code in ("A0430", "A0431", "A0435", "A0436"):
        assert lookup(air_code) is None


def test_price_flat_rate_ignores_quantity():
    priced = price("A0427")
    assert priced is not None
    assert priced.allowed_amount_usd == 576.18
    assert priced.quantity is None


def test_price_per_mile_multiplies_by_quantity():
    priced = price("A0425", quantity=8.4)
    assert priced is not None
    assert priced.allowed_amount_usd == round(9.33 * 8.4, 2)
    assert priced.quantity == 8.4


def test_price_unknown_code_returns_none():
    assert price("A9999", quantity=5) is None
