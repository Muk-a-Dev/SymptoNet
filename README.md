# MediLens AI

Classifying communicable disease patterns from synthetic clinical data.

Undergraduate Research Opportunities Program (UROP), Department of Computer Science and Engineering, SRM University–AP, 2026.
Authors: Karunya Kalkhundiya, Mukul Kumar and Arjun Awasthi.

> **Not for clinical use.** All data in this project are synthetically generated. Model outputs are statistical classifications of simulated records, not medical diagnoses, and have not been clinically validated.

## Contents

1. [Summary](#summary)
2. [Results](#results)
3. [Dataset](#dataset)
4. [Method](#method)
5. [Running the project](#running-the-project)
6. [Repository layout](#repository-layout)
7. [API](#api)
8. [Limitations](#limitations)

## Summary

Dengue, malaria, typhoid fever, tuberculosis, COVID-19 and hepatitis B can look alike at first presentation, particularly in the first days of fever. This project asks how well standard classifiers separate these conditions using information that is routinely available before any disease-specific test is done.

Suitable patient data were not available, so a synthetic cohort of 5,600 records (800 per class, including a reference class with no target pattern) was generated from class-specific distributions, with deliberate overlap between related diseases. Six classifiers were compared under two feature sets:

- **Track A**: 33 features covering demographics, exposure history, symptoms, vital signs, full blood count, inflammatory markers and liver biochemistry.
- **Track B**: the same 33 features plus 7 disease-specific test results (dengue NS1, malaria RDT, typhoid culture, TB molecular test, COVID-19 PCR, HBsAg, anti-HBc IgM).

The test fields in Track B are generated from the true class, so they give the models a shortcut. Track A is the main benchmark; the gap between the two tracks measures how much the shortcut inflates performance.

The project includes a FastAPI backend and a React interface for browsing the results and running the trained models on new inputs. In the interface you can:

- edit a record on the **Prediction** page and watch the class probabilities update, with the change since the previous run shown per class;
- run a **sensitivity sweep** that varies one feature across its valid range and plots how each class probability responds;
- select any cell of the **confusion matrix** to read its counts and rates and list the misclassified test records behind it, then expand a record to see its full probability distribution;
- sort the class-mean table on **Disease profiles**, and select a bar in the **feature-importance** chart to look the feature up in the dictionary;
- copy an APA or BibTeX citation for the project from the **Methodology** page.

## Results

Held-out test set: 1,120 records (20%, stratified). Cross-validation (CV): 5 stratified folds on the 4,480 training records. Models are listed in order of CV macro-F1, which is the selection criterion.

### Track A: symptoms and routine laboratory values (33 features)

| Model | CV macro-F1 | Test macro-F1 | Test accuracy | ROC-AUC | Log loss |
|---|---|---|---|---|---|
| **Gradient boosting (histogram)**, selected | 0.827 ± 0.013 | 0.827 | 0.825 | 0.942 | 0.876 |
| Logistic regression | 0.827 ± 0.009 | 0.820 | 0.819 | 0.946 | 0.717 |
| Extra trees | 0.827 ± 0.008 | 0.819 | 0.818 | 0.942 | 0.817 |
| Random forest | 0.822 ± 0.013 | 0.825 | 0.823 | 0.942 | 0.751 |
| Decision tree | 0.707 ± 0.012 | 0.718 | 0.716 | 0.895 | 3.920 |
| Stratified baseline | 0.145 ± 0.009 | 0.154 | 0.155 | 0.507 | 30.48 |

### Track B: with diagnostic test results (40 features)

| Model | CV macro-F1 | Test macro-F1 | Test accuracy | ROC-AUC | Log loss |
|---|---|---|---|---|---|
| **Gradient boosting (histogram)**, selected | 0.908 ± 0.004 | 0.900 | 0.900 | 0.991 | 0.386 |
| Extra trees | 0.905 ± 0.005 | 0.898 | 0.897 | 0.990 | 0.469 |
| Random forest | 0.904 ± 0.006 | 0.904 | 0.904 | 0.990 | 0.380 |
| Decision tree | 0.849 ± 0.005 | 0.839 | 0.838 | 0.960 | 1.714 |
| Logistic regression | 0.840 ± 0.012 | 0.843 | 0.843 | 0.975 | 0.516 |
| Stratified baseline | 0.145 ± 0.009 | 0.154 | 0.155 | 0.507 | 30.48 |

### Observations

- Adding the test results raises the selected model's test macro-F1 from 0.827 to 0.900 (+7.4 points). Because those fields are derived from the label, this gain reflects the shortcut, not better use of the clinical picture.
- In Track A the top three models are within 0.06 percentage points in cross-validation. Logistic regression performs as well as the tree ensembles and has the lowest log loss, so the "selected" model should not be read as clearly superior.
- The most frequent Track A errors are between the acute febrile illnesses (malaria ↔ dengue, malaria ↔ typhoid fever) and between hepatitis B and the reference class. These are the pairs deliberately generated with overlapping profiles.
- In Track A the most important features by permutation importance are cough duration, bilirubin, fever duration, symptom duration and platelet count. In Track B the test results dominate.

The numbers above are produced by `scripts/train_compare.py` and stored in `reports/metrics/`. Re-running the pipeline with the same package versions reproduces them.

## Dataset

`data/ground_truth/communicable_disease_dataset.csv`: 5,600 rows, 40 features, target column `disease_pattern`.

| Class | Records |
|---|---|
| COVID-19 | 800 |
| Dengue | 800 |
| Hepatitis B | 800 |
| Malaria | 800 |
| No Target Pattern Detected (reference) | 800 |
| Tuberculosis | 800 |
| Typhoid Fever | 800 |

The dataset is generated by `scripts/create_realistic_dataset.py` (seed 42). For each record:

- With probability 0.14 the clinical features are drawn from a related disease's profile instead of the record's own class (for example, a dengue record with a malaria-like presentation).
- With probability 0.18 the record is atypical, with weaker exposure and hallmark signals.
- Diagnostic tests are coded −1 (not performed), 0 (negative) or 1 (positive). For the record's own disease: 18% not performed, 7% false negative, 75% positive. For other diseases: 25% not performed, 73% negative, 2% false positive.

Feature names, units, valid ranges and groups are defined in `data/feature_dictionary.json`. Integrity checks (missing values, duplicates, ranges, class balance) are written to `reports/dataset_quality.json`.

## Method

1. **Split**: stratified 80/20 train/test split, seed 42.
2. **Models**: stratified dummy baseline, logistic regression (with standard scaling), decision tree, random forest, extra trees and histogram gradient boosting, all from scikit-learn. Hyperparameters are listed in `scripts/train_compare.py`. Scaling is fitted inside each pipeline, on training data only.
3. **Selection**: the model with the highest mean CV macro-F1 is selected for each track.
4. **Evaluation**: accuracy, balanced accuracy, macro and weighted precision/recall/F1, one-vs-rest macro ROC-AUC, log loss, per-class metrics and confusion matrices on the test set.
5. **Interpretation**: permutation importance on the test set (5 repeats, macro-F1), random-forest impurity importance, logistic-regression coefficients and a list of misclassified test records (`scripts/analyze_features.py`).
6. **Optional tuning**: `scripts/tune_models.py` runs a randomized search for four models on Track A. Its results are not used by the interface.

## Running the project

Requirements: Python 3.10 or later and Node.js 20.19 or later.

### 1. Install

macOS / Linux:

```bash
cd SymptoNet
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

Windows (PowerShell):

```powershell
cd SymptoNet
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

### 2. Build the data, models and reports

Run from the project root. The two data scripts must run in this order: the first creates the report files and feature dictionary, the second replaces the dataset with the version used in this project.

```bash
python scripts/generate_dataset.py
python scripts/create_realistic_dataset.py
python scripts/train_compare.py
python scripts/analyze_features.py
python frontend/scripts/build_class_profiles.py   # summaries used by the website
```

Training takes about a minute on a laptop.

### 3. Test

```bash
python -m pytest tests backend/tests
```

### 4. Start the application

Terminal 1, backend (http://127.0.0.1:8000, API documentation at `/docs`):

```bash
uvicorn backend.main:app --port 8000
```

Terminal 2, frontend (http://localhost:5173):

```bash
cd frontend
npm run dev
```

Author, supervisor and institution details shown in the interface are set in `frontend/src/content.js`.

**Prototype:** open `prototype/index.html` in a browser (no server needed). It holds the low-fidelity wireframes used to plan the interface.

## Repository layout

```
SymptoNet/
├── backend/
│   ├── main.py                 FastAPI application and routes
│   ├── schemas.py              Request/response models and input validation
│   ├── services/
│   │   ├── data_service.py     Reads the dataset metadata and report files
│   │   └── model_service.py    Loads trained pipelines and runs predictions
│   └── tests/test_api.py
├── data/
│   ├── ground_truth/communicable_disease_dataset.csv
│   └── feature_dictionary.json
├── frontend/                   React + Vite interface (charts are hand-drawn SVG)
│   ├── scripts/build_class_profiles.py   Per-class summaries of the dataset for the site
│   └── src/
│       ├── pages/              One component per section (§1–§8)
│       ├── components/         Layout helpers and SVG charts
│       ├── data/               Example inputs and class summaries
│       ├── api.js              API client
│       ├── content.js          Project details, labels and text
│       └── styles.css          Visual style
├── prototype/index.html        Clickable low-fidelity wireframes
├── models/                     Trained pipelines (.joblib), generated
├── reports/                    Metrics, evaluation and quality reports, generated
├── scripts/
│   ├── generate_dataset.py           Feature dictionary, quality report, first-pass data
│   ├── create_realistic_dataset.py   Final dataset with overlap and atypical cases
│   ├── train_compare.py              Training, cross-validation and test evaluation
│   ├── analyze_features.py           Feature importance and error analysis
│   ├── tune_models.py                Optional hyperparameter search (Track A)
│   ├── evaluate_models.py            Prints a summary of saved results
│   └── inject_realistic_overlap.py   Alternative noise step, not used for the reported results
├── tests/                      Dataset and model tests
└── requirements.txt
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Service status |
| GET | `/api/overview` | Dataset size, classes and selected models |
| GET | `/api/features?track=` | Feature definitions, optionally filtered by track |
| GET | `/api/dataset-quality` | Integrity checks and feature statistics |
| GET | `/api/class-distribution` | Records per class |
| GET | `/api/models?track=` | Metrics for all six models |
| GET | `/api/evaluation?track=&model_id=` | Confusion matrix and per-class metrics |
| GET | `/api/feature-importance?track=` | Permutation and model-based importance |
| GET | `/api/error-analysis?track=` | Misclassified records and frequent confusions |
| GET | `/api/experiment-comparison` | Track A versus Track B summary |
| POST | `/api/predict` | Classify one record; returns class probabilities |

`track` is `track_a` or `track_b`. Inputs to `/api/predict` are validated against the ranges in the feature dictionary, and fever duration may not exceed symptom duration.

## Limitations

- **Synthetic data.** The class distributions were written by hand from textbook descriptions. The models learn those assumptions, not real clinical relationships, and the results say little about performance on real patients.
- **Balanced classes.** Real case mixes are highly imbalanced and vary by region and season; equal class sizes make macro-F1 and accuracy look better than they would in practice.
- **Single label per record.** Co-infection and conditions outside the seven classes are not represented.
- **Reference class.** "No Target Pattern Detected" is a modelling device. It does not indicate that a person is healthy or free of infection.
- **Data inconsistency.** 220 generated records have a fever duration longer than the symptom duration. The API rejects such inputs, but they remain in the training data.
- **Feature importance** describes associations in the generated data, not causation.
