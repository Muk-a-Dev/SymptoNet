"""Simulate the MediLens AI cohort.

Each case is drawn from the profile of its diagnosis, with three sources of
difficulty added on purpose:

* borrowed features: 15% of cases take about half of their findings from a
  clinically similar disease (dengue <-> malaria, TB <-> COVID-19, ...);
* atypical cases: a further 15% have every finding pulled toward the cohort
  average, so the classic signs are weaker;
* missing blood tests: lymphocytes, ALT and bilirubin are blank for about 4%
  of cases and CRP for about 8%, as if the test had not been sent.

Run:  python -m pipeline.simulate
"""

from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.schema import BY_KEY, CLASSES, FEATURES, SOMETIMES_MISSING, TARGET

SEED = 2026
PER_CLASS = 900
P_BORROW = 0.15
P_ATYPICAL = 0.15
OUT = Path(__file__).resolve().parents[1] / "data" / "cases.csv"

# Continuous findings: ("n", mean, sd) for a normal, ("ln", median, spread) for a
# log-normal where `spread` is the geometric SD. Binary findings: probability.
# Severity scores (0-3): probability per step of a Binomial(3, p).
# cough: (probability of any cough, median days if present).
# fever: probability that a given day of illness is febrile.
P = {
    "Dengue": dict(
        age=("n", 30, 14), days_ill=("ln", 5, 1.4), fever=0.9, travel_endemic=0.35, mosquito_bites=0.75,
        unsafe_water=0.15, sick_contact=0.10, headache=0.75, myalgia=0.80, arthralgia=0.70, retro_orbital_pain=0.55,
        chills=0.30, cough=(0.15, 2), breathless=0.10, anosmia=0.03, abdominal_pain=0.30, diarrhoea=0.15,
        vomiting=0.40, rash=0.45, jaundice=0.03, night_sweats=0.10, weight_loss=0.05,
        temp_c=("n", 39.0, 0.6), pulse=("n", 98, 12), resp_rate=("n", 19, 3), spo2=("n", 97.5, 1.2),
        systolic_bp=("n", 108, 14), wbc=("ln", 3.6, 1.35), lymph_pct=("n", 38, 9), platelets=("ln", 75, 1.7),
        haemoglobin=("n", 14.0, 1.5), crp=("ln", 18, 1.8), alt=("ln", 85, 1.8), bilirubin=("ln", 14, 1.4),
    ),
    "Malaria": dict(
        age=("n", 32, 16), days_ill=("ln", 5, 1.4), fever=0.95, travel_endemic=0.60, mosquito_bites=0.70,
        unsafe_water=0.15, sick_contact=0.10, headache=0.70, myalgia=0.60, arthralgia=0.35, retro_orbital_pain=0.10,
        chills=0.80, cough=(0.15, 2), breathless=0.10, anosmia=0.03, abdominal_pain=0.30, diarrhoea=0.20,
        vomiting=0.45, rash=0.05, jaundice=0.25, night_sweats=0.35, weight_loss=0.08,
        temp_c=("n", 39.2, 0.7), pulse=("n", 104, 14), resp_rate=("n", 20, 3), spo2=("n", 97.2, 1.3),
        systolic_bp=("n", 106, 15), wbc=("ln", 6.0, 1.35), lymph_pct=("n", 25, 9), platelets=("ln", 95, 1.6),
        haemoglobin=("n", 11.0, 1.8), crp=("ln", 70, 1.7), alt=("ln", 55, 1.7), bilirubin=("ln", 32, 1.7),
    ),
    "Typhoid fever": dict(
        age=("n", 22, 12), days_ill=("ln", 9, 1.35), fever=0.90, travel_endemic=0.25, mosquito_bites=0.20,
        unsafe_water=0.70, sick_contact=0.10, headache=0.65, myalgia=0.40, arthralgia=0.20, retro_orbital_pain=0.05,
        chills=0.35, cough=(0.35, 4), breathless=0.10, anosmia=0.02, abdominal_pain=0.65, diarrhoea=0.45,
        vomiting=0.35, rash=0.10, jaundice=0.06, night_sweats=0.20, weight_loss=0.20,
        temp_c=("n", 39.0, 0.6), pulse=("n", 88, 11), resp_rate=("n", 19, 3), spo2=("n", 97.4, 1.2),
        systolic_bp=("n", 110, 14), wbc=("ln", 5.2, 1.35), lymph_pct=("n", 30, 9), platelets=("ln", 150, 1.5),
        haemoglobin=("n", 12.3, 1.6), crp=("ln", 80, 1.6), alt=("ln", 60, 1.6), bilirubin=("ln", 15, 1.5),
    ),
    "Tuberculosis": dict(
        age=("n", 38, 15), days_ill=("ln", 30, 1.5), fever=0.55, travel_endemic=0.10, mosquito_bites=0.20,
        unsafe_water=0.20, sick_contact=0.55, headache=0.25, myalgia=0.25, arthralgia=0.15, retro_orbital_pain=0.02,
        chills=0.30, cough=(0.95, 25), breathless=0.40, anosmia=0.02, abdominal_pain=0.15, diarrhoea=0.10,
        vomiting=0.10, rash=0.02, jaundice=0.03, night_sweats=0.70, weight_loss=0.70,
        temp_c=("n", 38.0, 0.6), pulse=("n", 96, 12), resp_rate=("n", 22, 4), spo2=("n", 95.0, 2.0),
        systolic_bp=("n", 112, 14), wbc=("ln", 8.5, 1.3), lymph_pct=("n", 20, 7), platelets=("ln", 340, 1.35),
        haemoglobin=("n", 11.5, 1.6), crp=("ln", 50, 1.8), alt=("ln", 28, 1.5), bilirubin=("ln", 10, 1.4),
    ),
    "COVID-19": dict(
        age=("n", 45, 18), days_ill=("ln", 6, 1.4), fever=0.70, travel_endemic=0.15, mosquito_bites=0.20,
        unsafe_water=0.10, sick_contact=0.55, headache=0.55, myalgia=0.55, arthralgia=0.25, retro_orbital_pain=0.05,
        chills=0.35, cough=(0.85, 5), breathless=0.55, anosmia=0.40, abdominal_pain=0.15, diarrhoea=0.20,
        vomiting=0.15, rash=0.04, jaundice=0.02, night_sweats=0.20, weight_loss=0.05,
        temp_c=("n", 38.4, 0.7), pulse=("n", 98, 13), resp_rate=("n", 23, 4), spo2=("n", 93.5, 2.8),
        systolic_bp=("n", 120, 16), wbc=("ln", 5.5, 1.35), lymph_pct=("n", 18, 7), platelets=("ln", 190, 1.35),
        haemoglobin=("n", 13.6, 1.5), crp=("ln", 45, 1.9), alt=("ln", 40, 1.6), bilirubin=("ln", 10, 1.4),
    ),
    "Hepatitis B": dict(
        age=("n", 35, 13), days_ill=("ln", 14, 1.5), fever=0.25, travel_endemic=0.10, mosquito_bites=0.20,
        unsafe_water=0.25, sick_contact=0.08, headache=0.20, myalgia=0.30, arthralgia=0.35, retro_orbital_pain=0.02,
        chills=0.10, cough=(0.10, 2), breathless=0.05, anosmia=0.02, abdominal_pain=0.50, diarrhoea=0.15,
        vomiting=0.45, rash=0.12, jaundice=0.65, night_sweats=0.10, weight_loss=0.35,
        temp_c=("n", 37.4, 0.5), pulse=("n", 82, 11), resp_rate=("n", 17, 3), spo2=("n", 98.0, 1.0),
        systolic_bp=("n", 118, 14), wbc=("ln", 6.5, 1.3), lymph_pct=("n", 35, 8), platelets=("ln", 210, 1.35),
        haemoglobin=("n", 13.4, 1.5), crp=("ln", 12, 1.8), alt=("ln", 650, 2.0), bilirubin=("ln", 70, 1.9),
    ),
    "Non-specific illness": dict(
        age=("n", 35, 18), days_ill=("ln", 3, 1.6), fever=0.40, travel_endemic=0.15, mosquito_bites=0.35,
        unsafe_water=0.25, sick_contact=0.25, headache=0.35, myalgia=0.35, arthralgia=0.15, retro_orbital_pain=0.05,
        chills=0.15, cough=(0.35, 3), breathless=0.10, anosmia=0.04, abdominal_pain=0.25, diarrhoea=0.20,
        vomiting=0.15, rash=0.08, jaundice=0.02, night_sweats=0.10, weight_loss=0.04,
        temp_c=("n", 37.6, 0.7), pulse=("n", 86, 12), resp_rate=("n", 17, 3), spo2=("n", 97.8, 1.1),
        systolic_bp=("n", 120, 15), wbc=("ln", 7.5, 1.3), lymph_pct=("n", 30, 9), platelets=("ln", 240, 1.3),
        haemoglobin=("n", 13.8, 1.5), crp=("ln", 10, 2.2), alt=("ln", 26, 1.5), bilirubin=("ln", 10, 1.4),
    ),
}

