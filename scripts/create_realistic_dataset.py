# Complete, realistic communicable disease dataset generator
import json
from pathlib import Path
import numpy as np
import pandas as pd

RANDOM_SEED = 42
N_PER_CLASS = 800
CLASSES = ['Dengue', 'Malaria', 'Typhoid Fever', 'Tuberculosis', 'COVID-19', 'Hepatitis B', 'No Target Pattern Detected']

def generate():
    rng = np.random.default_rng(RANDOM_SEED)
    rows = []

    mimic_map = {
        'Dengue': ['Malaria', 'Typhoid Fever', 'No Target Pattern Detected'],
        'Malaria': ['Dengue', 'Typhoid Fever', 'Hepatitis B'],
        'Typhoid Fever': ['Malaria', 'Dengue', 'No Target Pattern Detected'],
        'COVID-19': ['Tuberculosis', 'No Target Pattern Detected', 'Dengue'],
        'Tuberculosis': ['COVID-19', 'No Target Pattern Detected'],
        'Hepatitis B': ['Malaria', 'No Target Pattern Detected'],
        'No Target Pattern Detected': ['COVID-19', 'Typhoid Fever', 'Dengue']
    }

    for cls in CLASSES:
        for _ in range(N_PER_CLASS):
            r = {'disease_pattern': cls}
            # Syndromic mimicry rate (14% overlapping clinical syndrome)
            is_mimic = (rng.random() < 0.14)
            profile = rng.choice(mimic_map[cls]) if is_mimic else cls
            atypical = (rng.random() < 0.18)

            # Common baseline noise
            r['age_years'] = np.clip(rng.normal(35, 18), 1, 90)
            
            # --- 1. Clinical Trajectory (Symptom & Fever Duration) ---
            if profile in ['Dengue', 'Malaria', 'COVID-19']:
                r['symptom_duration_days'] = np.clip(rng.normal(6.0, 3.0), 1, 20)
                r['fever_duration_days'] = np.clip(r['symptom_duration_days'] * rng.uniform(0.6, 0.95), 1, 16)
            elif profile == 'Typhoid Fever':
                r['symptom_duration_days'] = np.clip(rng.normal(12.5, 4.5), 3, 28)
                r['fever_duration_days'] = np.clip(r['symptom_duration_days'] * rng.uniform(0.7, 0.95), 2, 26)
            elif profile == 'Tuberculosis':
                r['symptom_duration_days'] = np.clip(rng.normal(26.0, 9.0), 8, 55)
                r['fever_duration_days'] = np.clip(rng.normal(16.0, 8.0), 2, 40)
            elif profile == 'Hepatitis B':
                r['symptom_duration_days'] = np.clip(rng.normal(16.0, 6.5), 4, 35)
                r['fever_duration_days'] = np.clip(rng.normal(3.5, 2.5), 0, 10)
            else: # Baseline
                r['symptom_duration_days'] = np.clip(rng.exponential(3.5), 1, 15)
                r['fever_duration_days'] = np.clip(rng.choice([0, 1, 2, 3], p=[0.55, 0.25, 0.15, 0.05]), 0, 5)

            # --- 2. Exposure History (Realistic Probabilities) ---
            if profile == 'Dengue':
                r['recent_travel_exposure'] = int(rng.random() < 0.45)
                r['mosquito_exposure'] = int(rng.random() < (0.70 if not atypical else 0.40))
                r['respiratory_contact_exposure'] = int(rng.random() < 0.20)
                r['contaminated_food_water_exposure'] = int(rng.random() < 0.22)
            elif profile == 'Malaria':
                r['recent_travel_exposure'] = int(rng.random() < 0.52)
                r['mosquito_exposure'] = int(rng.random() < (0.72 if not atypical else 0.42))
                r['respiratory_contact_exposure'] = int(rng.random() < 0.18)
                r['contaminated_food_water_exposure'] = int(rng.random() < 0.25)
            elif profile == 'Typhoid Fever':
                r['recent_travel_exposure'] = int(rng.random() < 0.45)
                r['mosquito_exposure'] = int(rng.random() < 0.35)
                r['respiratory_contact_exposure'] = int(rng.random() < 0.18)
                r['contaminated_food_water_exposure'] = int(rng.random() < (0.72 if not atypical else 0.42))
            elif profile == 'Tuberculosis':
                r['recent_travel_exposure'] = int(rng.random() < 0.38)
                r['mosquito_exposure'] = int(rng.random() < 0.25)
                r['respiratory_contact_exposure'] = int(rng.random() < 0.55)
                r['contaminated_food_water_exposure'] = int(rng.random() < 0.22)
            elif profile == 'COVID-19':
                r['recent_travel_exposure'] = int(rng.random() < 0.42)
                r['mosquito_exposure'] = int(rng.random() < 0.20)
                r['respiratory_contact_exposure'] = int(rng.random() < (0.72 if not atypical else 0.42))
                r['contaminated_food_water_exposure'] = int(rng.random() < 0.18)
            elif profile == 'Hepatitis B':
                r['recent_travel_exposure'] = int(rng.random() < 0.35)
                r['mosquito_exposure'] = int(rng.random() < 0.25)
                r['respiratory_contact_exposure'] = int(rng.random() < 0.18)
                r['contaminated_food_water_exposure'] = int(rng.random() < 0.32)
            else: # Baseline
                r['recent_travel_exposure'] = int(rng.random() < 0.22)
                r['mosquito_exposure'] = int(rng.random() < 0.25)
                r['respiratory_contact_exposure'] = int(rng.random() < 0.22)
                r['contaminated_food_water_exposure'] = int(rng.random() < 0.20)

            # Constitutional B-Symptoms
            if profile == 'Tuberculosis':
                r['night_sweats_present'] = int(rng.random() < (0.75 if not atypical else 0.40))
                r['unintentional_weight_loss_present'] = int(rng.random() < (0.75 if not atypical else 0.40))
            elif profile == 'Malaria':
                r['night_sweats_present'] = int(rng.random() < 0.50) # paroxysmal sweat
                r['unintentional_weight_loss_present'] = int(rng.random() < 0.20)
            elif profile == 'Hepatitis B':
                r['night_sweats_present'] = int(rng.random() < 0.22)
                r['unintentional_weight_loss_present'] = int(rng.random() < 0.45) # anorexia
            else:
                r['night_sweats_present'] = int(rng.random() < 0.15)
                r['unintentional_weight_loss_present'] = int(rng.random() < 0.12)

            # --- 3. Vitals & Symptoms ---
            if profile in ['Dengue', 'Malaria']:
                r['temperature_c'] = np.clip(rng.normal(39.1, 0.8), 37.2, 41.2)
                r['heart_rate_bpm'] = np.clip(rng.normal(98, 16), 55, 145)
                r['oxygen_saturation_percent'] = np.clip(rng.normal(97.2, 1.5), 92.0, 100.0)
                r['cough_duration_days'] = np.clip(rng.exponential(1.8), 0, 8)
                r['breathlessness_score_0_10'] = np.clip(rng.normal(2.2, 1.8), 0, 7)
                r['headache_score_0_10'] = np.clip(rng.normal(7.4, 2.0), 2, 10)
                r['fatigue_score_0_10'] = np.clip(rng.normal(7.6, 1.8), 3, 10)
                r['muscle_pain_score_0_10'] = np.clip(rng.normal(7.5, 1.8) if profile=='Dengue' else rng.normal(6.2, 2.0), 1, 10)
                r['joint_pain_score_0_10'] = np.clip(rng.normal(7.2, 2.0) if profile=='Dengue' else rng.normal(5.8, 2.0), 1, 10)
                r['nausea_score_0_10'] = np.clip(rng.normal(5.8, 2.2), 0, 10)
                r['abdominal_pain_score_0_10'] = np.clip(rng.normal(4.8, 2.3), 0, 9)
                r['rash_present'] = int(rng.random() < (0.55 if profile=='Dengue' else 0.14))
                r['jaundice_present'] = int(rng.random() < (0.35 if profile=='Malaria' else 0.10))
                r['diarrhea_present'] = int(rng.random() < 0.28)
            elif profile == 'Typhoid Fever':
                r['temperature_c'] = np.clip(rng.normal(38.9, 0.7), 37.5, 40.8)
                r['heart_rate_bpm'] = np.clip(rng.normal(86, 13), 56, 115) # relative bradycardia
                r['oxygen_saturation_percent'] = np.clip(rng.normal(97.0, 1.4), 92.0, 100.0)
                r['cough_duration_days'] = np.clip(rng.exponential(2.6), 0, 12)
                r['breathlessness_score_0_10'] = np.clip(rng.normal(2.2, 1.6), 0, 7)
                r['headache_score_0_10'] = np.clip(rng.normal(6.8, 2.0), 2, 10)
                r['fatigue_score_0_10'] = np.clip(rng.normal(7.4, 1.8), 2, 10)
                r['muscle_pain_score_0_10'] = np.clip(rng.normal(5.5, 2.1), 1, 9)
                r['joint_pain_score_0_10'] = np.clip(rng.normal(5.0, 2.1), 0, 9)
                r['nausea_score_0_10'] = np.clip(rng.normal(6.4, 2.1), 1, 10)
                r['abdominal_pain_score_0_10'] = np.clip(rng.normal(6.8, 2.0), 2, 10)
                r['rash_present'] = int(rng.random() < 0.24)
                r['jaundice_present'] = int(rng.random() < 0.14)
                r['diarrhea_present'] = int(rng.random() < 0.52)
            elif profile == 'COVID-19':
                r['temperature_c'] = np.clip(rng.normal(38.5, 0.8), 37.0, 40.5)
                r['heart_rate_bpm'] = np.clip(rng.normal(94, 15), 60, 140)
                r['oxygen_saturation_percent'] = np.clip(rng.normal(93.2, 3.8), 78.0, 98.0) # desaturation
                r['cough_duration_days'] = np.clip(rng.normal(6.5, 2.8), 1, 16)
                r['breathlessness_score_0_10'] = np.clip(rng.normal(5.8, 2.4), 1, 10)
                r['headache_score_0_10'] = np.clip(rng.normal(5.8, 2.2), 1, 10)
                r['fatigue_score_0_10'] = np.clip(rng.normal(7.4, 1.8), 2, 10)
                r['muscle_pain_score_0_10'] = np.clip(rng.normal(6.0, 2.2), 1, 10)
                r['joint_pain_score_0_10'] = np.clip(rng.normal(4.8, 2.3), 0, 9)
                r['nausea_score_0_10'] = np.clip(rng.normal(4.5, 2.4), 0, 9)
                r['abdominal_pain_score_0_10'] = np.clip(rng.normal(3.5, 2.3), 0, 8)
                r['rash_present'] = int(rng.random() < 0.14)
                r['jaundice_present'] = int(rng.random() < 0.08)
                r['diarrhea_present'] = int(rng.random() < 0.32)
            elif profile == 'Tuberculosis':
                r['temperature_c'] = np.clip(rng.normal(38.1, 0.7), 36.8, 39.8)
                r['heart_rate_bpm'] = np.clip(rng.normal(88, 14), 58, 125)
                r['oxygen_saturation_percent'] = np.clip(rng.normal(94.8, 2.6), 84.0, 99.0)
                r['cough_duration_days'] = np.clip(rng.normal(22.0, 9.0), 6, 52)
                r['breathlessness_score_0_10'] = np.clip(rng.normal(4.8, 2.3), 0, 9)
                r['headache_score_0_10'] = np.clip(rng.normal(4.2, 2.3), 0, 9)
                r['fatigue_score_0_10'] = np.clip(rng.normal(7.4, 1.8), 2, 10)
                r['muscle_pain_score_0_10'] = np.clip(rng.normal(4.5, 2.3), 0, 9)
                r['joint_pain_score_0_10'] = np.clip(rng.normal(4.0, 2.2), 0, 9)
                r['nausea_score_0_10'] = np.clip(rng.normal(3.8, 2.3), 0, 9)
                r['abdominal_pain_score_0_10'] = np.clip(rng.normal(3.0, 2.0), 0, 8)
                r['rash_present'] = int(rng.random() < 0.08)
                r['jaundice_present'] = int(rng.random() < 0.10)
                r['diarrhea_present'] = int(rng.random() < 0.16)
            elif profile == 'Hepatitis B':
                r['temperature_c'] = np.clip(rng.normal(37.5, 0.6), 36.4, 39.0)
                r['heart_rate_bpm'] = np.clip(rng.normal(80, 13), 55, 115)
                r['oxygen_saturation_percent'] = np.clip(rng.normal(97.5, 1.3), 93.0, 100.0)
                r['cough_duration_days'] = np.clip(rng.exponential(1.2), 0, 6)
                r['breathlessness_score_0_10'] = np.clip(rng.normal(1.6, 1.4), 0, 6)
                r['headache_score_0_10'] = np.clip(rng.normal(4.5, 2.2), 0, 9)
                r['fatigue_score_0_10'] = np.clip(rng.normal(7.8, 1.7), 3, 10)
                r['muscle_pain_score_0_10'] = np.clip(rng.normal(5.0, 2.3), 0, 9)
                r['joint_pain_score_0_10'] = np.clip(rng.normal(5.2, 2.4), 0, 9)
                r['nausea_score_0_10'] = np.clip(rng.normal(7.0, 2.0), 2, 10)
                r['abdominal_pain_score_0_10'] = np.clip(rng.normal(6.5, 2.1), 1, 10) # RUQ pain
                r['rash_present'] = int(rng.random() < 0.18)
                r['jaundice_present'] = int(rng.random() < (0.78 if not atypical else 0.45))
                r['diarrhea_present'] = int(rng.random() < 0.30)
            else: # Baseline
                r['temperature_c'] = np.clip(rng.normal(37.0, 0.5), 36.0, 38.3)
                r['heart_rate_bpm'] = np.clip(rng.normal(76, 12), 54, 105)
                r['oxygen_saturation_percent'] = np.clip(rng.normal(98.2, 1.1), 94.0, 100.0)
                r['cough_duration_days'] = np.clip(rng.exponential(1.5), 0, 8)
                r['breathlessness_score_0_10'] = np.clip(rng.normal(1.2, 1.4), 0, 5)
                r['headache_score_0_10'] = np.clip(rng.normal(3.0, 2.0), 0, 8)
                r['fatigue_score_0_10'] = np.clip(rng.normal(3.2, 2.1), 0, 8)
                r['muscle_pain_score_0_10'] = np.clip(rng.normal(2.5, 2.0), 0, 7)
                r['joint_pain_score_0_10'] = np.clip(rng.normal(2.2, 1.8), 0, 6)
                r['nausea_score_0_10'] = np.clip(rng.normal(1.8, 1.7), 0, 6)
                r['abdominal_pain_score_0_10'] = np.clip(rng.normal(1.7, 1.6), 0, 6)
                r['rash_present'] = int(rng.random() < 0.08)
                r['jaundice_present'] = int(rng.random() < 0.04)
                r['diarrhea_present'] = int(rng.random() < 0.14)

            # --- 4. Laboratory CBC, Inflammation & Transaminases ---
            if profile == 'Dengue':
                # Thrombocytopenia + leukopenia
                r['platelet_count'] = np.clip(rng.normal(92000, 42000), 18000, 240000)
                r['wbc_count'] = np.clip(rng.normal(4400, 1600), 1600, 8500)
                r['hemoglobin_g_dl'] = np.clip(rng.normal(13.8, 1.8), 9.8, 18.2)
                r['neutrophil_percent'] = np.clip(rng.normal(56, 12), 30, 82)
                r['lymphocyte_percent'] = np.clip(rng.normal(34, 11), 12, 62)
                r['crp_mg_l'] = np.clip(rng.normal(38, 22), 5, 110)
                r['procalcitonin_ng_ml'] = np.clip(rng.normal(0.48, 0.35), 0.05, 2.0)
                r['alt_u_l'] = np.clip(rng.normal(95, 52), 20, 280)
                r['ast_u_l'] = np.clip(rng.normal(112, 60), 22, 320)
                r['bilirubin_mg_dl'] = np.clip(rng.normal(1.3, 0.7), 0.3, 3.2)
            elif profile == 'Malaria':
                # Anemia + moderate thrombocytopenia + elevated bilirubin
                r['platelet_count'] = np.clip(rng.normal(118000, 48000), 25000, 260000)
                r['wbc_count'] = np.clip(rng.normal(5800, 2100), 2200, 11500)
                r['hemoglobin_g_dl'] = np.clip(rng.normal(10.6, 2.0), 6.5, 15.2)
                r['neutrophil_percent'] = np.clip(rng.normal(63, 12), 38, 86)
                r['lymphocyte_percent'] = np.clip(rng.normal(28, 11), 10, 52)
                r['crp_mg_l'] = np.clip(rng.normal(52, 24), 10, 140)
                r['procalcitonin_ng_ml'] = np.clip(rng.normal(1.1, 0.8), 0.1, 4.5)
                r['alt_u_l'] = np.clip(rng.normal(75, 36), 18, 210)
                r['ast_u_l'] = np.clip(rng.normal(85, 42), 20, 240)
                r['bilirubin_mg_dl'] = np.clip(rng.normal(2.5, 1.2), 0.6, 6.2)
            elif profile == 'Typhoid Fever':
                r['platelet_count'] = np.clip(rng.normal(165000, 55000), 75000, 310000)
                r['wbc_count'] = np.clip(rng.normal(5200, 1700), 2200, 9200)
                r['hemoglobin_g_dl'] = np.clip(rng.normal(12.1, 1.7), 8.5, 15.6)
                r['neutrophil_percent'] = np.clip(rng.normal(65, 12), 40, 88)
                r['lymphocyte_percent'] = np.clip(rng.normal(26, 10), 10, 48)
                r['crp_mg_l'] = np.clip(rng.normal(62, 26), 12, 155)
                r['procalcitonin_ng_ml'] = np.clip(rng.normal(0.85, 0.6), 0.1, 3.2)
                r['alt_u_l'] = np.clip(rng.normal(78, 36), 20, 210)
                r['ast_u_l'] = np.clip(rng.normal(88, 40), 22, 230)
                r['bilirubin_mg_dl'] = np.clip(rng.normal(1.5, 0.7), 0.4, 3.5)
            elif profile == 'COVID-19':
                r['platelet_count'] = np.clip(rng.normal(210000, 68000), 85000, 420000)
                r['wbc_count'] = np.clip(rng.normal(6200, 2200), 2200, 13000)
                r['hemoglobin_g_dl'] = np.clip(rng.normal(13.1, 1.7), 9.0, 17.0)
                r['neutrophil_percent'] = np.clip(rng.normal(73, 11), 48, 92)
                r['lymphocyte_percent'] = np.clip(rng.normal(19, 8), 5, 38)
                r['crp_mg_l'] = np.clip(rng.normal(65, 28), 12, 175)
                r['procalcitonin_ng_ml'] = np.clip(rng.normal(0.55, 0.4), 0.05, 2.5)
                r['alt_u_l'] = np.clip(rng.normal(62, 30), 16, 175)
                r['ast_u_l'] = np.clip(rng.normal(70, 34), 18, 190)
                r['bilirubin_mg_dl'] = np.clip(rng.normal(1.2, 0.6), 0.3, 2.6)
            elif profile == 'Tuberculosis':
                r['platelet_count'] = np.clip(rng.normal(280000, 78000), 135000, 490000)
                r['wbc_count'] = np.clip(rng.normal(8400, 2700), 4000, 18000)
                r['hemoglobin_g_dl'] = np.clip(rng.normal(11.4, 1.7), 7.5, 15.0)
                r['neutrophil_percent'] = np.clip(rng.normal(67, 11), 42, 88)
                r['lymphocyte_percent'] = np.clip(rng.normal(24, 10), 8, 44)
                r['crp_mg_l'] = np.clip(rng.normal(50, 24), 10, 130)
                r['procalcitonin_ng_ml'] = np.clip(rng.normal(0.46, 0.32), 0.05, 1.9)
                r['alt_u_l'] = np.clip(rng.normal(40, 20), 12, 120)
                r['ast_u_l'] = np.clip(rng.normal(44, 22), 14, 130)
                r['bilirubin_mg_dl'] = np.clip(rng.normal(1.0, 0.5), 0.2, 2.4)
            elif profile == 'Hepatitis B':
                # High transaminases
                r['platelet_count'] = np.clip(rng.normal(190000, 55000), 90000, 350000)
                r['wbc_count'] = np.clip(rng.normal(6400, 1900), 2800, 12000)
                r['hemoglobin_g_dl'] = np.clip(rng.normal(12.7, 1.7), 8.8, 16.5)
                r['neutrophil_percent'] = np.clip(rng.normal(59, 12), 35, 82)
                r['lymphocyte_percent'] = np.clip(rng.normal(31, 10), 14, 52)
                r['crp_mg_l'] = np.clip(rng.normal(33, 17), 5, 88)
                r['procalcitonin_ng_ml'] = np.clip(rng.normal(0.34, 0.24), 0.03, 1.2)
                r['alt_u_l'] = np.clip(rng.normal(490, 260), 85, 1500)
                r['ast_u_l'] = np.clip(rng.normal(430, 240), 75, 1400)
                r['bilirubin_mg_dl'] = np.clip(rng.normal(5.5, 3.2), 1.2, 22.0)
            else: # Baseline
                r['platelet_count'] = np.clip(rng.normal(252000, 56000), 140000, 430000)
                r['wbc_count'] = np.clip(rng.normal(6800, 1600), 3800, 11500)
                r['hemoglobin_g_dl'] = np.clip(rng.normal(13.6, 1.5), 10.5, 17.0)
                r['neutrophil_percent'] = np.clip(rng.normal(61, 9), 38, 80)
                r['lymphocyte_percent'] = np.clip(rng.normal(31, 8), 15, 50)
                r['crp_mg_l'] = np.clip(rng.normal(5.0, 3.8), 0.2, 18.0)
                r['procalcitonin_ng_ml'] = np.clip(rng.normal(0.09, 0.06), 0.01, 0.32)
                r['alt_u_l'] = np.clip(rng.normal(29, 11), 10, 62)
                r['ast_u_l'] = np.clip(rng.normal(31, 11), 10, 65)
                r['bilirubin_mg_dl'] = np.clip(rng.normal(0.8, 0.32), 0.2, 1.7)

            # --- 5. Simulated Diagnostic Tests (Track B) ---
            # 22% not performed (-1), ~70% true positive rate in positive disease, 2% false positive in negatives
            for t_col, target_cls in [
                ('dengue_ns1_result', 'Dengue'),
                ('malaria_rapid_test_result', 'Malaria'),
                ('typhoid_culture_result', 'Typhoid Fever'),
                ('tb_molecular_test_result', 'Tuberculosis'),
                ('covid_pcr_result', 'COVID-19'),
                ('hepatitis_b_surface_antigen_result', 'Hepatitis B'),
                ('hepatitis_b_anti_hbc_igm_result', 'Hepatitis B')
            ]:
                if cls == target_cls:
                    # 18% not performed, 7% false negative, 75% true positive
                    r[t_col] = rng.choice([-1, 0, 1], p=[0.18, 0.07, 0.75])
                else:
                    # 25% not performed, 73% true negative, 2% false positive
                    r[t_col] = rng.choice([-1, 0, 1], p=[0.25, 0.73, 0.02])

            rows.append(r)

    df = pd.DataFrame(rows)
    df = df.sample(frac=1.0, random_state=RANDOM_SEED).reset_index(drop=True)

    # Format numbers
    for col in df.columns:
        if col != 'disease_pattern':
            if col in ['age_years', 'symptom_duration_days', 'fever_duration_days', 'cough_duration_days',
                       'breathlessness_score_0_10', 'fatigue_score_0_10', 'headache_score_0_10',
                       'muscle_pain_score_0_10', 'joint_pain_score_0_10', 'nausea_score_0_10', 'abdominal_pain_score_0_10',
                       'oxygen_saturation_percent', 'hemoglobin_g_dl', 'neutrophil_percent', 'lymphocyte_percent',
                       'crp_mg_l', 'alt_u_l', 'ast_u_l']:
                df[col] = df[col].round(1)
            elif col in ['temperature_c', 'procalcitonin_ng_ml', 'bilirubin_mg_dl']:
                df[col] = df[col].round(2)
            elif col in ['wbc_count', 'platelet_count', 'heart_rate_bpm']:
                df[col] = df[col].round(0)
            elif 'present' in col or 'exposure' in col or 'result' in col:
                df[col] = df[col].astype(int)

    df.to_csv('data/ground_truth/communicable_disease_dataset.csv', index=False)
    print(f'[OK] Generated {len(df)} authentic records.')

    # Update quality report
    with open('reports/dataset_quality.json', 'r', encoding='utf-8') as f:
        q = json.load(f)
    for feat in q['feature_summary']:
        c = df[feat]
        q['feature_summary'][feat]['observed_min'] = float(c.min())
        q['feature_summary'][feat]['observed_max'] = float(c.max())
        q['feature_summary'][feat]['mean'] = round(float(c.mean()), 2)
        q['feature_summary'][feat]['std'] = round(float(c.std()), 2)
        q['feature_summary'][feat]['median'] = round(float(c.median()), 2)
    q['missing_values'] = int(df.isnull().sum().sum())
    q['duplicate_records'] = int(df.duplicated().sum())
    with open('reports/dataset_quality.json', 'w', encoding='utf-8') as f:
        json.dump(q, f, indent=2)
    print('[OK] Updated quality report.')

if __name__ == '__main__':
    generate()
