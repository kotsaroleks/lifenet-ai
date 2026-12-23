from app.classifier import get_classifier
from app.config import settings
from app.nsl_kdd_data import FEATURE_COLUMNS, load_dataframe


def test_classifier_loads_and_exposes_real_meta():
    clf = get_classifier()
    assert 0.0 <= clf.meta["accuracy"] <= 1.0
    assert clf.meta["test_rows"] > 0


def test_score_returns_value_in_unit_interval():
    clf = get_classifier()
    df = load_dataframe(settings.nsl_kdd_train_path)
    row = df.iloc[0][FEATURE_COLUMNS].to_dict()
    score = clf.score(row)
    assert 0.0 <= score <= 1.0


def test_known_attack_rows_score_higher_on_average_than_known_normal_rows():
    clf = get_classifier()
    df = load_dataframe(settings.nsl_kdd_train_path)

    normal_rows = df[df["label"] == "normal"].head(50)
    attack_rows = df[df["label"] == "neptune"].head(50)

    normal_scores = [clf.score(row[FEATURE_COLUMNS].to_dict()) for _, row in normal_rows.iterrows()]
    attack_scores = [clf.score(row[FEATURE_COLUMNS].to_dict()) for _, row in attack_rows.iterrows()]

    assert (sum(attack_scores) / len(attack_scores)) > (sum(normal_scores) / len(normal_scores))
