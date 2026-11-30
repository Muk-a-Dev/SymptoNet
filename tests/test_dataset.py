"""
Unit & Integration Tests for MediLens AI Synthetic Dataset Quality
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def dataset_df():
    csv_path = PROJECT_ROOT / "data" / "ground_truth" / "communicable_disease_dataset.csv"
    assert csv_path.exists(), f"Dataset CSV does not exist at {csv_path}"
    return pd.read_csv(csv_path)


@pytest.fixture(scope="module")
def feature_dict():
    dict_path = PROJECT_ROOT / "data" / "feature_dictionary.json"
    assert dict_path.exists(), f"Feature dictionary does not exist at {dict_path}"
    with open(dict_path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_dataset_size_and_classes(dataset_df):
    assert len(dataset_df) >= 5600, f"Expected at least 5600 rows, got {len(dataset_df)}"
    classes = dataset_df["disease_pattern"].unique().tolist()
    assert len(classes) == 7, f"Expected 7 classes, got {len(classes)}"
    expected_classes = [
        "COVID-19", "Dengue", "Hepatitis B", "Malaria",
        "No Target Pattern Detected", "Tuberculosis", "Typhoid Fever"
    ]
    assert sorted(classes) == sorted(expected_classes)


def test_balanced_distribution(dataset_df):
    counts = dataset_df["disease_pattern"].value_counts()
    for cls, count in counts.items():
        assert count == 800, f"Class {cls} count is {count}, expected 800"


def test_no_missing_or_infinite_values(dataset_df):
    assert dataset_df.isnull().sum().sum() == 0, "Dataset contains unexpected null values"
    numeric_cols = dataset_df.select_dtypes(include=[np.number]).columns
    assert np.all(np.isfinite(dataset_df[numeric_cols])), "Dataset contains infinite values"


def test_no_duplicate_records(dataset_df):
    assert dataset_df.duplicated().sum() == 0, "Dataset contains duplicate records"


def test_feature_ranges_match_metadata(dataset_df, feature_dict):
    features_meta = feature_dict["features"]
    assert len(features_meta) == 40, f"Expected 40 features in metadata, got {len(features_meta)}"

    for feat, meta in features_meta.items():
        assert feat in dataset_df.columns, f"Feature {feat} missing from dataset CSV"
        col = dataset_df[feat]
        min_val = float(col.min())
        max_val = float(col.max())
        assert min_val >= meta["min"] - 1e-4, f"Feature {feat} min {min_val} below lower bound {meta['min']}"
        assert max_val <= meta["max"] + 1e-4, f"Feature {feat} max {max_val} above upper bound {meta['max']}"
