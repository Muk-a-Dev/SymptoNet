"""
MediLens AI — Model Training and Multi-Model Comparison Pipeline
Trains and rigorously benchmarks 6 machine-learning models across Track A and Track B.
Author: MediLens AI Research Team
"""

import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_recall_fscore_support,
    roc_auc_score,
    log_loss,
    confusion_matrix,
    classification_report
)

RANDOM_SEED = 42

MODELS = {
    "dummy": {
        "name": "Dummy Baseline",
        "factory": lambda: DummyClassifier(strategy="stratified", random_state=RANDOM_SEED),
        "requires_scaling": False,
        "supports_proba": True,
    },
    "logistic_regression": {
        "name": "Logistic Regression",
        "factory": lambda: LogisticRegression(max_iter=1500, C=1.0, random_state=RANDOM_SEED, solver="lbfgs"),
        "requires_scaling": True,
        "supports_proba": True,
    },
    "decision_tree": {
        "name": "Decision Tree",
        "factory": lambda: DecisionTreeClassifier(max_depth=12, min_samples_leaf=4, random_state=RANDOM_SEED),
        "requires_scaling": False,
        "supports_proba": True,
    },
    "random_forest": {
        "name": "Random Forest",
        "factory": lambda: RandomForestClassifier(n_estimators=120, max_depth=14, min_samples_split=4, random_state=RANDOM_SEED, n_jobs=-1),
        "requires_scaling": False,
        "supports_proba": True,
    },
    "extra_trees": {
        "name": "Extra Trees",
        "factory": lambda: ExtraTreesClassifier(n_estimators=120, max_depth=14, min_samples_split=4, random_state=RANDOM_SEED, n_jobs=-1),
        "requires_scaling": False,
        "supports_proba": True,
    },
    "hist_gradient_boosting": {
        "name": "Hist Gradient Boosting",
        "factory": lambda: HistGradientBoostingClassifier(max_iter=120, max_depth=8, learning_rate=0.08, random_state=RANDOM_SEED),
        "requires_scaling": False,
        "supports_proba": True,
    },
}


def build_pipeline(model_config):
    estimator = model_config["factory"]()
    if model_config["requires_scaling"]:
        return Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", estimator)
        ])
    return Pipeline([
        ("classifier", estimator)
    ])


