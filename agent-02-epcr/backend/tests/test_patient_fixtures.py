from app.patient_fixtures import PATIENT_FIXTURES, get_fixture


def test_six_fixtures_present():
    assert len(PATIENT_FIXTURES) == 6


def test_fixture_shape():
    for ref, fixture in PATIENT_FIXTURES.items():
        assert fixture.patient_ref == ref
        assert 0 < fixture.age < 120
        assert fixture.sex in ("male", "female")
        assert isinstance(fixture.past_medical_history, list)
        assert isinstance(fixture.home_medications, list)
        assert isinstance(fixture.allergies, list)
        assert len(fixture.allergies) >= 1


def test_get_fixture_known_and_unknown():
    assert get_fixture("synthea_pt_004821") is not None
    assert get_fixture("does_not_exist") is None
