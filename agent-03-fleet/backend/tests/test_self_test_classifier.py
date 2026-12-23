from app.self_test_classifier import SelfTestClassifier
from app.config import settings


def test_classifier_loads_full_ai4i_dataset():
    clf = SelfTestClassifier(settings.ai4i_csv)
    assert clf.row_count == 10_000


def test_classifier_holdout_auc_is_non_degenerate():
    clf = SelfTestClassifier(settings.ai4i_csv)
    auc = clf.evaluate_holdout_auc()
    assert auc > 0.8


def test_evaluate_row_returns_sane_result():
    clf = SelfTestClassifier(settings.ai4i_csv)
    result = clf.evaluate_row(0)
    assert 0.0 <= result.risk_score <= 1.0
    assert result.result in ("PASS", "FAIL")
    assert isinstance(result.flags, list)


def test_evaluate_row_wraps_around_dataset_length():
    clf = SelfTestClassifier(settings.ai4i_csv)
    result_a = clf.evaluate_row(5)
    result_b = clf.evaluate_row(5 + clf.row_count)
    assert result_a.risk_score == result_b.risk_score


def test_known_failure_rows_score_higher_on_average():
    clf = SelfTestClassifier(settings.ai4i_csv)
    failure_indices = clf._df.index[clf._df["Machine failure"] == 1][:50]
    normal_indices = clf._df.index[clf._df["Machine failure"] == 0][:50]

    failure_scores = [clf.evaluate_row(i).risk_score for i in failure_indices]
    normal_scores = [clf.evaluate_row(i).risk_score for i in normal_indices]

    assert (sum(failure_scores) / len(failure_scores)) > (sum(normal_scores) / len(normal_scores))
