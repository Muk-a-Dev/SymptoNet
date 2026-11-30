"""
Unit & Integration Tests for MediLens AI Trained Models
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def artifacts():
    track_a_comp = PROJECT_ROOT / "reports" / "metrics" / "track_a_comparison.json"
    track_b_comp = PROJECT_ROOT / "reports" / "metrics" / "track_b_comparison.json"
    assert track_a_comp.exists()
    assert track_b_comp.exists()

    with open(track_a_comp, "r", encoding="utf-8") as f:
        data_a = json.load(f)
    with open(track_b_comp, "r", encoding="utf-8") as f:
        data_b = json.load(f)
    return {"track_a": data_a, "track_b": data_b}


def test_six_models_trained_per_track(artifacts):
    for track in ["track_a", "track_b"]:
        models = artifacts[track]["models"]
        assert len(models) == 6, f"Expected 6 models in {track}, found {len(models)}"
        model_ids = {m["model_id"] for m in models}
        expected_ids = {"dummy", "logistic_regression", "decision_tree", "random_forest", "extra_trees", "hist_gradient_boosting"}
        assert model_ids == expected_ids


def test_model_joblib_loading_and_inference(artifacts):
    dataset_path = PROJECT_ROOT / "data" / "ground_truth" / "communicable_disease_dataset.csv"
    df = pd.read_csv(dataset_path)

    for track in ["track_a", "track_b"]:
        selected_id = artifacts[track]["selected_model_id"]
        features = artifacts[track]["features"]
        model_path = PROJECT_ROOT / "models" / track / f"{selected_id}.joblib"
        assert model_path.exists(), f"Model artifact missing at {model_path}"

        pipeline = joblib.load(model_path)
        sample = df[features].iloc[:5]
        preds = pipeline.predict(sample)
        assert len(preds) == 5

        if hasattr(pipeline, "predict_proba"):
            probs = pipeline.predict_proba(sample)
            assert probs.shape == (5, 7)
            # Sum of probabilities should be ~1
            for row in probs:
                assert np.isclose(np.sum(row), 1.0, atol=1e-3)


def test_experiment_comparison_artifact():
    comp_file = PROJECT_ROOT / "reports" / "metrics" / "experiment_comparison.json"
    assert comp_file.exists()
    with open(comp_file, "r", encoding="utf-8") as f:
        comp = json.load(f)
    assert "track_a_summary" in comp
    assert "track_b_summary" in comp
    assert "per_model_comparison" in comp
    assert len(comp["per_model_comparison"]) == 6
