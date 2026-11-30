"""Train and compare the classifiers on both tracks.

Track A uses clinical findings only. Track B adds the seven specific test
results. For each track:

1. stratified 80/20 split (same split for both tracks);
2. 5-fold stratified cross-validation of each model on the training part;
3. the model with the best mean CV macro-F1 is marked as selected;
4. every model is refitted on the full training part and scored once on the
   test part.

Writes artifacts/models_<track>.json, artifacts/errors_<track>.json and
models/<track>_<model>.joblib.

Run:  python -m pipeline.train
"""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from pipeline.schema import CLASSES, TARGET, TRACKS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cases.csv"
ART = ROOT / "artifacts"
MODELS = ROOT / "models"
SEED = 2026
TEST_SIZE = 0.2
FOLDS = 5


def model_specs():
    impute = lambda: SimpleImputer(strategy="median")  # noqa: E731
    return {
        "baseline": ("Chance baseline", DummyClassifier(strategy="stratified", random_state=SEED)),
        "logreg": ("Logistic regression", make_pipeline(impute(), StandardScaler(), LogisticRegression(C=1.0, max_iter=3000))),
        "knn": ("k-nearest neighbours", make_pipeline(impute(), StandardScaler(), KNeighborsClassifier(n_neighbors=25, weights="distance"))),
        "tree": ("Decision tree", make_pipeline(impute(), DecisionTreeClassifier(max_depth=8, min_samples_leaf=10, random_state=SEED))),
        "forest": ("Random forest", make_pipeline(impute(), RandomForestClassifier(n_estimators=300, min_samples_leaf=3, n_jobs=-1, random_state=SEED))),
        "boosting": ("Gradient boosting", HistGradientBoostingClassifier(learning_rate=0.06, max_iter=300, l2_regularization=1.0, random_state=SEED)),
    }


def load_split():
    df = pd.read_csv(DATA)
    train, test = train_test_split(df, test_size=TEST_SIZE, stratify=df[TARGET], random_state=SEED)
    return df, train.reset_index(drop=True), test.reset_index(drop=True)


def calibration(conf, correct, bins=10):
    """Reliability table: for each confidence band, how often the top class was right."""
    edges = np.linspace(0, 1, bins + 1)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (conf > lo) & (conf <= hi)
        if mask.sum() == 0:
            continue
        out.append(dict(lo=round(lo, 2), hi=round(hi, 2), n=int(mask.sum()),
                        confidence=round(float(conf[mask].mean()), 4), accuracy=round(float(correct[mask].mean()), 4)))
    ece = sum(b["n"] * abs(b["confidence"] - b["accuracy"]) for b in out) / len(conf)
    return out, round(float(ece), 4)


def evaluate(model, X, y):
    proba = model.predict_proba(X)
    order = list(model.classes_)
    proba = proba[:, [order.index(c) for c in CLASSES]]
    pred = np.array(CLASSES)[proba.argmax(1)]
    p, r, f, s = precision_recall_fscore_support(y, pred, labels=CLASSES, zero_division=0)
    conf = proba.max(1)
    # sklearn's ranking and loss functions expect columns in sorted label order.
    sorted_proba = np.clip(proba[:, [CLASSES.index(c) for c in sorted(CLASSES)]], 1e-6, 1)
    sorted_proba = sorted_proba / sorted_proba.sum(1, keepdims=True)
    bins, ece = calibration(conf, pred == y.values)
    metrics = dict(
        accuracy=accuracy_score(y, pred),
        balanced_accuracy=balanced_accuracy_score(y, pred),
        macro_precision=float(np.mean(p)),
        macro_recall=float(np.mean(r)),
        macro_f1=f1_score(y, pred, average="macro"),
        weighted_f1=f1_score(y, pred, average="weighted"),
        roc_auc=roc_auc_score(y, sorted_proba, multi_class="ovr", average="macro", labels=sorted(CLASSES)),
        log_loss=log_loss(y, sorted_proba, labels=sorted(CLASSES)),
        ece=ece,
    )
    per_class = {c: dict(precision=float(p[i]), recall=float(r[i]), f1=float(f[i]), support=int(s[i])) for i, c in enumerate(CLASSES)}
    cm = confusion_matrix(y, pred, labels=CLASSES).tolist()
    return metrics, per_class, cm, bins, proba, pred


def round_all(d, n=4):
    return {k: round(float(v), n) for k, v in d.items()}


def run_track(track, train, test):
    cols = TRACKS[track]["features"]
    Xtr, ytr, Xte, yte = train[cols], train[TARGET], test[cols], test[TARGET]
    cv = StratifiedKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)

    results, errors = [], {}
    for mid, (name, est) in model_specs().items():
        t0 = time.perf_counter()
        folds = cross_val_score(clone(est), Xtr, ytr, cv=cv, scoring="f1_macro", n_jobs=1)
        model = clone(est).fit(Xtr, ytr)
        fit_s = time.perf_counter() - t0
        metrics, per_class, cm, bins, proba, pred = evaluate(model, Xte, yte)
        joblib.dump(model, MODELS / f"{track}_{mid}.joblib")

        results.append(dict(
            id=mid, name=name,
            cv_folds=[round(float(x), 4) for x in folds],
            cv_mean=round(float(folds.mean()), 4), cv_sd=round(float(folds.std(ddof=1)), 4),
            test=round_all(metrics), per_class={c: round_all(v) for c, v in per_class.items()},
            confusion=cm, calibration=bins, seconds=round(fit_s, 2),
        ))

        if mid != "baseline":
            wrong = np.where(pred != yte.values)[0]
            errors[mid] = [dict(
                case_id=test.loc[i, "case_id"], true=yte.iloc[i], predicted=pred[i],
                profile=test.loc[i, "profile"],
                probs={c: round(float(proba[i, j]), 4) for j, c in enumerate(CLASSES)},
                values={k: (None if pd.isna(test.loc[i, k]) else float(test.loc[i, k])) for k in cols},
            ) for i in wrong]
        print(f"  {track} {name:<22} CV {folds.mean():.3f} ± {folds.std(ddof=1):.3f}   test F1 {metrics['macro_f1']:.3f}")

    best = max((r for r in results if r["id"] != "baseline"), key=lambda r: r["cv_mean"])
    for r in results:
        r["selected"] = r["id"] == best["id"]

    meta = dict(track=track, track_name=TRACKS[track]["name"], features=cols, classes=CLASSES,
                n_train=len(train), n_test=len(test), folds=FOLDS, seed=SEED, selected=best["id"])
    (ART / f"models_{track}.json").write_text(json.dumps(dict(meta, models=results), indent=1))
    test_profiles = {k: int(v) for k, v in test["profile"].value_counts().items()}
    (ART / f"errors_{track}.json").write_text(json.dumps(dict(track=track, n_test=len(test), test_profiles=test_profiles, by_model=errors)))
    return best


def main():
    ART.mkdir(exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    _, train, test = load_split()
    print(f"Train {len(train):,} / test {len(test):,}")
    for track in TRACKS:
        best = run_track(track, train, test)
        print(f"  -> selected for track {track}: {best['name']}")


if __name__ == "__main__":
    main()