# Which diseases a "borrowing" case may take findings from.
NEIGHBOURS = {
    "Dengue": ["Malaria", "Non-specific illness"],
    "Malaria": ["Dengue", "Typhoid fever"],
    "Typhoid fever": ["Malaria", "Dengue"],
    "Tuberculosis": ["COVID-19"],
    "COVID-19": ["Tuberculosis", "Non-specific illness"],
    "Hepatitis B": ["Non-specific illness", "Malaria"],
    "Non-specific illness": ["COVID-19", "Dengue"],
}

# Specific tests: chance the test was not done, and chance it is positive if done.
TEST_OWN = dict(not_done=0.15, positive=0.88)
TEST_OTHER = dict(not_done=0.35, positive=0.02)
ANTI_HBC_OWN_POSITIVE = 0.70


def _pooled_mean(key):
    """Average parameter across classes, used to make atypical cases."""
    vals = [P[c][key] for c in CLASSES]
    first = vals[0]
    if isinstance(first, float):
        return float(np.mean(vals))
    if key == "cough":
        return (float(np.mean([v[0] for v in vals])), float(np.mean([v[1] for v in vals])))
    kind = first[0]
    if kind == "n":
        return ("n", float(np.mean([v[1] for v in vals])), float(np.mean([v[2] for v in vals])))
    return ("ln", float(np.exp(np.mean(np.log([v[1] for v in vals])))), float(np.mean([v[2] for v in vals])))


