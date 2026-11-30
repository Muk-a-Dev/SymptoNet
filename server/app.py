"""MediLens AI API.

Serves the results written by the pipeline and runs the trained models on
new cases. Start with:

    uvicorn server.app:app --port 8100
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from pipeline.schema import BY_KEY, CLASSES, FEATURES, SOMETIMES_MISSING, TRACKS

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
MODELS = ROOT / "models"

app = FastAPI(title="MediLens AI API", version="1.0",
              description="Results and inference for the MediLens AI differential classification study. "
                          "Simulated data only; not for clinical use.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])

Track = Literal["A", "B"]


@lru_cache
def artifact(name):
    path = ART / f"{name}.json"
    if not path.exists():
        raise HTTPException(503, f"{path.name} not found. Run the pipeline first (see README).")
    return json.loads(path.read_text())


@lru_cache
def model(track, model_id):
    path = MODELS / f"{track}_{model_id}.joblib"
    if not path.exists():
        raise HTTPException(404, f"No trained model '{model_id}' for track {track}.")
    return joblib.load(path)


def model_ids(track):
    return [m["id"] for m in artifact(f"models_{track}")["models"]]


# ---------- read-only results ----------

@app.get("/api/health")
def health():
    ready = all((ART / f"models_{t}.json").exists() for t in TRACKS)
    return {"status": "ok" if ready else "pipeline-not-run"}


@app.get("/api/schema")
def schema():
    return {
        "classes": CLASSES,
        "features": FEATURES,
        "tracks": {k: {"name": v["name"], "features": v["features"]} for k, v in TRACKS.items()},
        "may_be_blank": SOMETIMES_MISSING,
    }


@app.get("/api/summary")
def summary():
    audit = artifact("audit")
    out = {"rows": audit["rows"], "class_counts": audit["class_counts"],
           "profile_counts": audit["profile_counts"], "tracks": {}}
    for t in TRACKS:
        m = artifact(f"models_{t}")
        out["tracks"][t] = {
            "name": m["track_name"], "n_features": len(m["features"]), "n_train": m["n_train"], "n_test": m["n_test"],
            "selected": m["selected"],
            "models": [{k: x[k] for k in ("id", "name", "cv_mean", "cv_sd", "selected")} | {"test": x["test"]} for x in m["models"]],
            "top_features": artifact(f"importance_{t}")["features"][:5],
        }
    return out


@app.get("/api/classes")
def classes():
    return artifact("classes")


@app.get("/api/audit")
def audit():
    return artifact("audit")


@app.get("/api/models/{track}")
def models(track: Track):
    return artifact(f"models_{track}")


@app.get("/api/importance/{track}")
def importance(track: Track):
    return artifact(f"importance_{track}")


@app.get("/api/errors/{track}")
def errors(track: Track, model_id: str = Query(None, alias="model")):
    data = artifact(f"errors_{track}")
    mid = model_id or artifact(f"models_{track}")["selected"]
    if mid not in data["by_model"]:
        raise HTTPException(404, f"No error list for model '{mid}'.")
    return {"track": track, "model": mid, "n_test": data["n_test"], "test_profiles": data.get("test_profiles", {}),
            "cases": data["by_model"][mid]}


# ---------- inference ----------

class CaseIn(BaseModel):
    track: Track = "A"
    model: str | None = Field(None, description="Model id; defaults to the selected model for the track.")
    values: dict[str, float | None]


class SweepIn(CaseIn):
    feature: str
    points: int = Field(25, ge=3, le=60)


def validate(track, values):
    cols = TRACKS[track]["features"]
    problems = []
    for k in cols:
        f = BY_KEY[k]
        v = values.get(k)
        if v is None:
            if k not in SOMETIMES_MISSING:
                problems.append(f"{f['label']} is required.")
            continue
        if not (f["min"] <= v <= f["max"]):
            problems.append(f"{f['label']} must be between {f['min']} and {f['max']}{(' ' + f['unit']) if f['unit'] else ''}.")
        if f["kind"] in ("bin", "ord", "test") and v != int(v):
            problems.append(f"{f['label']} must be a whole number.")
    fd, di = values.get("fever_days"), values.get("days_ill")
    if fd is not None and di is not None and fd > di:
        problems.append("Days of fever cannot be more than days unwell.")
    if problems:
        raise HTTPException(422, problems)
    return {k: (np.nan if values.get(k) is None else float(values[k])) for k in cols}


def probabilities(track, mid, frame):
    m = model(track, mid)
    p = m.predict_proba(frame)
    order = list(m.classes_)
    return p[:, [order.index(c) for c in CLASSES]]


@app.post("/api/predict")
def predict(body: CaseIn):
    mid = body.model or artifact(f"models_{body.track}")["selected"]
    if mid not in model_ids(body.track):
        raise HTTPException(404, f"Unknown model '{mid}'.")
    row = validate(body.track, body.values)
    p = probabilities(body.track, mid, pd.DataFrame([row]))[0]
    ranked = sorted(zip(CLASSES, p), key=lambda x: -x[1])
    return {
        "track": body.track, "model": mid,
        "predicted": ranked[0][0],
        "probabilities": {c: round(float(v), 4) for c, v in ranked},
        "margin": round(float(ranked[0][1] - ranked[1][1]), 4),
        "blank": [k for k, v in row.items() if pd.isna(v)],
    }


@app.post("/api/sweep")
def sweep(body: SweepIn):
    if body.feature not in TRACKS[body.track]["features"]:
        raise HTTPException(422, [f"'{body.feature}' is not used in track {body.track}."])
    f = BY_KEY[body.feature]
    if f["kind"] in ("bin", "test"):
        raise HTTPException(422, ["Choose a numeric or severity feature for a sweep."])
    mid = body.model or artifact(f"models_{body.track}")["selected"]
    values = dict(body.values)
    values[body.feature] = values.get(body.feature) if values.get(body.feature) is not None else f["min"]
    row = validate(body.track, values)

    lo, hi = f["min"], f["max"]
    if body.feature == "fever_days":
        hi = min(hi, row["days_ill"])
    if body.feature == "days_ill":
        lo = max(lo, row["fever_days"])
    xs = np.unique(np.round(np.linspace(lo, hi, body.points) / f["step"]) * f["step"])
    frame = pd.DataFrame([row] * len(xs))
    frame[body.feature] = xs
    p = probabilities(body.track, mid, frame)
    return {
        "track": body.track, "model": mid, "feature": body.feature, "current": body.values.get(body.feature),
        "range": [float(lo), float(hi)],
        "points": [{"x": round(float(x), 3), **{c: round(float(p[i, j]), 4) for j, c in enumerate(CLASSES)}} for i, x in enumerate(xs)],
    }