def train_and_evaluate_track(track_name: str, features: list, df: pd.DataFrame, project_root: Path):
    print(f"\n=======================================================")
    print(f"Beginning Training & Evaluation for {track_name.upper()}")
    print(f"Number of features: {len(features)}")
    print(f"=======================================================")

    X = df[features]
    y = df["disease_pattern"]
    classes = sorted(y.unique().tolist())
    class_to_idx = {c: i for i, c in enumerate(classes)}

    # Stratified 80/20 split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    models_dir = project_root / "models" / track_name
    models_dir.mkdir(parents=True, exist_ok=True)

    results = []
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)

    for model_id, config in MODELS.items():
        print(f"\n---> Training {config['name']} ({model_id})...")
        pipeline = build_pipeline(config)

        # 5-fold CV on training set
        t0_cv = time.time()
        cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1)
        cv_mean = float(np.mean(cv_scores))
        cv_std = float(np.std(cv_scores))

        # Train on full training split
        t0_train = time.time()
        pipeline.fit(X_train, y_train)
        training_time_sec = round(time.time() - t0_train, 4)

        # Inference Latency benchmark (measure on 200 samples)
        sample_subset = X_test.iloc[:200]
        t0_inf = time.time()
        _ = pipeline.predict(sample_subset)
        inference_latency_ms = round(((time.time() - t0_inf) / 200) * 1000, 4)

        # Test Set Predictions
        y_pred = pipeline.predict(X_test)
        has_proba = config["supports_proba"] and hasattr(pipeline, "predict_proba")
        
        y_proba = None
        roc_auc = None
        log_loss_val = None
        
        if has_proba:
            try:
                y_proba = pipeline.predict_proba(X_test)
                roc_auc = round(float(roc_auc_score(y_test, y_proba, multi_class="ovr", average="macro")), 4)
                log_loss_val = round(float(log_loss(y_test, y_proba)), 4)
            except Exception as e:
                print(f"Warning: ROC-AUC / Log-Loss calculation warning: {e}")

        # Metrics computation
        acc = round(float(accuracy_score(y_test, y_pred)), 4)
        bal_acc = round(float(balanced_accuracy_score(y_test, y_pred)), 4)

        p_macro, r_macro, f1_macro, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
        p_weighted, r_weighted, f1_weighted, _ = precision_recall_fscore_support(y_test, y_pred, average="weighted", zero_division=0)

        # Per-class metrics
        p_class, r_class, f1_class, sup_class = precision_recall_fscore_support(y_test, y_pred, labels=classes, zero_division=0)
        per_class_metrics = {}
        for idx, cls_name in enumerate(classes):
            per_class_metrics[cls_name] = {
                "precision": round(float(p_class[idx]), 4),
                "recall": round(float(r_class[idx]), 4),
                "f1": round(float(f1_class[idx]), 4),
                "support": int(sup_class[idx]),
            }

        # Confusion Matrix
        cm = confusion_matrix(y_test, y_pred, labels=classes).tolist()

        # Save model artifact
        model_path = models_dir / f"{model_id}.joblib"
        joblib.dump(pipeline, model_path)

        res_dict = {
            "model_id": model_id,
            "model_name": config["name"],
            "track": track_name,
            "accuracy": acc,
            "balanced_accuracy": bal_acc,
            "macro_precision": round(float(p_macro), 4),
            "weighted_precision": round(float(p_weighted), 4),
            "macro_recall": round(float(r_macro), 4),
            "weighted_recall": round(float(r_weighted), 4),
            "macro_f1": round(float(f1_macro), 4),
            "weighted_f1": round(float(f1_weighted), 4),
            "roc_auc_macro_ovr": roc_auc,
            "log_loss": log_loss_val,
            "cv_f1_macro_mean": round(cv_mean, 4),
            "cv_f1_macro_std": round(cv_std, 4),
            "training_time_sec": training_time_sec,
            "inference_latency_ms": inference_latency_ms,
            "per_class_metrics": per_class_metrics,
            "confusion_matrix": cm,
            "classes": classes,
            "artifact_file": f"models/{track_name}/{model_id}.joblib",
        }
        results.append(res_dict)
        print(f"    Test Accuracy: {acc:.4f} | Macro-F1: {f1_macro:.4f} | CV Macro-F1: {cv_mean:.4f} ± {cv_std:.4f}")

    # Mark the best model based on CV Macro-F1
    best_idx = int(np.argmax([r["cv_f1_macro_mean"] for r in results]))
    for i, r in enumerate(results):
        r["is_selected"] = (i == best_idx)

    selected_model = results[best_idx]
    print(f"\n[WINNER] Selected Best Model for {track_name}: {selected_model['model_name']} (CV F1: {selected_model['cv_f1_macro_mean']})")

    # Save track comparison report
    report_path = project_root / "reports" / "metrics" / f"{track_name}_comparison.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump({
            "track": track_name,
            "feature_count": len(features),
            "features": features,
            "test_sample_count": len(y_test),
            "selected_model_id": selected_model["model_id"],
            "selected_model_name": selected_model["model_name"],
            "models": results
        }, f, indent=2)
    print(f"[OK] Saved comparison report to {report_path}")

    return results, selected_model, X_test, y_test