POOLED = {k: _pooled_mean(k) for k in P["Dengue"]}


def _shrink(param, toward, w):
    """Move a parameter part of the way (w) toward the pooled value."""
    if isinstance(param, float):
        return (1 - w) * param + w * toward
    if isinstance(param, tuple) and len(param) == 2 and not isinstance(param[0], str):
        return ((1 - w) * param[0] + w * toward[0], (1 - w) * param[1] + w * toward[1])
    kind, a, b = param
    if kind == "n":
        return ("n", (1 - w) * a + w * toward[1], b)
    return ("ln", float(np.exp((1 - w) * np.log(a) + w * np.log(toward[1]))), b)


def _draw(rng, param):
    kind, a, b = param
    if kind == "n":
        return rng.normal(a, b)
    return float(np.exp(rng.normal(np.log(a), np.log(b))))


def _round(key, value):
    f = BY_KEY[key]
    value = float(np.clip(value, f["min"], f["max"]))
    step = f["step"]
    digits = len(str(step).split(".")[1]) if "." in str(step) else 0
    return round(round(value / step) * step, digits)


def simulate_case(rng, diagnosis):
    params = dict(P[diagnosis])
    profile = "typical"

    u = rng.random()
    if u < P_BORROW:
        other = P[rng.choice(NEIGHBOURS[diagnosis])]
        for k in params:
            if rng.random() < 0.5:
                params[k] = other[k]
        profile = "borrowed"
    elif u < P_BORROW + P_ATYPICAL:
        params = {k: _shrink(v, POOLED[k], 0.6) for k, v in params.items()}
        profile = "atypical"

    row = {}
    for f in FEATURES:
        k = f["key"]
        if f["kind"] == "test":
            continue
        if k == "sex_male":
            row[k] = int(rng.random() < 0.5)
        elif k == "days_ill":
            row[k] = _round(k, _draw(rng, params["days_ill"]))
        elif k == "fever_days":
            row[k] = int(rng.binomial(int(row["days_ill"]), params["fever"]))
        elif k == "cough_days":
            p_any, median = params["cough"]
            row[k] = _round(k, _draw(rng, ("ln", median, 1.6))) if rng.random() < p_any else 0
        elif f["kind"] == "bin":
            row[k] = int(rng.random() < params[k])
        elif f["kind"] == "ord":
            row[k] = int(rng.binomial(3, params[k]))
        else:
            row[k] = _round(k, _draw(rng, params[k]))

    for f in FEATURES:
        if f["kind"] != "test":
            continue
        own = f["target"] == diagnosis
        rates = TEST_OWN if own else TEST_OTHER
        if rng.random() < rates["not_done"]:
            row[f["key"]] = -1
        else:
            p_pos = ANTI_HBC_OWN_POSITIVE if (own and f["key"] == "t_anti_hbc_igm") else rates["positive"]
            row[f["key"]] = int(rng.random() < p_pos)

    for k in SOMETIMES_MISSING:
        if rng.random() < (0.08 if k == "crp" else 0.04):
            row[k] = np.nan

    row["profile"] = profile
    row[TARGET] = diagnosis
    return row


def simulate(seed=SEED, per_class=PER_CLASS):
    rng = np.random.default_rng(seed)
    rows = [simulate_case(rng, c) for c in CLASSES for _ in range(per_class)]
    df = pd.DataFrame(rows)
    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)
    df.insert(0, "case_id", [f"C{i:05d}" for i in range(1, len(df) + 1)])
    return df


def main():
    df = simulate()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df):,} cases to {OUT.relative_to(OUT.parents[1])}")
    print(df[TARGET].value_counts().sort_index().to_string())
    print(df["profile"].value_counts().to_string())


if __name__ == "__main__":
    main()
