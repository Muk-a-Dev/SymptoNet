"""
MediLens AI — Synthetic Communicable Disease Dataset Generator
Generates reproducible synthetic dataset for educational research.
Author: MediLens AI Research Team
"""

import json
import os
from pathlib import Path
import numpy as np
import pandas as pd

RANDOM_SEED = 42
RECORDS_PER_CLASS = 800

CLASSES = [
    "Dengue",
    "Malaria",
    "Typhoid Fever",
    "Tuberculosis",
    "COVID-19",
    "Hepatitis B",
    "No Target Pattern Detected",
]

# Complete feature specifications
FEATURE_METADATA = {
    # A. Demographic and exposure features
    "age_years": {"type": "float", "min": 1.0, "max": 90.0, "unit": "years", "group": "Demographic & Exposure", "description": "Simulated age in years"},
    "symptom_duration_days": {"type": "float", "min": 1.0, "max": 60.0, "unit": "days", "group": "Demographic & Exposure", "description": "Duration of present symptoms in days"},
    "fever_duration_days": {"type": "float", "min": 0.0, "max": 45.0, "unit": "days", "group": "Demographic & Exposure", "description": "Number of days with fever"},
    "recent_travel_exposure": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Demographic & Exposure", "description": "Simulated travel to endemic zone indicator"},
    "mosquito_exposure": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Demographic & Exposure", "description": "Simulated recent mosquito bite/exposure indicator"},
    "respiratory_contact_exposure": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Demographic & Exposure", "description": "Close contact with symptomatic respiratory case"},
    "contaminated_food_water_exposure": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Demographic & Exposure", "description": "Simulated consumption of unhygienic/street food or untreated water"},
    "night_sweats_present": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Demographic & Exposure", "description": "Simulated drenching nocturnal sweats indicator"},
    "unintentional_weight_loss_present": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Demographic & Exposure", "description": "Simulated involuntary loss of >5% body weight"},
    
    # B. General symptoms and observations
    "temperature_c": {"type": "float", "min": 35.5, "max": 41.5, "unit": "°C", "group": "Symptoms & Vitals", "description": "Measured body temperature in Celsius"},
    "heart_rate_bpm": {"type": "float", "min": 45.0, "max": 160.0, "unit": "bpm", "group": "Symptoms & Vitals", "description": "Resting heart rate in beats per minute"},
    "oxygen_saturation_percent": {"type": "float", "min": 75.0, "max": 100.0, "unit": "%", "group": "Symptoms & Vitals", "description": "Peripheral capillary blood oxygen saturation (SpO2)"},
    "cough_duration_days": {"type": "float", "min": 0.0, "max": 60.0, "unit": "days", "group": "Symptoms & Vitals", "description": "Duration of persistent cough in days"},
    "breathlessness_score_0_10": {"type": "float", "min": 0.0, "max": 10.0, "unit": "scale 0-10", "group": "Symptoms & Vitals", "description": "Simulated dyspnea severity score"},
    "fatigue_score_0_10": {"type": "float", "min": 0.0, "max": 10.0, "unit": "scale 0-10", "group": "Symptoms & Vitals", "description": "Fatigue and generalized malaise severity score"},
    "headache_score_0_10": {"type": "float", "min": 0.0, "max": 10.0, "unit": "scale 0-10", "group": "Symptoms & Vitals", "description": "Cephalea / headache severity score"},
    "muscle_pain_score_0_10": {"type": "float", "min": 0.0, "max": 10.0, "unit": "scale 0-10", "group": "Symptoms & Vitals", "description": "Myalgia / muscle pain severity score"},
    "joint_pain_score_0_10": {"type": "float", "min": 0.0, "max": 10.0, "unit": "scale 0-10", "group": "Symptoms & Vitals", "description": "Arthralgia / joint pain severity score"},
    "nausea_score_0_10": {"type": "float", "min": 0.0, "max": 10.0, "unit": "scale 0-10", "group": "Symptoms & Vitals", "description": "Nausea severity score"},
    "abdominal_pain_score_0_10": {"type": "float", "min": 0.0, "max": 10.0, "unit": "scale 0-10", "group": "Symptoms & Vitals", "description": "Abdominal pain severity score"},
    "rash_present": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Symptoms & Vitals", "description": "Erythematous, petechial or maculopapular rash indicator"},
    "jaundice_present": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Symptoms & Vitals", "description": "Scleral icterus or skin jaundice indicator"},
    "diarrhea_present": {"type": "binary", "min": 0, "max": 1, "unit": "0/1", "group": "Symptoms & Vitals", "description": "Loose or watery bowel movements indicator"},
    
    # C. Complete blood count and inflammatory markers
    "wbc_count": {"type": "float", "min": 1500.0, "max": 28000.0, "unit": "cells/µL", "group": "CBC & Inflammation", "description": "Total White Blood Cell Count"},
    "platelet_count": {"type": "float", "min": 15000.0, "max": 550000.0, "unit": "/µL", "group": "CBC & Inflammation", "description": "Total Platelet Count"},
    "hemoglobin_g_dl": {"type": "float", "min": 6.0, "max": 18.5, "unit": "g/dL", "group": "CBC & Inflammation", "description": "Hemoglobin concentration"},
    "neutrophil_percent": {"type": "float", "min": 15.0, "max": 95.0, "unit": "%", "group": "CBC & Inflammation", "description": "Differential neutrophil percentage"},
    "lymphocyte_percent": {"type": "float", "min": 5.0, "max": 75.0, "unit": "%", "group": "CBC & Inflammation", "description": "Differential lymphocyte percentage"},
    "crp_mg_l": {"type": "float", "min": 0.1, "max": 250.0, "unit": "mg/L", "group": "CBC & Inflammation", "description": "Serum C-Reactive Protein inflammatory marker"},
    "procalcitonin_ng_ml": {"type": "float", "min": 0.01, "max": 25.0, "unit": "ng/mL", "group": "CBC & Inflammation", "description": "Serum procalcitonin biomarker"},
    
    # D. Liver-related measurements
    "alt_u_l": {"type": "float", "min": 5.0, "max": 1600.0, "unit": "U/L", "group": "Liver Biochemistry", "description": "Alanine Aminotransferase (ALT/SGPT)"},
    "ast_u_l": {"type": "float", "min": 5.0, "max": 1500.0, "unit": "U/L", "group": "Liver Biochemistry", "description": "Aspartate Aminotransferase (AST/SGOT)"},
    "bilirubin_mg_dl": {"type": "float", "min": 0.1, "max": 25.0, "unit": "mg/dL", "group": "Liver Biochemistry", "description": "Total serum bilirubin"},
    
    # E. Optional simulated diagnostic-test fields (-1: not performed, 0: negative, 1: positive)
    "dengue_ns1_result": {"type": "categorical_test", "min": -1, "max": 1, "unit": "code (-1/0/1)", "group": "Diagnostic Tests", "description": "Simulated Dengue NS1 Rapid Antigen Test (-1=not performed, 0=neg, 1=pos)"},
    "malaria_rapid_test_result": {"type": "categorical_test", "min": -1, "max": 1, "unit": "code (-1/0/1)", "group": "Diagnostic Tests", "description": "Simulated Malaria Pan/Pf Rapid Diagnostic Test (-1=not performed, 0=neg, 1=pos)"},
    "typhoid_culture_result": {"type": "categorical_test", "min": -1, "max": 1, "unit": "code (-1/0/1)", "group": "Diagnostic Tests", "description": "Simulated Blood/Stool Culture for Salmonella enterica (-1=not performed, 0=neg, 1=pos)"},
    "tb_molecular_test_result": {"type": "categorical_test", "min": -1, "max": 1, "unit": "code (-1/0/1)", "group": "Diagnostic Tests", "description": "Simulated Sputum Nucleic Acid Amplification / NAAT (-1=not performed, 0=neg, 1=pos)"},
    "covid_pcr_result": {"type": "categorical_test", "min": -1, "max": 1, "unit": "code (-1/0/1)", "group": "Diagnostic Tests", "description": "Simulated SARS-CoV-2 RT-PCR Test (-1=not performed, 0=neg, 1=pos)"},
    "hepatitis_b_surface_antigen_result": {"type": "categorical_test", "min": -1, "max": 1, "unit": "code (-1/0/1)", "group": "Diagnostic Tests", "description": "Simulated Hepatitis B Surface Antigen (HBsAg) Immunoassay (-1=not performed, 0=neg, 1=pos)"},
    "hepatitis_b_anti_hbc_igm_result": {"type": "categorical_test", "min": -1, "max": 1, "unit": "code (-1/0/1)", "group": "Diagnostic Tests", "description": "Simulated Hepatitis B Core IgM Antibody (Anti-HBc IgM) (-1=not performed, 0=neg, 1=pos)"},
}

