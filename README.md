# MediLens AI

**Telling seven communicable diseases apart from the bedside record.**

Karunya Kalkhundiya, Mukul Kumar and Arjun Awasthi
Department of Computer Science and Engineering, SRM University–AP
Undergraduate Research Opportunities Program (UROP), 2026

> Every case in this project is simulated. The models classify synthetic records and must not be used to diagnose or treat anyone.

---

## The question

Dengue, malaria, typhoid fever, tuberculosis, COVID-19 and hepatitis B can look alike when a patient first presents with a fever. How far can standard classifiers separate them using only what is recorded at the bedside (history, symptoms, examination and routine blood tests), before any disease-specific test?

We had no suitable patient data, so we simulated a cohort of 6,300 cases: 900 for each disease and 900 for a non-specific reference group. To keep the task honest:

- 15% of cases borrow about half their findings from a clinically similar disease;
- 15% are atypical, with every finding pulled toward the cohort average;
- some blood results are blank, as if the test had not been sent.

Six classifiers are compared on two feature sets:

| Track | Features | Contents |
|---|---|---|
| A | 35 | History, symptoms, examination, routine blood tests |
| B | 42 | Track A plus seven disease-specific test results |

The test results in Track B are simulated from the true diagnosis, so they hand the model a shortcut. Track A answers the question; the gap between the tracks shows how big the shortcut is.

## Results

Selected model, held-out test set (1,260 cases):

| Track | Selected model | CV macro-F1 | Test macro-F1 |
|---|---|---|---|
| A | Gradient boosting | 0.865 ± 0.012 | 0.862 |
| B | Gradient boosting | 0.945 ± 0.007 | 0.944 |

On Track A, gradient boosting, random forest and logistic regression are within 0.002 of each other in cross-validation. The selection between them is not meaningful. The full tables, fold scores, confusion matrices, calibration and every misclassified case are in the web app.

These figures come from `artifacts/` and change if the pipeline is rerun with different settings.

## Project layout

```
SymptoNet/
├── pipeline/            data, training and analysis (Python)
│   ├── schema.py        every variable: name, unit, valid range, group
│   ├── simulate.py      generates data/cases.csv
│   ├── audit.py         integrity checks and per-diagnosis summaries
│   ├── train.py         cross-validation, selection, test evaluation
│   └── explain.py       permutation importance
├── server/app.py        FastAPI: serves results, runs predictions and sweeps
├── web/                 React + Vite site (no chart library; charts are hand-drawn SVG)
├── prototype/           clickable low-fidelity wireframes used to plan the site
├── tests/               pytest suite for the simulator and API
├── data/                generated
├── artifacts/           generated JSON results
└── models/              generated .joblib models
```

## Running it

You need Python 3.10 or later and Node.js 20.19 or later.

**1. Install**

```bash
cd SymptoNet
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

cd web && npm install && cd ..
```

**2. Build the data, models and results**

```bash
python -m pipeline.simulate
python -m pipeline.audit
python -m pipeline.train          # about 2–3 minutes
python -m pipeline.explain
python -m pytest tests
```

**3. Start the API and the site** (two terminals, both from `SymptoNet/`)

```bash
uvicorn server.app:app --port 8100
```

```bash
cd web && npm run dev
```

Open http://localhost:5180. The API reference is at http://127.0.0.1:8100/docs.

**Prototype:** open `prototype/index.html` directly in a browser. It needs no server.

## The site

| § | Page | What you can do |
|---|---|---|
| 1 | Overview | Abstract, headline results, both tracks on one chart, cohort make-up |
| 2 | Diagnoses | Pick a diagnosis: where it differs from the others, what it is mistaken for, sortable comparison table |
| 3 | Models | Every cross-validation fold per model, any test metric, sortable full results |
| 4 | Evaluation | Confusion matrix (counts or row %), click a cell to list its cases; calibration; per-class Track A vs B; error rate by case profile; expand any wrong case to compare it with the typical case of each diagnosis |
| 5 | Features | Permutation importance with spread, totals by group, dictionary with inline box plots |
| 6 | Try a case | Start from a typical case, edit it, and watch the probabilities update; leave blood tests blank; choose the model; sweep one finding across its range |
| 7 | Data | Integrity checks, blank results, class balance |
| 8 | Method | Pipeline, design, limitations, team, citation (APA/BibTeX), commands to reproduce |

The feature set (Track A or B) is switched from the side panel and applies to every page.

## API

| Method | Path | Returns |
|---|---|---|
| GET | `/api/health` | Whether the pipeline output is present |
| GET | `/api/schema` | Variables, diagnoses, tracks |
| GET | `/api/summary` | Headline results for both tracks |
| GET | `/api/classes` | Per-diagnosis summaries |
| GET | `/api/audit` | Data checks and per-variable statistics |
| GET | `/api/models/{A\|B}` | All models: folds, test metrics, confusion matrix, calibration |
| GET | `/api/importance/{A\|B}` | Permutation importance |
| GET | `/api/errors/{A\|B}?model=` | Misclassified test cases for one model |
| POST | `/api/predict` | Probabilities for one case |
| POST | `/api/sweep` | Probabilities as one variable moves across its range |

Inputs are checked against the ranges in `pipeline/schema.py`. Days of fever may not exceed days unwell. Lymphocytes, CRP, ALT and bilirubin may be sent as `null`.

## Limitations

- The data are simulated from hand-written profiles; scores say little about real patients.
- Classes are balanced; real case mixes are not.
- One diagnosis per case; no co-infection.
- Findings within a profile are drawn independently, so realistic correlations are only partly present.
- Feature importance describes this model on these data, not causation.
- The non-specific group is a modelling device, not a statement that a person is well.
