from app.patient_fixtures import PATIENT_FIXTURES, all_patient_refs, get_fixture


def test_at_least_ten_fixtures():
    assert len(PATIENT_FIXTURES) >= 10


def test_get_fixture_known_ref():
    fixture = get_fixture("synthea_pt_009142")
    assert fixture is not None
    assert fixture.age == 62
    assert fixture.sex == "female"


def test_get_fixture_unknown_ref_returns_none():
    assert get_fixture("synthea_pt_doesnotexist") is None


def test_all_fixtures_have_required_fields():
    for ref, fixture in PATIENT_FIXTURES.items():
        assert fixture.patient_ref == ref
        assert fixture.age > 0
        assert fixture.sex in ("male", "female")
        assert len(fixture.past_medical_history) >= 1
        assert len(fixture.allergies) >= 1


def test_all_patient_refs_matches_dict_keys():
    assert set(all_patient_refs()) == set(PATIENT_FIXTURES.keys())
