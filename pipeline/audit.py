"""Data audit and per-class summaries.

Writes artifacts/audit.json (integrity checks, missing values, per-feature
statistics) and artifacts/classes.json (how each diagnosis looks in the data).

Run after pipeline.simulate:  python -m pipeline.audit
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.schema import CLASSES, FEATURES, TARGET

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cases.csv"
ART = ROOT / "artifacts"


def r(x, n=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def checks(df):
    keys = [f["key"] for f in FEATURES]
    out = []

    missing = int(df[keys].isna().sum().sum())
    cols_missing = [k for k in keys if df[k].isna().any()]
    out.append(dict(name="Missing values", status="note" if missing else "pass",
                    detail=f"{missing:,} blank cells in {len(cols_missing)} columns ({', '.join(cols_missing)}). "
                           "Filled with the training median inside each model." if missing else "No blank cells."))

    dupes = int(df.duplicated(subset=keys).sum())
    out.append(dict(name="Duplicate cases", status="fail" if dupes else "pass",
                    detail=f"{dupes} cases identical to another case." if dupes else "No two cases are identical."))

    bad = {}
    for f in FEATURES:
        s = df[f["key"]].dropna()
        n = int(((s < f["min"]) | (s > f["max"])).sum())
        if n:
            bad[f["key"]] = n
    out.append(dict(name="Values within valid range", status="fail" if bad else "pass",
                    detail=("Out of range: " + ", ".join(f"{k} ({v})" for k, v in bad.items())) if bad
                    else "Every value lies inside the range defined in the schema."))

    fever = int((df["fever_days"] > df["days_ill"]).sum())
    out.append(dict(name="Fever no longer than illness", status="fail" if fever else "pass",
                    detail=f"{fever} cases have more days of fever than days unwell." if fever
                    else "Days of fever never exceed days unwell."))

    counts = df[TARGET].value_counts()
    ratio = counts.max() / counts.min()
    out.append(dict(name="Class balance", status="pass" if ratio < 1.5 else "note",
                    detail=f"{counts.min()}–{counts.max()} cases per diagnosis (ratio {ratio:.2f}). "
                           "Real case mixes are far less balanced."))

    tests_pos_rows = (df[[f["key"] for f in FEATURES if f["kind"] == "test"]] == 1).sum(axis=1)
    multi = int((tests_pos_rows > 1).sum())
    out.append(dict(name="Conflicting test results", status="note",
                    detail=f"{multi} cases have positive results for more than one disease "
                           "(includes HBsAg + anti-HBc IgM, which is expected for hepatitis B)."))
    return out


def feature_stats(df):
    stats = []
    for f in FEATURES:
        s = df[f["key"]]
        row = dict(key=f["key"], label=f["label"], group=f["group"], kind=f["kind"], unit=f["unit"],
                   min=f["min"], max=f["max"], missing=int(s.isna().sum()))
        if f["kind"] == "test":
            row.update(not_done=r((s == -1).mean(), 4), positive=r((s == 1).mean(), 4))
        elif f["kind"] == "bin":
            row.update(present=r(s.mean(), 4))
        else:
            q = s.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
            row.update(mean=r(s.mean()), sd=r(s.std()), p05=r(q[0.05]), q1=r(q[0.25]),
                       median=r(q[0.5]), q3=r(q[0.75]), p95=r(q[0.95]), observed_min=r(s.min()), observed_max=r(s.max()))
        stats.append(row)
    return stats


def class_profiles(df):
    out = []
    for c in CLASSES:
        sub = df[df[TARGET] == c]
        vals = {}
        for f in FEATURES:
            s = sub[f["key"]]
            if f["kind"] == "test":
                done = s[s != -1]
                vals[f["key"]] = dict(positive_if_done=r((done == 1).mean(), 4) if len(done) else None)
            elif f["kind"] == "bin":
                vals[f["key"]] = dict(share=r(s.mean(), 4))
            elif f["kind"] == "ord":
                vals[f["key"]] = dict(mean=r(s.mean()), share_moderate=r((s >= 2).mean(), 4))
            else:
                q = s.quantile([0.25, 0.5, 0.75])
                vals[f["key"]] = dict(median=r(q[0.25 * 2]), q1=r(q[0.25]), q3=r(q[0.75]))
        profiles = sub["profile"].value_counts().to_dict()
        out.append(dict(name=c, n=len(sub), profiles={k: int(v) for k, v in profiles.items()}, values=vals))
    return out


def main():
    df = pd.read_csv(DATA)
    ART.mkdir(exist_ok=True)
    audit = dict(
        rows=len(df), columns=len(FEATURES), classes=CLASSES,
        class_counts={c: int(df[TARGET].eq(c).sum()) for c in CLASSES},
        profile_counts={k: int(v) for k, v in df["profile"].value_counts().items()},
        checks=checks(df), features=feature_stats(df),
    )
    (ART / "audit.json").write_text(json.dumps(audit, indent=1))
    (ART / "classes.json").write_text(json.dumps(dict(classes=class_profiles(df)), indent=1))
    for c in audit["checks"]:
        print(f"[{c['status']:>4}] {c['name']}: {c['detail']}")


if __name__ == "__main__":
    main()
