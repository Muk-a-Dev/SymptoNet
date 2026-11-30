// Hand-written text and fixed settings. Numbers shown on the site come from
// the API; nothing here should quote a result.

export const PROJECT = {
  name: 'MediLens AI',
  title: 'Telling seven communicable diseases apart from the bedside record',
  authors: ['Karunya Kalkhundiya', 'Mukul Kumar', 'Arjun Awasthi'],
  supervisor: '',
  department: 'Department of Computer Science and Engineering',
  institution: 'SRM University–AP',
  programme: 'Undergraduate Research Opportunities Program (UROP)',
  year: 2026,
  repository: '',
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

// One colour per diagnosis, used in every chart, key and tab.
export const DX_COLOUR = {
  Dengue: '#b4532a',
  Malaria: '#c99a2e',
  'Typhoid fever': '#7b4b6e',
  Tuberculosis: '#3e6a8a',
  'COVID-19': '#4e9a2b',
  'Hepatitis B': '#2c7c78',
  'Non-specific illness': '#9a927f',
};

export const SHORT = {
  'Typhoid fever': 'Typhoid',
  'Non-specific illness': 'Non-specific',
};
export const short = (c) => SHORT[c] || c;

export const TRACK_LABEL = {
  A: { letter: 'A', name: 'Clinical findings', long: 'Clinical findings only' },
  B: { letter: 'B', name: '+ specific tests', long: 'Clinical findings and specific tests' },
};

export const MODEL_NOTES = {
  baseline: 'Guesses at random in proportion to the class sizes. Any useful model must beat it clearly.',
  logreg: 'A linear model on standardised inputs. Easy to inspect and often hard to beat.',
  knn: 'Labels a case by its 25 most similar training cases, weighted by distance.',
  tree: 'A single tree, depth 8. Readable, but unstable and usually the weakest learner.',
  forest: '300 trees on bootstrap samples, averaged.',
  boosting: 'Histogram gradient boosting: trees added one at a time to fix the previous errors.',
};

// Short descriptions written for each diagnosis. Figures are filled in from the data.
export const DX_TEXT = {
  Dengue:
    'A mosquito-borne viral fever. The textbook picture is a sudden high fever with severe aches, pain behind the eyes and a rash, and blood tests showing low white cells and low platelets.',
  Malaria:
    'A parasite of red blood cells spread by mosquitoes. Fever comes with shaking chills; anaemia and a raised bilirubin follow from the breakdown of red cells. Recent travel is the strongest clue in the history.',
  'Typhoid fever':
    'A bacterial infection caught from contaminated food or water. The fever builds over a week or more, with abdominal pain and a pulse that is slower than the fever would suggest.',
  Tuberculosis:
    'A slow bacterial infection, usually of the lungs. Weeks of cough, night sweats and weight loss set it apart from the acute fevers; platelets are often high rather than low.',
  'COVID-19':
    'A respiratory virus. Cough, breathlessness, low oxygen saturation and loss of smell are the distinctive findings; lymphocytes tend to be low.',
  'Hepatitis B':
    'A viral infection of the liver. Fever is mild or absent; the picture is dominated by jaundice and very high liver enzymes (ALT).',
  'Non-specific illness':
    'A reference group for short, mild illnesses that fit none of the six patterns. It is a modelling device: it does not mean the person is well or free of infection.',
};
