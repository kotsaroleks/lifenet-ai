from app.nsl_kdd_data import (
    ALL_COLUMNS,
    CATEGORICAL_COLUMNS,
    FEATURE_COLUMNS,
    LABEL_TO_CATEGORY,
    category_of,
)


def test_feature_columns_count_is_41():
    assert len(FEATURE_COLUMNS) == 41


def test_all_columns_appends_label_and_difficulty():
    assert ALL_COLUMNS == FEATURE_COLUMNS + ["label", "difficulty"]


def test_categorical_columns_are_the_three_real_ones():
    assert CATEGORICAL_COLUMNS == ["protocol_type", "service", "flag"]


def test_category_of_normal():
    assert category_of("normal") == "normal"


def test_category_of_known_dos_label():
    assert category_of("neptune") == "dos"


def test_category_of_known_probe_label():
    assert category_of("portsweep") == "probe"


def test_category_of_known_r2l_label():
    assert category_of("guess_passwd") == "r2l"


def test_category_of_known_u2r_label():
    assert category_of("buffer_overflow") == "u2r"


def test_category_of_unknown_attack_label_falls_back_to_r2l_not_normal():
    assert category_of("some_never_before_seen_attack") == "r2l"


def test_label_to_category_covers_all_four_categories():
    categories = set(LABEL_TO_CATEGORY.values())
    assert categories == {"normal", "dos", "probe", "r2l", "u2r"}
