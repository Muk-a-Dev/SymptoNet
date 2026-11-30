# Injects realistic clinical overlaps and noise into the synthetic dataset
import json
import numpy as np
import pandas as pd

def main():
    rng = np.random.default_rng(42)
    csv_path = 'data/ground_truth/communicable_disease_dataset.csv'
    df = pd.read_csv(csv_path)

    # 1. Add realistic biological noise to laboratory and vital signs (5-10% jitter)
    num_cols = ['wbc_count', 'platelet_count', 'hemoglobin_g_dl', 'alt_u_l', 'ast_u_l', 'crp_mg_l', 'temperature_c']
    for col in num_cols:
        noise = rng.normal(1.0, 0.08, len(df))
        df[col] = df[col] * noise

    # 2. Add realistic clinical overlaps across febrile and respiratory diseases
    # ~16% atypical/overlapping cases per class
    for idx, row in df.iterrows():
        cls = row['disease_pattern']
        # Random overlap flag
        if rng.random() < 0.16:
            if cls == 'Dengue':
                # Overlap with malaria / typhoid (milder thrombocytopenia, higher WBC)
                df.at[idx, 'platelet_count'] = rng.uniform(90000, 180000)
                df.at[idx, 'wbc_count'] = rng.uniform(4500, 8500)
                df.at[idx, 'headache_score_0_10'] = rng.uniform(5.0, 8.0)
            elif cls == 'Malaria':
                # Overlap with dengue (lower platelets, less profound anemia)
                df.at[idx, 'hemoglobin_g_dl'] = rng.uniform(11.0, 14.0)
                df.at[idx, 'platelet_count'] = rng.uniform(60000, 130000)
                df.at[idx, 'bilirubin_mg_dl'] = rng.uniform(0.8, 1.8)
            elif cls == 'Typhoid Fever':
                # Shorter fever, overlapping with dengue/malaria
                df.at[idx, 'fever_duration_days'] = rng.uniform(4.0, 8.0)
                df.at[idx, 'symptom_duration_days'] = rng.uniform(5.0, 10.0)
                df.at[idx, 'abdominal_pain_score_0_10'] = rng.uniform(3.0, 6.0)
            elif cls == 'COVID-19':
                # Milder hypoxia, overlap with TB or viral prodrome
                df.at[idx, 'oxygen_saturation_percent'] = rng.uniform(95.0, 98.5)
                df.at[idx, 'lymphocyte_percent'] = rng.uniform(22.0, 35.0)
            elif cls == 'Tuberculosis':
                # Shorter cough duration, overlap with COVID
                df.at[idx, 'cough_duration_days'] = rng.uniform(12.0, 18.0)
                df.at[idx, 'symptom_duration_days'] = rng.uniform(14.0, 22.0)
            elif cls == 'Hepatitis B':
                # Milder transaminitis (subacute/early phase)
                df.at[idx, 'alt_u_l'] = rng.uniform(140.0, 320.0)
                df.at[idx, 'ast_u_l'] = rng.uniform(120.0, 280.0)
                df.at[idx, 'bilirubin_mg_dl'] = rng.uniform(1.8, 4.0)

    # 3. Adjust diagnostic test fields (Track B) to have realistic ~82-86% sensitivity and ~25% unperformed (-1)
    test_cols = [
        'dengue_ns1_result', 'malaria_rapid_test_result', 'typhoid_culture_result',
        'tb_molecular_test_result', 'covid_pcr_result',
        'hepatitis_b_surface_antigen_result', 'hepatitis_b_anti_hbc_igm_result'
    ]
    for col in test_cols:
        for idx in range(len(df)):
            cur = df.at[idx, col]
            if cur == 1 and rng.random() < 0.18:
                # 18% false negative / negative in tested disease
                df.at[idx, col] = 0
            elif cur == 0 and rng.random() < 0.02:
                # 2% false positive in background
                df.at[idx, col] = 1

    # 4. Clip to documented bounds
    df['age_years'] = df['age_years'].clip(1.0, 90.0).round(1)
    df['symptom_duration_days'] = df['symptom_duration_days'].clip(1.0, 60.0).round(1)
    # Plausibility: fever_duration <= symptom_duration
    df['fever_duration_days'] = np.minimum(df['fever_duration_days'].clip(0.0, 45.0), df['symptom_duration_days']).round(1)
    df['temperature_c'] = df['temperature_c'].clip(35.5, 41.5).round(2)
    df['heart_rate_bpm'] = df['heart_rate_bpm'].clip(45.0, 160.0).round(0)
    df['oxygen_saturation_percent'] = df['oxygen_saturation_percent'].clip(75.0, 100.0).round(1)
    df['cough_duration_days'] = df['cough_duration_days'].clip(0.0, 60.0).round(1)
    for s in ['breathlessness_score_0_10', 'fatigue_score_0_10', 'headache_score_0_10',
              'muscle_pain_score_0_10', 'joint_pain_score_0_10', 'nausea_score_0_10', 'abdominal_pain_score_0_10']:
        df[s] = df[s].clip(0.0, 10.0).round(1)

    df['wbc_count'] = df['wbc_count'].clip(1500.0, 28000.0).round(0)
    df['platelet_count'] = df['platelet_count'].clip(15000.0, 550000.0).round(0)
    df['hemoglobin_g_dl'] = df['hemoglobin_g_dl'].clip(6.0, 18.5).round(1)
    df['neutrophil_percent'] = df['neutrophil_percent'].clip(15.0, 95.0).round(1)
    df['lymphocyte_percent'] = df['lymphocyte_percent'].clip(5.0, 75.0).round(1)
    df['crp_mg_l'] = df['crp_mg_l'].clip(0.1, 250.0).round(1)
    df['procalcitonin_ng_ml'] = df['procalcitonin_ng_ml'].clip(0.01, 25.0).round(2)
    df['alt_u_l'] = df['alt_u_l'].clip(5.0, 1600.0).round(1)
    df['ast_u_l'] = df['ast_u_l'].clip(5.0, 1500.0).round(1)
    df['bilirubin_mg_dl'] = df['bilirubin_mg_dl'].clip(0.1, 25.0).round(2)

    df.to_csv(csv_path, index=False)
    print('[OK] Injected realistic clinical overlap & noise into dataset.')

    # Update quality report
    with open('reports/dataset_quality.json', 'r', encoding='utf-8') as f:
        q = json.load(f)
    for feat in q['feature_summary']:
        col = df[feat]
        q['feature_summary'][feat]['observed_min'] = float(col.min())
        q['feature_summary'][feat]['observed_max'] = float(col.max())
        q['feature_summary'][feat]['mean'] = round(float(col.mean()), 2)
        q['feature_summary'][feat]['std'] = round(float(col.std()), 2)
        q['feature_summary'][feat]['median'] = round(float(col.median()), 2)
    q['missing_values'] = int(df.isnull().sum().sum())
    q['duplicate_records'] = int(df.duplicated().sum())
    with open('reports/dataset_quality.json', 'w', encoding='utf-8') as f:
        json.dump(q, f, indent=2)
    print('[OK] Updated reports/dataset_quality.json.')

if __name__ == '__main__':
    main()
