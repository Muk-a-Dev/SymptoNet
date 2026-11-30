// Hand-written text and fixed settings. Results shown on the site come from
// the original backend; nothing here should quote a result.

export const PROJECT = {
  name: 'MediLens AI',
  title: 'Classifying communicable disease patterns from clinical records',
  authors: ['Karunya Kalkhundiya', 'Mukul Kumar', 'Arjun Awasthi'],
  supervisor: '',
  department: 'Department of Computer Science and Engineering',
  institution: 'SRM University–AP',
  programme: 'Undergraduate Research Opportunities Program (UROP)',
  year: 2026,
  repository: 'https://github.com/Muk-a-Dev/SymptoNet',
};

export const SECTIONS = [
  { id: 'overview', title: 'Overview' },
  { id: 'diagnoses', title: 'Diagnoses' },
  { id: 'models', title: 'Models' },
  { id: 'evaluation', title: 'Evaluation' },
  { id: 'features', title: 'Features' },
  { id: 'case', title: 'Try a case' },
  { id: 'data', title: 'Data' },
  { id: 'method', title: 'Method' },
];

// One colour per class (names exactly as in the dataset), used everywhere.
export const DX_COLOUR = {
  Dengue: '#b4532a',
  Malaria: '#c99a2e',
  'Typhoid Fever': '#7b4b6e',
  Tuberculosis: '#3e6a8a',
  'COVID-19': '#4e9a2b',
  'Hepatitis B': '#2c7c78',
  'No Target Pattern Detected': '#9a927f',
};

const SHORT = { 'Typhoid Fever': 'Typhoid', 'No Target Pattern Detected': 'No target pattern' };
export const short = (c) => SHORT[c] || c;
export const REFERENCE_CLASS = 'No Target Pattern Detected';

export const TRACK_LABEL = {
  A: { long: 'Symptoms and routine labs' },
  B: { long: 'With diagnostic test results' },
};

const MODEL_NAMES = {
  dummy: 'Stratified baseline',
  logistic_regression: 'Logistic regression',
  decision_tree: 'Decision tree',
  random_forest: 'Random forest',
  extra_trees: 'Extra trees',
  hist_gradient_boosting: 'Gradient boosting',
};
const BY_LABEL = {
  'Dummy Baseline': 'dummy',
  'Logistic Regression': 'logistic_regression',
  'Decision Tree': 'decision_tree',
  'Random Forest': 'random_forest',
  'Extra Trees': 'extra_trees',
  'Hist Gradient Boosting': 'hist_gradient_boosting',
};
export const modelName = (id) => MODEL_NAMES[id] || MODEL_NAMES[BY_LABEL[id]] || id;

export const MODEL_NOTES = {
  dummy: 'Guesses at random in proportion to the class sizes. Any useful model must beat it clearly.',
  logistic_regression: 'A linear model on standardised inputs. Easy to inspect and often hard to beat.',
  decision_tree: 'A single tree. Readable, but unstable and usually the weakest learner.',
  random_forest: 'Many trees on bootstrap samples, averaged.',
  extra_trees: 'Like a random forest, but with randomly chosen split points.',
  hist_gradient_boosting: 'Histogram gradient boosting: trees added one at a time to correct the previous errors.',
};

export const GROUP_LABEL = {
  'Demographic & Exposure': 'History and exposure',
  'Symptoms & Vitals': 'Symptoms and vital signs',
  'CBC & Inflammation': 'Blood count and inflammation',
  'Liver Biochemistry': 'Liver tests',
  'Diagnostic Tests': 'Diagnostic tests',
};

