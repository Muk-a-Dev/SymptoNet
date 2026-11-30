"""
MediLens AI — Feature Importance & Error Analysis Engine
Performs permutation importance, tree-based importance, and deep misclassification analysis.
Author: MediLens AI Research Team
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.inspection import permutation_importance
from sklearn.metrics import confusion_matrix

RANDOM_SEED = 42


def analyze_track(track_name: str, project_root: Path):
    print(f"\n=======================================================")
    print(f"Running Feature & Error Analysis for {track_name.upper()}")
    print(f"=======================================================")

    dataset_path = project_root / "data" / "ground_truth" / "communicable_disease_dataset.csv"
    dict_path = project_root / "data" / "feature_dictionary.json"
    comp_path = project_root / "reports" / "metrics" / f"{track_name}_comparison.json"

    with open(dict_path, "r", encoding="utf-8") as f:
        feature_dict = json.load(f)

    with open(comp_path, "r", encoding="utf-8") as f:
        track_comp = json.load(f)

    features = feature_dict[f"{track_name}_features"]
    selected_model_id = track_comp["selected_model_id"]
    model_path = project_root / "models" / track_name / f"{selected_model_id}.joblib"
    rf_model_path = project_root / "models" / track_name / "random_forest.joblib"
    lr_model_path = project_root / "models" / track_name / "logistic_regression.joblib"

    model = joblib.load(model_path)
    rf_model = joblib.load(rf_model_path) if rf_model_path.exists() else None
    lr_model = joblib.load(lr_model_path) if lr_model_path.exists() else None

    df = pd.read_csv(dataset_path)
    X = df[features]
    y = df["disease_pattern"]
    classes = sorted(y.unique().tolist())

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    # 1. Permutation Importance on held-out test data
    print(f"---> Calculating Permutation Importance for {selected_model_id}...")
    perm_res = permutation_importance(
        model, X_test, y_test, n_repeats=5, random_state=RANDOM_SEED, scoring="f1_macro", n_jobs=-1
    )

    perm_importances = []
    for i, col in enumerate(features):
        perm_importances.append({
            "feature": col,
            "group": feature_dict["features"][col]["group"],
            "unit": feature_dict["features"][col]["unit"],
            "description": feature_dict["features"][col]["description"],
            "importance_mean": round(float(perm_res.importances_mean[i]), 5),
            "importance_std": round(float(perm_res.importances_std[i]), 5),
        })

    perm_importances = sorted(perm_importances, key=lambda x: x["importance_mean"], reverse=True)

    # 2. Tree-based MDI importance from Random Forest
    tree_importances = []
    if rf_model is not None:
        classifier = rf_model.named_steps["classifier"]
        if hasattr(classifier, "feature_importances_"):
            for i, col in enumerate(features):
                tree_importances.append({
                    "feature": col,
                    "group": feature_dict["features"][col]["group"],
                    "importance": round(float(classifier.feature_importances_[i]), 5),
                })
            tree_importances = sorted(tree_importances, key=lambda x: x["importance"], reverse=True)

    # 3. Logistic Regression Coefficients
    lr_coefficients = {}
    if lr_model is not None:
        lr_clf = lr_model.named_steps["classifier"]
        if hasattr(lr_clf, "coef_"):
            for c_idx, cls_name in enumerate(classes):
                coefs = lr_clf.coef_[c_idx]
                top_idx = np.argsort(np.abs(coefs))[::-1][:10]
                lr_coefficients[cls_name] = [
                    {"feature": features[idx], "coefficient": round(float(coefs[idx]), 4)}
                    for idx in top_idx
                ]

    feat_analysis_out = {
        "track": track_name,
        "selected_model_id": selected_model_id,
        "selected_model_name": track_comp["selected_model_name"],
        "top_10_features": perm_importances[:10],
        "top_20_features": perm_importances[:20],
        "all_permutation_importances": perm_importances,
        "tree_based_importances": tree_importances[:20],
        "logistic_regression_top_coefficients": lr_coefficients,
        "methodological_caveats": (
            "Feature importance in this platform indicates association within the simulated data distributions, "
            "not biological causation or clinical necessity. High importance should never be interpreted as clinical "
            "proof that an isolated symptom proves or causes an infection."
        )
    }

    eval_dir = project_root / "reports" / "evaluation"
    eval_dir.mkdir(parents=True, exist_ok=True)
    with open(eval_dir / f"feature_importance_{track_name}.json", "w", encoding="utf-8") as f:
        json.dump(feat_analysis_out, f, indent=2)
    print(f"[OK] Saved feature importance report to reports/evaluation/feature_importance_{track_name}.json")

    # 4. Error Analysis
    print(f"---> Performing In-Depth Error Analysis for {selected_model_id}...")
    y_pred = model.predict(X_test)
    y_test_arr = np.array(y_test)
    misclassified_mask = (y_test_arr != y_pred)

    total_test = len(y_test)
    total_errors = int(np.sum(misclassified_mask))
    error_rate = round(float(total_errors / total_test), 4)

    has_proba = hasattr(model, "predict_proba")
    y_proba = model.predict_proba(X_test) if has_proba else None

    misclassified_examples = []
    mis_indices = np.where(misclassified_mask)[0]

    for idx in mis_indices[:60]:  # Save up to 60 misclassified synthetic examples
        sample_row = X_test.iloc[idx].to_dict()
        pred_label = y_pred[idx]
        actual_label = y_test_arr[idx]

        proba_dist = {}
        if y_proba is not None:
            proba_dist = {classes[i]: round(float(y_proba[idx][i]), 4) for i in range(len(classes))}

        misclassified_examples.append({
            "test_index": int(idx),
            "actual_pattern": actual_label,
            "predicted_pattern": pred_label,
            "confidence": round(float(np.max(y_proba[idx])), 4) if y_proba is not None else None,
            "probability_distribution": proba_dist,
            "salient_features": {
                k: sample_row[k] for k in [
                    "temperature_c", "fever_duration_days", "cough_duration_days",
                    "wbc_count", "platelet_count", "hemoglobin_g_dl", "crp_mg_l",
                    "alt_u_l", "bilirubin_mg_dl"
                ] if k in sample_row
            }
        })

    # Per-class error rates & frequent confusion pairs
    cm = confusion_matrix(y_test, y_pred, labels=classes)
    per_class_errors = {}
    frequent_confusions = []

    for i, cls_name in enumerate(classes):
        row_sum = np.sum(cm[i, :])
        correct = cm[i, i]
        cls_errs = int(row_sum - correct)
        per_class_errors[cls_name] = {
            "total_samples": int(row_sum),
            "misclassified_count": cls_errs,
            "error_rate": round(float(cls_errs / row_sum), 4) if row_sum > 0 else 0.0,
        }

        for j, pred_cls in enumerate(classes):
            if i != j and cm[i, j] > 0:
                frequent_confusions.append({
                    "actual": cls_name,
                    "predicted": pred_cls,
                    "count": int(cm[i, j]),
                    "description": f"Simulated {cls_name} cases confused as {pred_cls}"
                })

    frequent_confusions = sorted(frequent_confusions, key=lambda x: x["count"], reverse=True)

    error_analysis_out = {
        "track": track_name,
        "selected_model": selected_model_id,
        "total_test_samples": total_test,
        "total_errors": total_errors,
        "overall_error_rate": error_rate,
        "per_class_errors": per_class_errors,
        "frequent_confusions": frequent_confusions[:15],
        "misclassified_samples": misclassified_examples,
        "disclaimer": (
            "All analyzed errors represent synthetic test records from the educational benchmark. "
            "These metrics measure statistical boundary overlaps in simulated data, not clinical diagnostic mistakes."
        )
    }

    with open(eval_dir / f"error_analysis_{track_name}.json", "w", encoding="utf-8") as f:
        json.dump(error_analysis_out, f, indent=2)
    print(f"[OK] Saved error analysis to reports/evaluation/error_analysis_{track_name}.json")


def main():
    project_root = Path(__file__).resolve().parent.parent
    analyze_track("track_a", project_root)
    analyze_track("track_b", project_root)
    print("\n[ALL DONE] Feature importance and error analysis complete.")


if __name__ == "__main__":
    main()
