"""
Integration & Regression Tests for MediLens AI FastAPI Endpoints
"""

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["app"] == "MediLens AI"
    assert "disclaimer" in data


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["dataset_available"] is True


def test_overview_endpoint():
    res = client.get("/api/overview")
    assert res.status_code == 200
    data = res.json()
    assert data["dataset_records"] >= 5600
    assert data["total_features"] == 40
    assert data["num_classes"] == 7
    assert "track_a" in data["experiment_tracks"]
    assert "track_b" in data["experiment_tracks"]


def test_features_endpoint():
    res = client.get("/api/features")
    assert res.status_code == 200
    feats = res.json()
    assert len(feats) == 40

    res_a = client.get("/api/features?track=track_a")
    assert res_a.status_code == 200
    assert len(res_a.json()) == 33

    res_b = client.get("/api/features?track=track_b")
    assert res_b.status_code == 200
    assert len(res_b.json()) == 40


def test_dataset_quality_endpoint():
    res = client.get("/api/dataset-quality")
    assert res.status_code == 200
    data = res.json()
    assert data["validation_status"] == "PASSED"
    assert data["missing_values"] == 0
    assert data["duplicate_records"] == 0


def test_models_endpoint():
    res = client.get("/api/models?track=track_a")
    assert res.status_code == 200
    data = res.json()
    assert len(data["models"]) == 6

    res_invalid = client.get("/api/models?track=invalid_track")
    assert res_invalid.status_code == 400


def test_evaluation_endpoint():
    res = client.get("/api/evaluation?track=track_a")
    assert res.status_code == 200
    data = res.json()
    assert "model" in data
    assert "confusion_matrix" in data["model"]
    assert "per_class_metrics" in data["model"]


def test_feature_importance_endpoint():
    res = client.get("/api/feature-importance?track=track_a")
    assert res.status_code == 200
    data = res.json()
    assert len(data["top_10_features"]) == 10


def test_error_analysis_endpoint():
    res = client.get("/api/error-analysis?track=track_a")
    assert res.status_code == 200
    data = res.json()
    assert "per_class_errors" in data
    assert "frequent_confusions" in data


def test_experiment_comparison_endpoint():
    res = client.get("/api/experiment-comparison")
    assert res.status_code == 200
    data = res.json()
    assert "track_a_summary" in data
    assert "track_b_summary" in data
    assert "performance_delta" in data


def test_prediction_track_a_valid_dengue_case():
    payload = {
        "track": "track_a",
        "age_years": 28.0,
        "symptom_duration_days": 4.0,
        "fever_duration_days": 3.0,
        "recent_travel_exposure": 1,
        "mosquito_exposure": 1,
        "respiratory_contact_exposure": 0,
        "contaminated_food_water_exposure": 0,
        "night_sweats_present": 0,
        "unintentional_weight_loss_present": 0,
        "temperature_c": 39.5,
        "heart_rate_bpm": 98.0,
        "oxygen_saturation_percent": 98.0,
        "cough_duration_days": 1.0,
        "breathlessness_score_0_10": 1.0,
        "fatigue_score_0_10": 8.0,
        "headache_score_0_10": 9.0,
        "muscle_pain_score_0_10": 9.0,
        "joint_pain_score_0_10": 8.0,
        "nausea_score_0_10": 6.0,
        "abdominal_pain_score_0_10": 4.0,
        "rash_present": 1,
        "jaundice_present": 0,
        "diarrhea_present": 0,
        "wbc_count": 2800.0,
        "platelet_count": 45000.0,
        "hemoglobin_g_dl": 14.5,
        "neutrophil_percent": 50.0,
        "lymphocyte_percent": 40.0,
        "crp_mg_l": 25.0,
        "procalcitonin_ng_ml": 0.3,
        "alt_u_l": 90.0,
        "ast_u_l": 110.0,
        "bilirubin_mg_dl": 1.0
    }
    res = client.post("/api/predict", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "predicted_pattern" in data
    assert data["track"] == "track_a"
    assert "probability_distribution" in data
    assert "disclaimer" in data


def test_prediction_validation_fever_exceeds_symptoms():
    # Fever duration cannot exceed symptom duration
    payload = {
        "track": "track_a",
        "age_years": 25.0,
        "symptom_duration_days": 2.0,
        "fever_duration_days": 10.0,  # Invalid
        "recent_travel_exposure": 0,
        "mosquito_exposure": 0,
        "respiratory_contact_exposure": 0,
        "contaminated_food_water_exposure": 0,
        "night_sweats_present": 0,
        "unintentional_weight_loss_present": 0,
        "temperature_c": 37.0,
        "heart_rate_bpm": 70.0,
        "oxygen_saturation_percent": 99.0,
        "cough_duration_days": 0.0,
        "breathlessness_score_0_10": 0.0,
        "fatigue_score_0_10": 0.0,
        "headache_score_0_10": 0.0,
        "muscle_pain_score_0_10": 0.0,
        "joint_pain_score_0_10": 0.0,
        "nausea_score_0_10": 0.0,
        "abdominal_pain_score_0_10": 0.0,
        "rash_present": 0,
        "jaundice_present": 0,
        "diarrhea_present": 0,
        "wbc_count": 6000.0,
        "platelet_count": 250000.0,
        "hemoglobin_g_dl": 14.0,
        "neutrophil_percent": 60.0,
        "lymphocyte_percent": 30.0,
        "crp_mg_l": 2.0,
        "procalcitonin_ng_ml": 0.05,
        "alt_u_l": 20.0,
        "ast_u_l": 22.0,
        "bilirubin_mg_dl": 0.6
    }
    res = client.post("/api/predict", json=payload)
    assert res.status_code == 422
