// Example inputs for the prediction form. Values are illustrative, not real patients.

export const PRESETS = {
  dengue: {
    label: 'Dengue',
    data: {
      age_years: 26, symptom_duration_days: 4, fever_duration_days: 3, recent_travel_exposure: 1, mosquito_exposure: 1,
      respiratory_contact_exposure: 0, contaminated_food_water_exposure: 0, night_sweats_present: 0, unintentional_weight_loss_present: 0,
      temperature_c: 39.6, heart_rate_bpm: 102, oxygen_saturation_percent: 98, cough_duration_days: 1,
      breathlessness_score_0_10: 1, fatigue_score_0_10: 8, headache_score_0_10: 9, muscle_pain_score_0_10: 9, joint_pain_score_0_10: 8,
      nausea_score_0_10: 6, abdominal_pain_score_0_10: 5, rash_present: 1, jaundice_present: 0, diarrhea_present: 0,
      wbc_count: 2800, platelet_count: 45000, hemoglobin_g_dl: 14.8, neutrophil_percent: 52, lymphocyte_percent: 38,
      crp_mg_l: 25, procalcitonin_ng_ml: 0.35, alt_u_l: 95, ast_u_l: 120, bilirubin_mg_dl: 1.0,
      dengue_ns1_result: 1, malaria_rapid_test_result: -1, typhoid_culture_result: -1, tb_molecular_test_result: -1,
      covid_pcr_result: -1, hepatitis_b_surface_antigen_result: -1, hepatitis_b_anti_hbc_igm_result: -1
    }
  },
  malaria: {
    label: 'Malaria',
    data: {
      age_years: 32, symptom_duration_days: 6, fever_duration_days: 5, recent_travel_exposure: 1, mosquito_exposure: 1,
      respiratory_contact_exposure: 0, contaminated_food_water_exposure: 0, night_sweats_present: 1, unintentional_weight_loss_present: 0,
      temperature_c: 39.8, heart_rate_bpm: 108, oxygen_saturation_percent: 97, cough_duration_days: 1,
      breathlessness_score_0_10: 2, fatigue_score_0_10: 9, headache_score_0_10: 8, muscle_pain_score_0_10: 6, joint_pain_score_0_10: 6,
      nausea_score_0_10: 7, abdominal_pain_score_0_10: 4, rash_present: 0, jaundice_present: 1, diarrhea_present: 0,
      wbc_count: 5100, platelet_count: 85000, hemoglobin_g_dl: 9.2, neutrophil_percent: 68, lymphocyte_percent: 24,
      crp_mg_l: 65, procalcitonin_ng_ml: 1.4, alt_u_l: 68, ast_u_l: 78, bilirubin_mg_dl: 2.8,
      dengue_ns1_result: -1, malaria_rapid_test_result: 1, typhoid_culture_result: -1, tb_molecular_test_result: -1,
      covid_pcr_result: -1, hepatitis_b_surface_antigen_result: -1, hepatitis_b_anti_hbc_igm_result: -1
    }
  },
  typhoid: {
    label: 'Typhoid',
    data: {
      age_years: 22, symptom_duration_days: 14, fever_duration_days: 12, recent_travel_exposure: 0, mosquito_exposure: 0,
      respiratory_contact_exposure: 0, contaminated_food_water_exposure: 1, night_sweats_present: 0, unintentional_weight_loss_present: 0,
      temperature_c: 39.4, heart_rate_bpm: 78, oxygen_saturation_percent: 97, cough_duration_days: 2,
      breathlessness_score_0_10: 1, fatigue_score_0_10: 8, headache_score_0_10: 8, muscle_pain_score_0_10: 5, joint_pain_score_0_10: 4,
      nausea_score_0_10: 7, abdominal_pain_score_0_10: 8, rash_present: 0, jaundice_present: 0, diarrhea_present: 1,
      wbc_count: 4200, platelet_count: 165000, hemoglobin_g_dl: 12.0, neutrophil_percent: 70, lymphocyte_percent: 22,
      crp_mg_l: 72, procalcitonin_ng_ml: 0.9, alt_u_l: 80, ast_u_l: 92, bilirubin_mg_dl: 1.3,
      dengue_ns1_result: -1, malaria_rapid_test_result: -1, typhoid_culture_result: 1, tb_molecular_test_result: -1,
      covid_pcr_result: -1, hepatitis_b_surface_antigen_result: -1, hepatitis_b_anti_hbc_igm_result: -1
    }
  },
  tb: {
    label: 'TB',
    data: {
      age_years: 45, symptom_duration_days: 35, fever_duration_days: 24, recent_travel_exposure: 0, mosquito_exposure: 0,
      respiratory_contact_exposure: 1, contaminated_food_water_exposure: 0, night_sweats_present: 1, unintentional_weight_loss_present: 1,
      temperature_c: 38.3, heart_rate_bpm: 86, oxygen_saturation_percent: 94, cough_duration_days: 32,
      breathlessness_score_0_10: 6, fatigue_score_0_10: 8, headache_score_0_10: 3, muscle_pain_score_0_10: 4, joint_pain_score_0_10: 3,
      nausea_score_0_10: 3, abdominal_pain_score_0_10: 2, rash_present: 0, jaundice_present: 0, diarrhea_present: 0,
      wbc_count: 9400, platelet_count: 320000, hemoglobin_g_dl: 10.5, neutrophil_percent: 72, lymphocyte_percent: 19,
      crp_mg_l: 58, procalcitonin_ng_ml: 0.45, alt_u_l: 30, ast_u_l: 34, bilirubin_mg_dl: 0.8,
      dengue_ns1_result: -1, malaria_rapid_test_result: -1, typhoid_culture_result: -1, tb_molecular_test_result: 1,
      covid_pcr_result: -1, hepatitis_b_surface_antigen_result: -1, hepatitis_b_anti_hbc_igm_result: -1
    }
  },
  covid: {
    label: 'COVID-19',
    data: {
      age_years: 52, symptom_duration_days: 6, fever_duration_days: 5, recent_travel_exposure: 0, mosquito_exposure: 0,
      respiratory_contact_exposure: 1, contaminated_food_water_exposure: 0, night_sweats_present: 0, unintentional_weight_loss_present: 0,
      temperature_c: 38.9, heart_rate_bpm: 98, oxygen_saturation_percent: 90, cough_duration_days: 5,
      breathlessness_score_0_10: 7, fatigue_score_0_10: 8, headache_score_0_10: 6, muscle_pain_score_0_10: 7, joint_pain_score_0_10: 5,
      nausea_score_0_10: 4, abdominal_pain_score_0_10: 3, rash_present: 0, jaundice_present: 0, diarrhea_present: 0,
      wbc_count: 5600, platelet_count: 215000, hemoglobin_g_dl: 13.5, neutrophil_percent: 82, lymphocyte_percent: 12,
      crp_mg_l: 75, procalcitonin_ng_ml: 0.5, alt_u_l: 55, ast_u_l: 64, bilirubin_mg_dl: 1.0,
      dengue_ns1_result: -1, malaria_rapid_test_result: -1, typhoid_culture_result: -1, tb_molecular_test_result: -1,
      covid_pcr_result: 1, hepatitis_b_surface_antigen_result: -1, hepatitis_b_anti_hbc_igm_result: -1
    }
  },
  hepb: {
    label: 'Hep B',
    data: {
      age_years: 36, symptom_duration_days: 18, fever_duration_days: 2, recent_travel_exposure: 0, mosquito_exposure: 0,
      respiratory_contact_exposure: 0, contaminated_food_water_exposure: 0, night_sweats_present: 0, unintentional_weight_loss_present: 1,
      temperature_c: 37.3, heart_rate_bpm: 76, oxygen_saturation_percent: 98, cough_duration_days: 0,
      breathlessness_score_0_10: 1, fatigue_score_0_10: 9, headache_score_0_10: 4, muscle_pain_score_0_10: 4, joint_pain_score_0_10: 5,
      nausea_score_0_10: 8, abdominal_pain_score_0_10: 7, rash_present: 0, jaundice_present: 1, diarrhea_present: 0,
      wbc_count: 6100, platelet_count: 195000, hemoglobin_g_dl: 13.0, neutrophil_percent: 58, lymphocyte_percent: 32,
      crp_mg_l: 26, procalcitonin_ng_ml: 0.25, alt_u_l: 780, ast_u_l: 690, bilirubin_mg_dl: 8.5,
      dengue_ns1_result: -1, malaria_rapid_test_result: -1, typhoid_culture_result: -1, tb_molecular_test_result: -1,
      covid_pcr_result: -1, hepatitis_b_surface_antigen_result: 1, hepatitis_b_anti_hbc_igm_result: 1
    }
  },
  baseline: {
    label: 'Reference (no pattern)',
    data: {
      age_years: 30, symptom_duration_days: 2, fever_duration_days: 0, recent_travel_exposure: 0, mosquito_exposure: 0,
      respiratory_contact_exposure: 0, contaminated_food_water_exposure: 0, night_sweats_present: 0, unintentional_weight_loss_present: 0,
      temperature_c: 36.8, heart_rate_bpm: 72, oxygen_saturation_percent: 99, cough_duration_days: 0,
      breathlessness_score_0_10: 0, fatigue_score_0_10: 2, headache_score_0_10: 2, muscle_pain_score_0_10: 1, joint_pain_score_0_10: 1,
      nausea_score_0_10: 1, abdominal_pain_score_0_10: 1, rash_present: 0, jaundice_present: 0, diarrhea_present: 0,
      wbc_count: 6700, platelet_count: 265000, hemoglobin_g_dl: 14.0, neutrophil_percent: 60, lymphocyte_percent: 32,
      crp_mg_l: 2.8, procalcitonin_ng_ml: 0.05, alt_u_l: 22, ast_u_l: 24, bilirubin_mg_dl: 0.7,
      dengue_ns1_result: -1, malaria_rapid_test_result: -1, typhoid_culture_result: -1, tb_molecular_test_result: -1,
      covid_pcr_result: -1, hepatitis_b_surface_antigen_result: -1, hepatitis_b_anti_hbc_igm_result: -1
    }
  }
};
