"""Summarise the original dataset per diagnosis for the website.

The API does not serve per-class statistics, so the Diagnoses page, the
error browser and the starting cases on "Try a case" read this file instead.
It only reads data/ground_truth/communicable_disease_dataset.csv; nothing in
the dataset or the models is changed.

Run from the project root after regenerating the dataset:
    python frontend/scripts/build_class_profiles.py
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data" / "ground_truth" / "communicable_disease_dataset.csv"
DICT = ROOT / "data" / "feature_dictionary.json"
OUT = ROOT / "frontend" / "src" / "data" / "classProfiles.json"


def r(x, n=3):
    return None if pd.isna(x) else round(float(x), n)


def main():
    df = pd.read_csv(CSV)
    features = json.loads(DICT.read_text())["features"]
    feats = features if isinstance(features, list) else [dict(name=k, **v) for k, v in features.items()]
    target = "disease_pattern"

    classes = []
    for name, sub in df.groupby(target):
        values = {}
        for f in feats:
            s = sub[f["name"]]
            if f["type"] == "categorical_test":
                done = s[s != -1]
                values[f["name"]] = {"positive_if_done": r((done == 1).mean()) if len(done) else None,
                                     "not_done": r((s == -1).mean())}
            elif f["type"] == "binary":
                values[f["name"]] = {"share": r(s.mean())}
            else:
                q = s.quantile([0.25, 0.5, 0.75])
                values[f["name"]] = {"median": r(q[0.5]), "q1": r(q[0.25]), "q3": r(q[0.75]), "mean": r(s.mean())}
        classes.append({"name": name, "n": int(len(sub)), "values": values})

    out = {
        "source": str(CSV.relative_to(ROOT)),
        "rows": int(len(df)),
        "fever_longer_than_symptoms": int((df["fever_duration_days"] > df["symptom_duration_days"]).sum()),
        "classes": classes,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    print(f"Wrote {OUT.relative_to(ROOT)} ({len(classes)} classes, {len(df):,} rows)")


if __name__ == "__main__":
    main()