// Readable labels, display units and input steps for the dataset's variables.
export const FEATURE_META = {
  age_years: { label: 'Age', unit: 'years', step: 1 },
  symptom_duration_days: { label: 'Symptom duration', unit: 'days', step: 0.5 },
  fever_duration_days: { label: 'Fever duration', unit: 'days', step: 0.5 },
  recent_travel_exposure: { label: 'Travel to endemic area', unit: '' },
  mosquito_exposure: { label: 'Mosquito exposure', unit: '' },
  respiratory_contact_exposure: { label: 'Respiratory contact', unit: '' },
  contaminated_food_water_exposure: { label: 'Unsafe food or water', unit: '' },
  night_sweats_present: { label: 'Night sweats', unit: '' },
  unintentional_weight_loss_present: { label: 'Weight loss > 5%', unit: '' },
  temperature_c: { label: 'Temperature', unit: '°C', step: 0.1 },
  heart_rate_bpm: { label: 'Heart rate', unit: 'bpm', step: 1 },
  oxygen_saturation_percent: { label: 'Oxygen saturation', unit: '%', step: 0.5 },
  cough_duration_days: { label: 'Cough duration', unit: 'days', step: 0.5 },
  breathlessness_score_0_10: { label: 'Breathlessness', unit: '0–10', step: 1 },
  fatigue_score_0_10: { label: 'Fatigue', unit: '0–10', step: 1 },
  headache_score_0_10: { label: 'Headache', unit: '0–10', step: 1 },
  muscle_pain_score_0_10: { label: 'Muscle pain', unit: '0–10', step: 1 },
  joint_pain_score_0_10: { label: 'Joint pain', unit: '0–10', step: 1 },
  nausea_score_0_10: { label: 'Nausea', unit: '0–10', step: 1 },
  abdominal_pain_score_0_10: { label: 'Abdominal pain', unit: '0–10', step: 1 },
  rash_present: { label: 'Rash', unit: '' },
  jaundice_present: { label: 'Jaundice', unit: '' },
  diarrhea_present: { label: 'Diarrhoea', unit: '' },
  wbc_count: { label: 'White cells', unit: '/µL', step: 100 },
  platelet_count: { label: 'Platelets', unit: '/µL', step: 1000 },
  hemoglobin_g_dl: { label: 'Haemoglobin', unit: 'g/dL', step: 0.1 },
  neutrophil_percent: { label: 'Neutrophils', unit: '%', step: 1 },
  lymphocyte_percent: { label: 'Lymphocytes', unit: '%', step: 1 },
  crp_mg_l: { label: 'CRP', unit: 'mg/L', step: 0.1 },
  procalcitonin_ng_ml: { label: 'Procalcitonin', unit: 'ng/mL', step: 0.01 },
  alt_u_l: { label: 'ALT', unit: 'U/L', step: 1 },
  ast_u_l: { label: 'AST', unit: 'U/L', step: 1 },
  bilirubin_mg_dl: { label: 'Bilirubin', unit: 'mg/dL', step: 0.1 },
  dengue_ns1_result: { label: 'Dengue NS1', unit: '', target: 'Dengue' },
  malaria_rapid_test_result: { label: 'Malaria RDT', unit: '', target: 'Malaria' },
  typhoid_culture_result: { label: 'Typhoid culture', unit: '', target: 'Typhoid Fever' },
  tb_molecular_test_result: { label: 'TB molecular test', unit: '', target: 'Tuberculosis' },
  covid_pcr_result: { label: 'COVID-19 PCR', unit: '', target: 'COVID-19' },
  hepatitis_b_surface_antigen_result: { label: 'HBsAg', unit: '', target: 'Hepatitis B' },
  hepatitis_b_anti_hbc_igm_result: { label: 'Anti-HBc IgM', unit: '', target: 'Hepatitis B' },
};
export const label = (key) => FEATURE_META[key]?.label || key;

export const DX_TEXT = {
  Dengue:
    'A mosquito-borne viral fever. The textbook picture is a sudden high fever with severe aches and a rash, and blood tests showing low white cells and low platelets.',
  Malaria:
    'A parasite of red blood cells spread by mosquitoes. Fever comes with chills and sweats; anaemia and a raised bilirubin follow from the breakdown of red cells.',
  'Typhoid Fever':
    'A bacterial infection caught from contaminated food or water. The fever builds over a week or more, with abdominal pain and a pulse slower than the fever would suggest.',
  Tuberculosis:
    'A slow bacterial infection, usually of the lungs. Weeks of cough, night sweats and weight loss set it apart from the acute fevers.',
  'COVID-19':
    'A respiratory virus. Breathlessness, low oxygen saturation and a low lymphocyte count are the distinctive findings.',
  'Hepatitis B':
    'A viral infection of the liver. Fever is mild or absent; the picture is dominated by jaundice and very high liver enzymes.',
  'No Target Pattern Detected':
    'A reference class for records that fit none of the six patterns. It is a modelling device: it does not mean the person is well or free of infection.',
};