TRACK_A_FEATURES = [f for f in FEATURE_METADATA.keys() if FEATURE_METADATA[f]["group"] != "Diagnostic Tests"]
TRACK_B_FEATURES = list(FEATURE_METADATA.keys())


def generate_class_data(disease_class: str, n_records: int, rng: np.random.Generator) -> pd.DataFrame:
    """Generates synthetic records with realistic simulated clinical attributes and stochastic noise."""
    records = []

    for _ in range(n_records):
        rec = {}

        if disease_class == "Dengue":
            rec["age_years"] = np.clip(rng.normal(28, 14), 4, 78)
            rec["symptom_duration_days"] = np.clip(rng.normal(4.5, 1.8), 1, 14)
            rec["fever_duration_days"] = np.clip(rec["symptom_duration_days"] * rng.uniform(0.7, 1.0), 1, 12)
            rec["recent_travel_exposure"] = rng.choice([0, 1], p=[0.45, 0.55])
            rec["mosquito_exposure"] = rng.choice([0, 1], p=[0.15, 0.85])
            rec["respiratory_contact_exposure"] = rng.choice([0, 1], p=[0.85, 0.15])
            rec["contaminated_food_water_exposure"] = rng.choice([0, 1], p=[0.8, 0.2])
            rec["night_sweats_present"] = rng.choice([0, 1], p=[0.85, 0.15])
            rec["unintentional_weight_loss_present"] = rng.choice([0, 1], p=[0.92, 0.08])

            rec["temperature_c"] = np.clip(rng.normal(39.4, 0.6), 37.8, 41.2)
            rec["heart_rate_bpm"] = np.clip(rng.normal(98, 14), 65, 140)
            rec["oxygen_saturation_percent"] = np.clip(rng.normal(97.5, 1.2), 94.0, 100.0)
            rec["cough_duration_days"] = np.clip(rng.exponential(1.2), 0, 8)
            rec["breathlessness_score_0_10"] = np.clip(rng.normal(1.8, 1.5), 0, 6)
            rec["fatigue_score_0_10"] = np.clip(rng.normal(8.0, 1.4), 4, 10)
            rec["headache_score_0_10"] = np.clip(rng.normal(8.4, 1.3), 5, 10)  # Retro-orbital pain
            rec["muscle_pain_score_0_10"] = np.clip(rng.normal(8.7, 1.2), 5, 10)  # Breakbone ache
            rec["joint_pain_score_0_10"] = np.clip(rng.normal(8.2, 1.4), 4, 10)
            rec["nausea_score_0_10"] = np.clip(rng.normal(6.1, 2.0), 1, 10)
            rec["abdominal_pain_score_0_10"] = np.clip(rng.normal(4.8, 2.2), 0, 9)
            rec["rash_present"] = rng.choice([0, 1], p=[0.32, 0.68])  # Petechial / macular rash
            rec["jaundice_present"] = rng.choice([0, 1], p=[0.93, 0.07])
            rec["diarrhea_present"] = rng.choice([0, 1], p=[0.75, 0.25])

            # CBC and inflammatory
            rec["wbc_count"] = np.clip(rng.normal(3200, 750), 1600, 5800)  # Leukopenia
            rec["platelet_count"] = np.clip(rng.normal(65000, 26000), 18000, 135000)  # Thrombocytopenia
            rec["hemoglobin_g_dl"] = np.clip(rng.normal(14.8, 1.6), 11.0, 18.2)  # Hemoconcentration
            rec["neutrophil_percent"] = np.clip(rng.normal(52, 10), 30, 75)
            rec["lymphocyte_percent"] = np.clip(rng.normal(38, 9), 18, 62)
            rec["crp_mg_l"] = np.clip(rng.normal(24, 12), 3, 65)
            rec["procalcitonin_ng_ml"] = np.clip(rng.normal(0.35, 0.25), 0.05, 1.5)

            # Liver
            rec["alt_u_l"] = np.clip(rng.normal(95, 45), 25, 260)
            rec["ast_u_l"] = np.clip(rng.normal(120, 55), 35, 320)
            rec["bilirubin_mg_dl"] = np.clip(rng.normal(1.0, 0.4), 0.3, 2.4)

            # Diagnostic tests
            rec["dengue_ns1_result"] = rng.choice([-1, 0, 1], p=[0.15, 0.07, 0.78])
            rec["malaria_rapid_test_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["typhoid_culture_result"] = rng.choice([-1, 0, 1], p=[0.25, 0.73, 0.02])
            rec["tb_molecular_test_result"] = rng.choice([-1, 0, 1], p=[0.40, 0.59, 0.01])
            rec["covid_pcr_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["hepatitis_b_surface_antigen_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["hepatitis_b_anti_hbc_igm_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])

        elif disease_class == "Malaria":
            rec["age_years"] = np.clip(rng.normal(32, 16), 3, 82)
            rec["symptom_duration_days"] = np.clip(rng.normal(6.5, 2.5), 2, 18)
            rec["fever_duration_days"] = np.clip(rec["symptom_duration_days"] * rng.uniform(0.65, 0.95), 1, 15)
            rec["recent_travel_exposure"] = rng.choice([0, 1], p=[0.35, 0.65])
            rec["mosquito_exposure"] = rng.choice([0, 1], p=[0.12, 0.88])
            rec["respiratory_contact_exposure"] = rng.choice([0, 1], p=[0.88, 0.12])
            rec["contaminated_food_water_exposure"] = rng.choice([0, 1], p=[0.82, 0.18])
            rec["night_sweats_present"] = rng.choice([0, 1], p=[0.40, 0.60])  # Paroxysmal sweating
            rec["unintentional_weight_loss_present"] = rng.choice([0, 1], p=[0.88, 0.12])

            rec["temperature_c"] = np.clip(rng.normal(39.6, 0.7), 37.9, 41.4)  # Spiking chills/rigors
            rec["heart_rate_bpm"] = np.clip(rng.normal(106, 15), 70, 148)
            rec["oxygen_saturation_percent"] = np.clip(rng.normal(96.8, 1.5), 92.0, 100.0)
            rec["cough_duration_days"] = np.clip(rng.exponential(1.5), 0, 9)
            rec["breathlessness_score_0_10"] = np.clip(rng.normal(2.6, 1.8), 0, 7)
            rec["fatigue_score_0_10"] = np.clip(rng.normal(8.6, 1.2), 5, 10)
            rec["headache_score_0_10"] = np.clip(rng.normal(7.8, 1.6), 4, 10)
            rec["muscle_pain_score_0_10"] = np.clip(rng.normal(6.5, 1.8), 2, 10)
            rec["joint_pain_score_0_10"] = np.clip(rng.normal(5.8, 1.9), 1, 10)
            rec["nausea_score_0_10"] = np.clip(rng.normal(6.8, 2.0), 2, 10)
            rec["abdominal_pain_score_0_10"] = np.clip(rng.normal(4.6, 2.1), 0, 9)
            rec["rash_present"] = rng.choice([0, 1], p=[0.92, 0.08])
            rec["jaundice_present"] = rng.choice([0, 1], p=[0.72, 0.28])  # Hemolytic icterus
            rec["diarrhea_present"] = rng.choice([0, 1], p=[0.76, 0.24])

            # CBC and inflammatory: Hemolysis & mild thrombocytopenia
            rec["wbc_count"] = np.clip(rng.normal(5200, 1600), 2200, 9800)
            rec["platelet_count"] = np.clip(rng.normal(92000, 32000), 25000, 185000)
            rec["hemoglobin_g_dl"] = np.clip(rng.normal(9.6, 1.5), 6.5, 13.0)  # Marked anemia
            rec["neutrophil_percent"] = np.clip(rng.normal(66, 10), 45, 84)
            rec["lymphocyte_percent"] = np.clip(rng.normal(26, 9), 10, 48)
            rec["crp_mg_l"] = np.clip(rng.normal(58, 22), 15, 140)
            rec["procalcitonin_ng_ml"] = np.clip(rng.normal(1.2, 0.8), 0.1, 4.8)

            # Liver: mild indirect bilirubinemia
            rec["alt_u_l"] = np.clip(rng.normal(62, 28), 18, 160)
            rec["ast_u_l"] = np.clip(rng.normal(74, 32), 22, 190)
            rec["bilirubin_mg_dl"] = np.clip(rng.normal(2.6, 1.1), 0.8, 6.2)

            # Diagnostic tests
            rec["dengue_ns1_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["malaria_rapid_test_result"] = rng.choice([-1, 0, 1], p=[0.14, 0.06, 0.80])
            rec["typhoid_culture_result"] = rng.choice([-1, 0, 1], p=[0.25, 0.73, 0.02])
            rec["tb_molecular_test_result"] = rng.choice([-1, 0, 1], p=[0.40, 0.59, 0.01])
            rec["covid_pcr_result"] = rng.choice([-1, 0, 1], p=[0.22, 0.76, 0.02])
            rec["hepatitis_b_surface_antigen_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["hepatitis_b_anti_hbc_igm_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])

        elif disease_class == "Typhoid Fever":
            rec["age_years"] = np.clip(rng.normal(24, 12), 5, 68)
            rec["symptom_duration_days"] = np.clip(rng.normal(12.5, 4.0), 6, 26)
            rec["fever_duration_days"] = np.clip(rec["symptom_duration_days"] * rng.uniform(0.75, 0.98), 5, 24)
            rec["recent_travel_exposure"] = rng.choice([0, 1], p=[0.42, 0.58])
            rec["mosquito_exposure"] = rng.choice([0, 1], p=[0.65, 0.35])
            rec["respiratory_contact_exposure"] = rng.choice([0, 1], p=[0.88, 0.12])
            rec["contaminated_food_water_exposure"] = rng.choice([0, 1], p=[0.12, 0.88])
            rec["night_sweats_present"] = rng.choice([0, 1], p=[0.60, 0.40])
            rec["unintentional_weight_loss_present"] = rng.choice([0, 1], p=[0.62, 0.38])

            rec["temperature_c"] = np.clip(rng.normal(39.3, 0.6), 38.0, 40.8)
            rec["heart_rate_bpm"] = np.clip(rng.normal(82, 10), 60, 105)  # Sphygmo-thermic dissociation / relative bradycardia
            rec["oxygen_saturation_percent"] = np.clip(rng.normal(97.2, 1.2), 94.0, 100.0)
            rec["cough_duration_days"] = np.clip(rng.exponential(2.5), 0, 14)
            rec["breathlessness_score_0_10"] = np.clip(rng.normal(1.5, 1.4), 0, 6)
            rec["fatigue_score_0_10"] = np.clip(rng.normal(8.4, 1.3), 4, 10)
            rec["headache_score_0_10"] = np.clip(rng.normal(7.6, 1.7), 3, 10)
            rec["muscle_pain_score_0_10"] = np.clip(rng.normal(5.4, 2.0), 1, 9)
            rec["joint_pain_score_0_10"] = np.clip(rng.normal(4.6, 2.0), 0, 9)
            rec["nausea_score_0_10"] = np.clip(rng.normal(7.2, 1.8), 3, 10)
            rec["abdominal_pain_score_0_10"] = np.clip(rng.normal(8.1, 1.5), 4, 10)  # Marked periumbilical/RLQ pain
            rec["rash_present"] = rng.choice([0, 1], p=[0.78, 0.22])  # Rose spots
            rec["jaundice_present"] = rng.choice([0, 1], p=[0.90, 0.10])
            rec["diarrhea_present"] = rng.choice([0, 1], p=[0.38, 0.62])  # Pea-soup stool or constipation

            # CBC and inflammatory
            rec["wbc_count"] = np.clip(rng.normal(4400, 1100), 2100, 7800)  # Relative leukopenia / normal WBC
            rec["platelet_count"] = np.clip(rng.normal(170000, 48000), 90000, 310000)
            rec["hemoglobin_g_dl"] = np.clip(rng.normal(12.2, 1.4), 9.0, 15.5)
            rec["neutrophil_percent"] = np.clip(rng.normal(68, 9), 45, 86)
            rec["lymphocyte_percent"] = np.clip(rng.normal(24, 8), 10, 45)
            rec["crp_mg_l"] = np.clip(rng.normal(68, 24), 20, 160)
            rec["procalcitonin_ng_ml"] = np.clip(rng.normal(0.85, 0.5), 0.1, 2.8)

            # Liver
            rec["alt_u_l"] = np.clip(rng.normal(78, 32), 25, 195)
            rec["ast_u_l"] = np.clip(rng.normal(88, 36), 28, 220)
            rec["bilirubin_mg_dl"] = np.clip(rng.normal(1.3, 0.6), 0.4, 3.2)

            # Diagnostic tests
            rec["dengue_ns1_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["malaria_rapid_test_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["typhoid_culture_result"] = rng.choice([-1, 0, 1], p=[0.16, 0.09, 0.75])
            rec["tb_molecular_test_result"] = rng.choice([-1, 0, 1], p=[0.40, 0.59, 0.01])
            rec["covid_pcr_result"] = rng.choice([-1, 0, 1], p=[0.22, 0.76, 0.02])
            rec["hepatitis_b_surface_antigen_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["hepatitis_b_anti_hbc_igm_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])

        elif disease_class == "Tuberculosis":
            rec["age_years"] = np.clip(rng.normal(44, 17), 12, 85)
            rec["symptom_duration_days"] = np.clip(rng.normal(34.0, 8.5), 18, 58)  # Chronic
            rec["fever_duration_days"] = np.clip(rng.normal(21.0, 7.0), 8, 42)
            rec["recent_travel_exposure"] = rng.choice([0, 1], p=[0.55, 0.45])
            rec["mosquito_exposure"] = rng.choice([0, 1], p=[0.70, 0.30])
            rec["respiratory_contact_exposure"] = rng.choice([0, 1], p=[0.38, 0.62])
            rec["contaminated_food_water_exposure"] = rng.choice([0, 1], p=[0.75, 0.25])
            rec["night_sweats_present"] = rng.choice([0, 1], p=[0.15, 0.85])  # Hallmarks of TB
            rec["unintentional_weight_loss_present"] = rng.choice([0, 1], p=[0.12, 0.88])

            rec["temperature_c"] = np.clip(rng.normal(38.2, 0.5), 37.3, 39.5)  # Low-grade evening fever
            rec["heart_rate_bpm"] = np.clip(rng.normal(88, 12), 62, 122)
            rec["oxygen_saturation_percent"] = np.clip(rng.normal(94.5, 2.5), 84.0, 99.0)
            rec["cough_duration_days"] = np.clip(rng.normal(28.0, 7.5), 15, 55)  # Chronic cough > 2-3 weeks
            rec["breathlessness_score_0_10"] = np.clip(rng.normal(5.4, 2.2), 1, 9)
            rec["fatigue_score_0_10"] = np.clip(rng.normal(8.2, 1.4), 4, 10)
            rec["headache_score_0_10"] = np.clip(rng.normal(3.8, 2.2), 0, 8)
            rec["muscle_pain_score_0_10"] = np.clip(rng.normal(4.2, 2.2), 0, 8)
            rec["joint_pain_score_0_10"] = np.clip(rng.normal(3.6, 2.1), 0, 8)
            rec["nausea_score_0_10"] = np.clip(rng.normal(3.5, 2.2), 0, 8)
            rec["abdominal_pain_score_0_10"] = np.clip(rng.normal(2.4, 1.9), 0, 7)
            rec["rash_present"] = rng.choice([0, 1], p=[0.95, 0.05])
            rec["jaundice_present"] = rng.choice([0, 1], p=[0.94, 0.06])
            rec["diarrhea_present"] = rng.choice([0, 1], p=[0.88, 0.12])

            # CBC and inflammatory
            rec["wbc_count"] = np.clip(rng.normal(9200, 2400), 5200, 16800)
            rec["platelet_count"] = np.clip(rng.normal(310000, 65000), 160000, 480000)  # Reactive thrombocytosis
            rec["hemoglobin_g_dl"] = np.clip(rng.normal(10.8, 1.4), 7.8, 13.8)  # Anemia of chronic disease
            rec["neutrophil_percent"] = np.clip(rng.normal(70, 8), 50, 86)
            rec["lymphocyte_percent"] = np.clip(rng.normal(21, 7), 8, 38)
            rec["crp_mg_l"] = np.clip(rng.normal(54, 20), 14, 125)
            rec["procalcitonin_ng_ml"] = np.clip(rng.normal(0.42, 0.28), 0.05, 1.6)

            # Liver
            rec["alt_u_l"] = np.clip(rng.normal(32, 14), 12, 85)
            rec["ast_u_l"] = np.clip(rng.normal(36, 16), 14, 92)
            rec["bilirubin_mg_dl"] = np.clip(rng.normal(0.8, 0.3), 0.2, 1.8)

            # Diagnostic tests
            rec["dengue_ns1_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])
            rec["malaria_rapid_test_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["typhoid_culture_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])
            rec["tb_molecular_test_result"] = rng.choice([-1, 0, 1], p=[0.14, 0.08, 0.78])
            rec["covid_pcr_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["hepatitis_b_surface_antigen_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["hepatitis_b_anti_hbc_igm_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])

        elif disease_class == "COVID-19":
            rec["age_years"] = np.clip(rng.normal(48, 18), 8, 88)
            rec["symptom_duration_days"] = np.clip(rng.normal(6.0, 2.4), 2, 16)
            rec["fever_duration_days"] = np.clip(rec["symptom_duration_days"] * rng.uniform(0.65, 0.95), 1, 14)
            rec["recent_travel_exposure"] = rng.choice([0, 1], p=[0.50, 0.50])
            rec["mosquito_exposure"] = rng.choice([0, 1], p=[0.82, 0.18])
            rec["respiratory_contact_exposure"] = rng.choice([0, 1], p=[0.12, 0.88])
            rec["contaminated_food_water_exposure"] = rng.choice([0, 1], p=[0.86, 0.14])
            rec["night_sweats_present"] = rng.choice([0, 1], p=[0.75, 0.25])
            rec["unintentional_weight_loss_present"] = rng.choice([0, 1], p=[0.85, 0.15])

            rec["temperature_c"] = np.clip(rng.normal(38.8, 0.7), 37.4, 40.5)
            rec["heart_rate_bpm"] = np.clip(rng.normal(96, 14), 65, 138)
            rec["oxygen_saturation_percent"] = np.clip(rng.normal(91.5, 3.8), 78.0, 98.0)  # Hypoxia signature
            rec["cough_duration_days"] = np.clip(rng.normal(5.5, 2.2), 1, 15)  # Acute cough
            rec["breathlessness_score_0_10"] = np.clip(rng.normal(6.8, 2.2), 2, 10)  # Dyspnea
            rec["fatigue_score_0_10"] = np.clip(rng.normal(8.0, 1.5), 3, 10)
            rec["headache_score_0_10"] = np.clip(rng.normal(6.2, 2.1), 1, 10)
            rec["muscle_pain_score_0_10"] = np.clip(rng.normal(6.8, 2.0), 2, 10)
            rec["joint_pain_score_0_10"] = np.clip(rng.normal(5.0, 2.2), 0, 9)
            rec["nausea_score_0_10"] = np.clip(rng.normal(4.2, 2.4), 0, 9)
            rec["abdominal_pain_score_0_10"] = np.clip(rng.normal(3.0, 2.1), 0, 8)
            rec["rash_present"] = rng.choice([0, 1], p=[0.90, 0.10])
            rec["jaundice_present"] = rng.choice([0, 1], p=[0.96, 0.04])
            rec["diarrhea_present"] = rng.choice([0, 1], p=[0.68, 0.32])

            # CBC and inflammatory: Lymphopenia & elevated inflammatory markers
            rec["wbc_count"] = np.clip(rng.normal(5800, 1800), 2400, 11500)
            rec["platelet_count"] = np.clip(rng.normal(210000, 58000), 105000, 390000)
            rec["hemoglobin_g_dl"] = np.clip(rng.normal(13.4, 1.5), 9.8, 16.8)
            rec["neutrophil_percent"] = np.clip(rng.normal(78, 8), 58, 93)  # High Neutrophil/Lymphocyte ratio
            rec["lymphocyte_percent"] = np.clip(rng.normal(13, 5), 5, 26)  # Prominent lymphopenia
            rec["crp_mg_l"] = np.clip(rng.normal(72, 28), 18, 175)
            rec["procalcitonin_ng_ml"] = np.clip(rng.normal(0.48, 0.35), 0.05, 2.1)

            # Liver: mild reactive elevations
            rec["alt_u_l"] = np.clip(rng.normal(54, 25), 18, 140)
            rec["ast_u_l"] = np.clip(rng.normal(62, 28), 20, 160)
            rec["bilirubin_mg_dl"] = np.clip(rng.normal(1.0, 0.4), 0.3, 2.2)

            # Diagnostic tests
            rec["dengue_ns1_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["malaria_rapid_test_result"] = rng.choice([-1, 0, 1], p=[0.20, 0.78, 0.02])
            rec["typhoid_culture_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["tb_molecular_test_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.68, 0.02])
            rec["covid_pcr_result"] = rng.choice([-1, 0, 1], p=[0.14, 0.06, 0.80])
            rec["hepatitis_b_surface_antigen_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["hepatitis_b_anti_hbc_igm_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])

        elif disease_class == "Hepatitis B":
            rec["age_years"] = np.clip(rng.normal(38, 15), 15, 78)
            rec["symptom_duration_days"] = np.clip(rng.normal(18.0, 5.5), 8, 38)
            rec["fever_duration_days"] = np.clip(rng.normal(2.5, 2.0), 0, 8)  # Fever mild or resolved
            rec["recent_travel_exposure"] = rng.choice([0, 1], p=[0.60, 0.40])
            rec["mosquito_exposure"] = rng.choice([0, 1], p=[0.75, 0.25])
            rec["respiratory_contact_exposure"] = rng.choice([0, 1], p=[0.85, 0.15])
            rec["contaminated_food_water_exposure"] = rng.choice([0, 1], p=[0.65, 0.35])
            rec["night_sweats_present"] = rng.choice([0, 1], p=[0.82, 0.18])
            rec["unintentional_weight_loss_present"] = rng.choice([0, 1], p=[0.45, 0.55])  # Anorexia/weight loss

            rec["temperature_c"] = np.clip(rng.normal(37.4, 0.5), 36.5, 38.8)
            rec["heart_rate_bpm"] = np.clip(rng.normal(78, 11), 55, 110)
            rec["oxygen_saturation_percent"] = np.clip(rng.normal(97.8, 1.1), 94.0, 100.0)
            rec["cough_duration_days"] = np.clip(rng.exponential(0.6), 0, 4)
            rec["breathlessness_score_0_10"] = np.clip(rng.normal(1.2, 1.2), 0, 5)
            rec["fatigue_score_0_10"] = np.clip(rng.normal(8.5, 1.3), 5, 10)  # Extreme hepatic malaise
            rec["headache_score_0_10"] = np.clip(rng.normal(4.2, 2.1), 0, 9)
            rec["muscle_pain_score_0_10"] = np.clip(rng.normal(4.8, 2.2), 0, 9)
            rec["joint_pain_score_0_10"] = np.clip(rng.normal(5.2, 2.3), 0, 9)  # Serum-sickness arthralgia
            rec["nausea_score_0_10"] = np.clip(rng.normal(8.0, 1.6), 4, 10)  # Intense anorexia/nausea
            rec["abdominal_pain_score_0_10"] = np.clip(rng.normal(7.4, 1.7), 3, 10)  # RUQ hepatic tenderness
            rec["rash_present"] = rng.choice([0, 1], p=[0.84, 0.16])
            rec["jaundice_present"] = rng.choice([0, 1], p=[0.08, 0.92])  # Overt icterus
            rec["diarrhea_present"] = rng.choice([0, 1], p=[0.72, 0.28])

            # CBC and inflammatory
            rec["wbc_count"] = np.clip(rng.normal(6200, 1600), 3100, 11200)
            rec["platelet_count"] = np.clip(rng.normal(190000, 45000), 105000, 320000)
            rec["hemoglobin_g_dl"] = np.clip(rng.normal(13.1, 1.4), 9.5, 16.2)
            rec["neutrophil_percent"] = np.clip(rng.normal(58, 9), 38, 76)
            rec["lymphocyte_percent"] = np.clip(rng.normal(32, 8), 16, 52)
            rec["crp_mg_l"] = np.clip(rng.normal(28, 14), 5, 75)
            rec["procalcitonin_ng_ml"] = np.clip(rng.normal(0.28, 0.18), 0.03, 0.95)

            # Liver: Profound transaminitis & hyperbilirubinemia
            rec["alt_u_l"] = np.clip(rng.normal(720, 240), 220, 1550)  # Hallmark transaminitis
            rec["ast_u_l"] = np.clip(rng.normal(640, 220), 190, 1420)
            rec["bilirubin_mg_dl"] = np.clip(rng.normal(7.8, 3.2), 2.2, 22.0)  # Overt hyperbilirubinemia

            # Diagnostic tests
            rec["dengue_ns1_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["malaria_rapid_test_result"] = rng.choice([-1, 0, 1], p=[0.25, 0.74, 0.01])
            rec["typhoid_culture_result"] = rng.choice([-1, 0, 1], p=[0.30, 0.69, 0.01])
            rec["tb_molecular_test_result"] = rng.choice([-1, 0, 1], p=[0.35, 0.64, 0.01])
            rec["covid_pcr_result"] = rng.choice([-1, 0, 1], p=[0.25, 0.73, 0.02])
            rec["hepatitis_b_surface_antigen_result"] = rng.choice([-1, 0, 1], p=[0.12, 0.05, 0.83])
            rec["hepatitis_b_anti_hbc_igm_result"] = rng.choice([-1, 0, 1], p=[0.15, 0.07, 0.78])

        else:  # "No Target Pattern Detected" (Synthetic Reference Category)
            rec["age_years"] = np.clip(rng.normal(35, 16), 2, 85)
            rec["symptom_duration_days"] = np.clip(rng.exponential(2.8), 1, 14)
            rec["fever_duration_days"] = np.clip(rng.choice([0, 1, 2, 3], p=[0.65, 0.20, 0.10, 0.05]), 0, 5)
            rec["recent_travel_exposure"] = rng.choice([0, 1], p=[0.82, 0.18])
            rec["mosquito_exposure"] = rng.choice([0, 1], p=[0.78, 0.22])
            rec["respiratory_contact_exposure"] = rng.choice([0, 1], p=[0.80, 0.20])
            rec["contaminated_food_water_exposure"] = rng.choice([0, 1], p=[0.85, 0.15])
            rec["night_sweats_present"] = rng.choice([0, 1], p=[0.96, 0.04])
            rec["unintentional_weight_loss_present"] = rng.choice([0, 1], p=[0.96, 0.04])

            rec["temperature_c"] = np.clip(rng.normal(36.8, 0.4), 36.0, 37.9)  # Normal/mildly elevated
            rec["heart_rate_bpm"] = np.clip(rng.normal(74, 10), 55, 98)
            rec["oxygen_saturation_percent"] = np.clip(rng.normal(98.5, 0.9), 95.0, 100.0)
            rec["cough_duration_days"] = np.clip(rng.exponential(1.0), 0, 6)
            rec["breathlessness_score_0_10"] = np.clip(rng.normal(0.8, 1.1), 0, 4)
            rec["fatigue_score_0_10"] = np.clip(rng.normal(2.5, 1.8), 0, 7)
            rec["headache_score_0_10"] = np.clip(rng.normal(2.2, 1.8), 0, 6)
            rec["muscle_pain_score_0_10"] = np.clip(rng.normal(1.8, 1.6), 0, 6)
            rec["joint_pain_score_0_10"] = np.clip(rng.normal(1.5, 1.5), 0, 5)
            rec["nausea_score_0_10"] = np.clip(rng.normal(1.2, 1.4), 0, 5)
            rec["abdominal_pain_score_0_10"] = np.clip(rng.normal(1.1, 1.3), 0, 5)
            rec["rash_present"] = rng.choice([0, 1], p=[0.97, 0.03])
            rec["jaundice_present"] = rng.choice([0, 1], p=[0.99, 0.01])
            rec["diarrhea_present"] = rng.choice([0, 1], p=[0.92, 0.08])

            # CBC and inflammatory: normal physiologic range
            rec["wbc_count"] = np.clip(rng.normal(6800, 1400), 4200, 10800)
            rec["platelet_count"] = np.clip(rng.normal(260000, 48000), 160000, 420000)
            rec["hemoglobin_g_dl"] = np.clip(rng.normal(13.8, 1.3), 11.2, 16.8)
            rec["neutrophil_percent"] = np.clip(rng.normal(60, 7), 42, 75)
            rec["lymphocyte_percent"] = np.clip(rng.normal(32, 6), 20, 48)
            rec["crp_mg_l"] = np.clip(rng.normal(3.2, 2.4), 0.2, 12.0)
            rec["procalcitonin_ng_ml"] = np.clip(rng.normal(0.06, 0.04), 0.01, 0.22)

            # Liver: completely normal
            rec["alt_u_l"] = np.clip(rng.normal(24, 8), 10, 48)
            rec["ast_u_l"] = np.clip(rng.normal(26, 8), 10, 50)
            rec["bilirubin_mg_dl"] = np.clip(rng.normal(0.7, 0.25), 0.2, 1.4)

            # Diagnostic tests: negative or not performed
            rec["dengue_ns1_result"] = rng.choice([-1, 0], p=[0.30, 0.70])
            rec["malaria_rapid_test_result"] = rng.choice([-1, 0], p=[0.30, 0.70])
            rec["typhoid_culture_result"] = rng.choice([-1, 0], p=[0.35, 0.65])
            rec["tb_molecular_test_result"] = rng.choice([-1, 0], p=[0.40, 0.60])
            rec["covid_pcr_result"] = rng.choice([-1, 0], p=[0.30, 0.70])
            rec["hepatitis_b_surface_antigen_result"] = rng.choice([-1, 0], p=[0.35, 0.65])
            rec["hepatitis_b_anti_hbc_igm_result"] = rng.choice([-1, 0], p=[0.40, 0.60])

        rec["disease_pattern"] = disease_class
        records.append(rec)

    return pd.DataFrame(records)


def main():
    print("=" * 70)
    print("MediLens AI — Synthetic Dataset Generation")
    print(f"Random seed: {RANDOM_SEED}")
    print(f"Target classes ({len(CLASSES)}): {CLASSES}")
    print(f"Records per class: {RECORDS_PER_CLASS} (Total: {len(CLASSES) * RECORDS_PER_CLASS})")
    print("=" * 70)

    rng = np.random.default_rng(RANDOM_SEED)

    dfs = []
    for cls in CLASSES:
        df_cls = generate_class_data(cls, RECORDS_PER_CLASS, rng)
        dfs.append(df_cls)

    dataset = pd.concat(dfs, ignore_index=True)
    # Shuffle deterministically
    dataset = dataset.sample(frac=1.0, random_state=RANDOM_SEED).reset_index(drop=True)

    # Format numeric precision
    float_cols = [c for c, m in FEATURE_METADATA.items() if m["type"] == "float"]
    dataset[float_cols] = dataset[float_cols].round(2)

    int_cols = [c for c, m in FEATURE_METADATA.items() if m["type"] in ["binary", "categorical_test"]]
    dataset[int_cols] = dataset[int_cols].astype(int)

    # Directory resolution
    project_root = Path(__file__).resolve().parent.parent
    data_dir = project_root / "data" / "ground_truth"
    reports_dir = project_root / "reports"
    data_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    csv_path = data_dir / "communicable_disease_dataset.csv"
    dataset.to_csv(csv_path, index=False)
    print(f"[OK] Saved synthetic dataset to {csv_path} ({len(dataset)} rows, {dataset.shape[1]} columns)")

    # Data Quality Audits
    quality_report = {
        "dataset_name": "MediLens AI Synthetic Communicable Disease Dataset",
        "random_seed": RANDOM_SEED,
        "total_records": int(len(dataset)),
        "total_features": int(len(FEATURE_METADATA)),
        "target_column": "disease_pattern",
        "num_classes": len(CLASSES),
        "classes": CLASSES,
        "missing_values": int(dataset.isnull().sum().sum()),
        "duplicate_records": int(dataset.duplicated().sum()),
        "infinite_values": int(np.isinf(dataset[float_cols].to_numpy()).sum()),
        "class_counts": {k: int(v) for k, v in dataset["disease_pattern"].value_counts().to_dict().items()},
        "feature_summary": {},
    }

    # Range and type audit
    range_violations = []
    for feat, meta in FEATURE_METADATA.items():
        col = dataset[feat]
        min_val = float(col.min())
        max_val = float(col.max())
        expected_min = meta["min"]
        expected_max = meta["max"]

        if min_val < expected_min or max_val > expected_max:
            range_violations.append({
                "feature": feat,
                "observed_min": min_val,
                "observed_max": max_val,
                "expected_min": expected_min,
                "expected_max": expected_max,
            })

        quality_report["feature_summary"][feat] = {
            "group": meta["group"],
            "unit": meta["unit"],
            "type": meta["type"],
            "observed_min": min_val,
            "observed_max": max_val,
            "mean": round(float(col.mean()), 2),
            "std": round(float(col.std()), 2),
            "median": round(float(col.median()), 2),
        }

    quality_report["range_violations_count"] = len(range_violations)
    quality_report["range_violations"] = range_violations
    quality_report["validation_status"] = "PASSED" if (
        quality_report["missing_values"] == 0 and
        quality_report["duplicate_records"] == 0 and
        quality_report["infinite_values"] == 0 and
        quality_report["range_violations_count"] == 0 and
        quality_report["total_records"] >= 5600
    ) else "FAILED"

    quality_json_path = reports_dir / "dataset_quality.json"
    with open(quality_json_path, "w", encoding="utf-8") as f:
        json.dump(quality_report, f, indent=2)
    print(f"[OK] Saved quality report to {quality_json_path} (Status: {quality_report['validation_status']})")

    # Class distribution CSV
    dist_df = dataset["disease_pattern"].value_counts().reset_index()
    dist_df.columns = ["disease_pattern", "record_count"]
    dist_df["percentage"] = (dist_df["record_count"] / len(dataset) * 100).round(2)
    dist_csv_path = reports_dir / "class_distribution.csv"
    dist_df.to_csv(dist_csv_path, index=False)
    print(f"[OK] Saved class distribution to {dist_csv_path}")

    # Feature dictionary
    dict_path = project_root / "data" / "feature_dictionary.json"
    feature_dict = {
        "metadata": {
            "dataset_version": "1.0.0-synthetic",
            "seed": RANDOM_SEED,
            "track_a_features_count": len(TRACK_A_FEATURES),
            "track_b_features_count": len(TRACK_B_FEATURES),
            "total_classes": len(CLASSES),
            "classes": CLASSES,
            "disclaimer": "Artificially generated data for educational pattern classification research. Not clinical diagnostic rules."
        },
        "features": FEATURE_METADATA,
        "track_a_features": TRACK_A_FEATURES,
        "track_b_features": TRACK_B_FEATURES,
    }
    with open(dict_path, "w", encoding="utf-8") as f:
        json.dump(feature_dict, f, indent=2)
    print(f"[OK] Saved feature dictionary to {dict_path}")


if __name__ == "__main__":
    main()
