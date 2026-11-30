"""
MediLens AI — Hyperparameter Tuning Pipeline
Uses RandomizedSearchCV/GridSearchCV with 5-fold CV and Macro-F1 scoring to optimize classifiers.
Author: MediLens AI Research Team
"""

import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split, RandomizedSearchCV, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

RANDOM_SEED = 42

TUNING_SPACES = {
    "logistic_regression": {
        "pipeline": lambda: Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1500, random_state=RANDOM_SEED))
        ]),
        "param_distributions": {
            "classifier__C": [0.01, 0.1, 1.0, 5.0, 10.0],
            "classifier__solver": ["lbfgs", "saga"]
        },
        "n_iter": 6
    },
    "random_forest": {
        "pipeline": lambda: Pipeline([
            ("classifier", RandomForestClassifier(random_state=RANDOM_SEED, n_jobs=-1))
        ]),
        "param_distributions": {
            "classifier__n_estimators": [80, 120, 160],
            "classifier__max_depth": [10, 14, 18, None],
            "classifier__min_samples_split": [2, 4, 8],
            "classifier__min_samples_leaf": [1, 2, 4]
        },
        "n_iter": 8
    },
    "extra_trees": {
        "pipeline": lambda: Pipeline([
            ("classifier", ExtraTreesClassifier(random_state=RANDOM_SEED, n_jobs=-1))
        ]),
        "param_distributions": {
            "classifier__n_estimators": [80, 120, 160],
            "classifier__max_depth": [10, 14, 18, None],
            "classifier__min_samples_split": [2, 4, 8],
            "classifier__min_samples_leaf": [1, 2, 4]
        },
        "n_iter": 8
    },
    "hist_gradient_boosting": {
        "pipeline": lambda: Pipeline([
            ("classifier", HistGradientBoostingClassifier(random_state=RANDOM_SEED))
        ]),
        "param_distributions": {
            "classifier__max_iter": [80, 120, 160],
            "classifier__learning_rate": [0.04, 0.08, 0.15],
            "classifier__max_depth": [6, 8, 12],
            "classifier__min_samples_leaf": [10, 20, 40]
        },
        "n_iter": 8
    }
}


def tune_pipeline(track="track_a"):
    project_root = Path(__file__).resolve().parent.parent
    dataset_path = project_root / "data" / "ground_truth" / "communicable_disease_dataset.csv"
    dict_path = project_root / "data" / "feature_dictionary.json"

    with open(dict_path, "r", encoding="utf-8") as f:
        feature_dict = json.load(f)

    df = pd.read_csv(dataset_path)
    features = feature_dict[f"{track}_features"]
    X = df[features]
    y = df["disease_pattern"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    tuning_results = []

    print(f"\n=======================================================")
    print(f"Hyperparameter Tuning on {track.upper()}")
    print(f"=======================================================")

    tuned_dir = project_root / "models" / f"{track}_tuned"
    tuned_dir.mkdir(parents=True, exist_ok=True)

    for model_id, space in TUNING_SPACES.items():
        print(f"\n---> Tuning {model_id} (RandomizedSearchCV, 5-Fold CV)...")
        pipe = space["pipeline"]()
        search = RandomizedSearchCV(
            estimator=pipe,
            param_distributions=space["param_distributions"],
            n_iter=space["n_iter"],
            cv=cv,
            scoring="f1_macro",
            random_state=RANDOM_SEED,
            n_jobs=-1,
            verbose=0
        )

        t0 = time.time()
        search.fit(X_train, y_train)
        tuning_time = round(time.time() - t0, 2)

        best_pipe = search.best_estimator_
        best_params = {k.replace("classifier__", ""): v for k, v in search.best_params_.items()}
        best_cv_f1 = round(float(search.best_score_), 4)

        # Test set evaluation
        y_pred = best_pipe.predict(X_test)
        test_acc = round(float(accuracy_score(y_test, y_pred)), 4)
        _, _, test_macro_f1, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
        test_macro_f1 = round(float(test_macro_f1), 4)

        # Load baseline for comparison
        baseline_file = project_root / "reports" / "metrics" / f"{track}_comparison.json"
        baseline_cv = None
        baseline_test_f1 = None
        if baseline_file.exists():
            with open(baseline_file, "r", encoding="utf-8") as bf:
                base_data = json.load(bf)
                for bm in base_data.get("models", []):
                    if bm["model_id"] == model_id:
                        baseline_cv = bm.get("cv_f1_macro_mean")
                        baseline_test_f1 = bm.get("macro_f1")

        # Save tuned artifact
        joblib.dump(best_pipe, tuned_dir / f"{model_id}_tuned.joblib")

        record = {
            "model_id": model_id,
            "track": track,
            "best_params": best_params,
            "tuned_cv_macro_f1": best_cv_f1,
            "baseline_cv_macro_f1": baseline_cv,
            "cv_delta": round(best_cv_f1 - baseline_cv, 4) if baseline_cv is not None else 0.0,
            "tuned_test_accuracy": test_acc,
            "tuned_test_macro_f1": test_macro_f1,
            "baseline_test_macro_f1": baseline_test_f1,
            "test_f1_delta": round(test_macro_f1 - baseline_test_f1, 4) if baseline_test_f1 is not None else 0.0,
            "tuning_time_sec": tuning_time,
            "artifact": f"models/{track}_tuned/{model_id}_tuned.joblib"
        }
        tuning_results.append(record)
        print(f"    Best Params: {best_params}")
        print(f"    CV Macro-F1: {best_cv_f1} (Baseline: {baseline_cv}) | Test Macro-F1: {test_macro_f1}")

    out_file = project_root / "reports" / "metrics" / f"tuning_comparison_{track}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump({"track": track, "models": tuning_results}, f, indent=2)
    print(f"\n[OK] Tuning complete. Summary saved to {out_file}")


if __name__ == "__main__":
    tune_pipeline("track_a")