def main():
    project_root = Path(__file__).resolve().parent.parent
    dataset_path = project_root / "data" / "ground_truth" / "communicable_disease_dataset.csv"
    dict_path = project_root / "data" / "feature_dictionary.json"

    with open(dict_path, "r", encoding="utf-8") as f:
        feature_dict = json.load(f)

    df = pd.read_csv(dataset_path)
    track_a_features = feature_dict["track_a_features"]
    track_b_features = feature_dict["track_b_features"]

    # Train Track A
    results_a, best_a, X_test_a, y_test_a = train_and_evaluate_track("track_a", track_a_features, df, project_root)

    # Train Track B
    results_b, best_b, X_test_b, y_test_b = train_and_evaluate_track("track_b", track_b_features, df, project_root)

    # Experiment comparison (Track A vs Track B side-by-side)
    comparison = {
        "experiment_title": "MediLens AI Track A (Symptom/Lab) vs Track B (With Diagnostic Tests)",
        "track_a_summary": {
            "feature_count": len(track_a_features),
            "description": "General demographic, exposure, symptom, vitals, CBC, and biochemistry features without disease-specific test shortcuts.",
            "selected_model": best_a["model_name"],
            "test_accuracy": best_a["accuracy"],
            "macro_f1": best_a["macro_f1"],
            "roc_auc": best_a["roc_auc_macro_ovr"],
        },
        "track_b_summary": {
            "feature_count": len(track_b_features),
            "description": "General features plus 7 simulated disease-specific rapid antigen / PCR / serological diagnostic tests (-1/0/1 encoded).",
            "selected_model": best_b["model_name"],
            "test_accuracy": best_b["accuracy"],
            "macro_f1": best_b["macro_f1"],
            "roc_auc": best_b["roc_auc_macro_ovr"],
        },
        "performance_delta": {
            "accuracy_gain": round(best_b["accuracy"] - best_a["accuracy"], 4),
            "macro_f1_gain": round(best_b["macro_f1"] - best_a["macro_f1"], 4),
            "roc_auc_gain": round((best_b["roc_auc_macro_ovr"] or 0) - (best_a["roc_auc_macro_ovr"] or 0), 4),
        },
        "leakage_and_shortcut_analysis": (
            "Track B demonstrates a substantial lift across all non-trivial classifiers because synthetic diagnostic-test "
            "fields (e.g., Dengue NS1, Malaria RDT, COVID PCR) function as direct surrogate indicators of the target label. "
            "While clinically tests are intended to confirm disease, in synthetic benchmarks including them alongside general "
            "symptoms creates target leakage if the goal is to evaluate symptom-based early triaging. Track A provides "
            "the genuine scientific baseline for learning infectious disease patterns from clinical presentations."
        ),
        "per_model_comparison": []
    }

    models_a_dict = {m["model_id"]: m for m in results_a}
    for mb in results_b:
        m_id = mb["model_id"]
        ma = models_a_dict.get(m_id, {})
        comparison["per_model_comparison"].append({
            "model_id": m_id,
            "model_name": mb["model_name"],
            "track_a_accuracy": ma.get("accuracy"),
            "track_b_accuracy": mb.get("accuracy"),
            "track_a_macro_f1": ma.get("macro_f1"),
            "track_b_macro_f1": mb.get("macro_f1"),
            "macro_f1_gain": round(mb.get("macro_f1", 0) - ma.get("macro_f1", 0), 4),
            "track_a_roc_auc": ma.get("roc_auc_macro_ovr"),
            "track_b_roc_auc": mb.get("roc_auc_macro_ovr"),
        })

    exp_comp_path = project_root / "reports" / "metrics" / "experiment_comparison.json"
    with open(exp_comp_path, "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2)
    print(f"\n[OK] Saved cross-experiment comparison to {exp_comp_path}")

    # Save comprehensive Model Metadata
    metadata = {
        "dataset_name": "MediLens AI Synthetic Communicable Disease Dataset",
        "dataset_version": "1.0.0-synthetic",
        "dataset_generation_seed": RANDOM_SEED,
        "classes": sorted(df["disease_pattern"].unique().tolist()),
        "target_column": "disease_pattern",
        "total_records": len(df),
        "train_records": int(len(df) * 0.8),
        "test_records": int(len(df) * 0.2),
        "train_test_split": "80/20 Stratified",
        "cross_validation": "5-Fold Stratified K-Fold on Training Set",
        "model_selection_criterion": "Cross-Validation Macro-F1 Mean",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "tracks": {
            "track_a": {
                "selected_model": best_a["model_id"],
                "selected_model_name": best_a["model_name"],
                "cv_macro_f1": best_a["cv_f1_macro_mean"],
                "test_macro_f1": best_a["macro_f1"],
                "test_accuracy": best_a["accuracy"],
                "feature_count": len(track_a_features),
                "features": track_a_features,
            },
            "track_b": {
                "selected_model": best_b["model_id"],
                "selected_model_name": best_b["model_name"],
                "cv_macro_f1": best_b["cv_f1_macro_mean"],
                "test_macro_f1": best_b["macro_f1"],
                "test_accuracy": best_b["accuracy"],
                "feature_count": len(track_b_features),
                "features": track_b_features,
            }
        }
    }
    meta_path = project_root / "reports" / "model_metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"[OK] Saved model metadata to {meta_path}")


if __name__ == "__main__":
    main()
