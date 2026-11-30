"""
MediLens AI — Pydantic Schemas
Strict data validation models for API requests, predictions, and metadata.
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, model_validator


class PredictionRequest(BaseModel):
    track: str = Field(default="track_a", description="Experiment track: 'track_a' (symptom/lab) or 'track_b' (with diagnostic tests)")
    model_id: Optional[str] = Field(default=None, description="Optional model identifier (defaults to selected best model)")

    # Group A: Demographic & Exposure
    age_years: float = Field(..., ge=1.0, le=90.0, description="Age in years (1 to 90)")
    symptom_duration_days: float = Field(..., ge=1.0, le=60.0, description="Duration of symptoms in days (1 to 60)")
    fever_duration_days: float = Field(..., ge=0.0, le=45.0, description="Fever duration in days (0 to 45)")
    recent_travel_exposure: int = Field(..., ge=0, le=1, description="Endemic area travel (0 or 1)")
    mosquito_exposure: int = Field(..., ge=0, le=1, description="Mosquito bite/exposure (0 or 1)")
    respiratory_contact_exposure: int = Field(..., ge=0, le=1, description="Close respiratory contact (0 or 1)")
    contaminated_food_water_exposure: int = Field(..., ge=0, le=1, description="Unhygienic food/water (0 or 1)")
    night_sweats_present: int = Field(..., ge=0, le=1, description="Drenching night sweats (0 or 1)")
    unintentional_weight_loss_present: int = Field(..., ge=0, le=1, description="Involuntary weight loss (0 or 1)")

    # Group B: General Symptoms & Observations
    temperature_c: float = Field(..., ge=35.5, le=41.5, description="Body temperature in Celsius (35.5 to 41.5)")
    heart_rate_bpm: float = Field(..., ge=45.0, le=160.0, description="Heart rate in bpm (45 to 160)")
    oxygen_saturation_percent: float = Field(..., ge=75.0, le=100.0, description="Oxygen saturation SpO2 % (75 to 100)")
    cough_duration_days: float = Field(..., ge=0.0, le=60.0, description="Cough duration in days (0 to 60)")
    breathlessness_score_0_10: float = Field(..., ge=0.0, le=10.0, description="Dyspnea severity (0 to 10)")
    fatigue_score_0_10: float = Field(..., ge=0.0, le=10.0, description="Fatigue severity (0 to 10)")
    headache_score_0_10: float = Field(..., ge=0.0, le=10.0, description="Headache severity (0 to 10)")
    muscle_pain_score_0_10: float = Field(..., ge=0.0, le=10.0, description="Muscle pain severity (0 to 10)")
    joint_pain_score_0_10: float = Field(..., ge=0.0, le=10.0, description="Joint pain severity (0 to 10)")
    nausea_score_0_10: float = Field(..., ge=0.0, le=10.0, description="Nausea severity (0 to 10)")
    abdominal_pain_score_0_10: float = Field(..., ge=0.0, le=10.0, description="Abdominal pain severity (0 to 10)")
    rash_present: int = Field(..., ge=0, le=1, description="Rash present (0 or 1)")
    jaundice_present: int = Field(..., ge=0, le=1, description="Jaundice/icterus present (0 or 1)")
    diarrhea_present: int = Field(..., ge=0, le=1, description="Diarrhea present (0 or 1)")

    # Group C: CBC & Inflammatory Markers
    wbc_count: float = Field(..., ge=1500.0, le=28000.0, description="WBC count (1500 to 28000 cells/µL)")
    platelet_count: float = Field(..., ge=15000.0, le=550000.0, description="Platelet count (15000 to 550000 /µL)")
    hemoglobin_g_dl: float = Field(..., ge=6.0, le=18.5, description="Hemoglobin (6.0 to 18.5 g/dL)")
    neutrophil_percent: float = Field(..., ge=15.0, le=95.0, description="Neutrophil % (15 to 95)")
    lymphocyte_percent: float = Field(..., ge=5.0, le=75.0, description="Lymphocyte % (5 to 75)")
    crp_mg_l: float = Field(..., ge=0.1, le=250.0, description="CRP (0.1 to 250 mg/L)")
    procalcitonin_ng_ml: float = Field(..., ge=0.01, le=25.0, description="Procalcitonin (0.01 to 25 ng/mL)")

    # Group D: Liver Biochemistry
    alt_u_l: float = Field(..., ge=5.0, le=1600.0, description="ALT (5 to 1600 U/L)")
    ast_u_l: float = Field(..., ge=5.0, le=1500.0, description="AST (5 to 1500 U/L)")
    bilirubin_mg_dl: float = Field(..., ge=0.1, le=25.0, description="Bilirubin (0.1 to 25 mg/dL)")

    # Group E: Optional Diagnostic Tests (Required if track is 'track_b', ignored if 'track_a')
    # Encoding: -1: not performed/unavailable, 0: negative, 1: positive
    dengue_ns1_result: Optional[int] = Field(default=-1, ge=-1, le=1, description="Dengue NS1 (-1/0/1)")
    malaria_rapid_test_result: Optional[int] = Field(default=-1, ge=-1, le=1, description="Malaria RDT (-1/0/1)")
    typhoid_culture_result: Optional[int] = Field(default=-1, ge=-1, le=1, description="Typhoid Culture (-1/0/1)")
    tb_molecular_test_result: Optional[int] = Field(default=-1, ge=-1, le=1, description="TB NAAT (-1/0/1)")
    covid_pcr_result: Optional[int] = Field(default=-1, ge=-1, le=1, description="COVID PCR (-1/0/1)")
    hepatitis_b_surface_antigen_result: Optional[int] = Field(default=-1, ge=-1, le=1, description="HBsAg (-1/0/1)")
    hepatitis_b_anti_hbc_igm_result: Optional[int] = Field(default=-1, ge=-1, le=1, description="Anti-HBc IgM (-1/0/1)")

    @model_validator(mode="after")
    def validate_fever_and_neutrophils(self):
        # Clinical plausibility check: fever duration cannot strictly exceed symptom duration
        if self.fever_duration_days > self.symptom_duration_days:
            raise ValueError(f"Fever duration ({self.fever_duration_days} d) cannot exceed total symptom duration ({self.symptom_duration_days} d).")
        return self


class PredictionResponse(BaseModel):
    predicted_pattern: str
    confidence: Optional[float]
    probability_distribution: Dict[str, float]
    track: str
    model_id: str
    model_name: str
    feature_count: int
    features_used: List[str]
    disclaimer: str


class FeatureMeta(BaseModel):
    name: str
    type: str
    min: float
    max: float
    unit: str
    group: str
    description: str


class OverviewResponse(BaseModel):
    app_name: str
    version: str
    status: str
    dataset_records: int
    total_features: int
    num_classes: int
    classes: List[str]
    experiment_tracks: List[str]
    track_a_selected_model: str
    track_b_selected_model: str
    track_a_macro_f1: float
    track_b_macro_f1: float
    disclaimer: str
