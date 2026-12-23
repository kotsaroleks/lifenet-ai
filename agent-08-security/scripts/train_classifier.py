"""One-shot local training pipeline -- NOT run at container build time or at
request time. Trains a real RandomForestClassifier on the real, committed
NSL-KDD fixtures, evaluates it against the real held-out KDDTest+ split, and
writes three committed artifacts consumed by the running app:

  backend/app/data/anomaly_classifier.joblib      the fitted sklearn Pipeline
  backend/app/data/anomaly_classifier_meta.json   real held-out metrics (not invented)
  backend/app/data/demo_attack_pool.json           pre-validated high-confidence
                                                    attack rows per category, used
                                                    for demo-reliable attack injection

Re-run this script only if you want to retrain (e.g. after changing the
model's hyperparameters). The running app never retrains -- see README
"Data & methodology" for why (NSL-KDD train is 126K rows with one-hot-expanded
categoricals; refitting on every container restart is both slow and makes
demo behavior non-reproducible across restarts/reviewers' machines).

Run once locally (needs pandas/numpy/scikit-learn/joblib -- already in
backend/pyproject.toml's main dependencies, so a quick way to run this with
the right versions is inside the already-built backend image):

    docker compose run --rm backend python /app/../scripts/train_classifier.py

or simply with a local Python environment that has those four packages
installed, run directly: `python scripts/train_classifier.py`
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.nsl_kdd_data import (  # noqa: E402
    CATEGORICAL_COLUMNS,
    FEATURE_COLUMNS,
    category_of,
    load_dataframe,
)

DATA_DIR = REPO_ROOT / "backend" / "app" / "data"
TRAIN_PATH = DATA_DIR / "KDDTrain+.txt"
TEST_PATH = DATA_DIR / "KDDTest+.txt"
ARTIFACT_PATH = DATA_DIR / "anomaly_classifier.joblib"
META_PATH = DATA_DIR / "anomaly_classifier_meta.json"
DEMO_POOL_PATH = DATA_DIR / "demo_attack_pool.json"

DEMO_POOL_SIZE_PER_CATEGORY = 18
RANDOM_STATE = 42


def build_pipeline() -> Pipeline:
    preprocess = ColumnTransformer(
        transformers=[("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLUMNS)],
        remainder="passthrough",
    )
    clf = RandomForestClassifier(
        n_estimators=200, max_depth=16, min_samples_leaf=2, random_state=RANDOM_STATE
    )
    return Pipeline([("preprocess", preprocess), ("clf", clf)])


def main() -> None:
    print(f"Loading real NSL-KDD data from {TRAIN_PATH} / {TEST_PATH}...")
    train_df = load_dataframe(TRAIN_PATH)
    test_df = load_dataframe(TEST_PATH)

    X_train = train_df[FEATURE_COLUMNS]
    y_train = (train_df["label"] != "normal").astype(int)
    X_test = test_df[FEATURE_COLUMNS]
    y_test = (test_df["label"] != "normal").astype(int)

    print(f"Train: {len(X_train)} rows. Test (held-out): {len(X_test)} rows.")
    print("Fitting RandomForestClassifier on the full real KDDTrain+ set...")
    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    metrics = {
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred), 4),
        "recall": round(recall_score(y_test, y_pred), 4),
        "f1": round(f1_score(y_test, y_pred), 4),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "note": (
            "Real held-out metrics against KDDTest+, which intentionally includes "
            "attack subtypes absent from KDDTrain+ (a known NSL-KDD design feature "
            "testing generalization) -- expect noticeably below train-set self-score, "
            "that's the benchmark working as intended, not a bug."
        ),
    }
    print("Real held-out KDDTest+ metrics:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, ARTIFACT_PATH)
    META_PATH.write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"Wrote {ARTIFACT_PATH} and {META_PATH}")

    print("Building demo_attack_pool.json (model's own high-confidence real attack rows)...")
    pooled = pd.concat([train_df, test_df], ignore_index=True)
    pooled = pooled[pooled["label"] != "normal"].copy()
    pooled["category"] = pooled["label"].map(category_of)

    scores = pipeline.predict_proba(pooled[FEATURE_COLUMNS])[:, 1]
    pooled["predicted_score"] = scores

    demo_pool: dict[str, list[dict]] = {}
    for category in ("dos", "probe", "r2l", "u2r"):
        subset = pooled[pooled["category"] == category].sort_values("predicted_score", ascending=False)
        top = subset.head(DEMO_POOL_SIZE_PER_CATEGORY)
        demo_pool[category] = [
            {
                "label": row["label"],
                "predicted_score": round(float(row["predicted_score"]), 4),
                "features": {col: (row[col].item() if isinstance(row[col], np.generic) else row[col]) for col in FEATURE_COLUMNS},
            }
            for _, row in top.iterrows()
        ]
        print(f"  {category}: {len(demo_pool[category])} rows, top score {demo_pool[category][0]['predicted_score'] if demo_pool[category] else 'n/a'}")

    DEMO_POOL_PATH.write_text(json.dumps(demo_pool, indent=2) + "\n")
    print(f"Wrote {DEMO_POOL_PATH}")


if __name__ == "__main__":
    main()
