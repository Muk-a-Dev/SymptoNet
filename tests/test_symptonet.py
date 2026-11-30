import pandas as pd
import pytest
from fastapi.testclient import TestClient

from pipeline.schema import BY_KEY, CLASSES, CLINICAL, FEATURES, TESTS, TRACKS
from pipeline.simulate import simulate
from server.app import app

client = TestClient(app)


@pytest.fixture(scope="module")
def small():
    return simulate(seed=7, per_class=60)


def typical_case():
    """Median-ish values for every feature."""
    v = {}
    for f in FEATURES:
        if f["kind"] == "test":
            v[f["key"]] = -1
        elif f["kind"] in ("bin", "ord"):
            v[f["key"]] = 0
        else:
            v[f["key"]] = f["min"] + (f["max"] - f["min"]) * 0.1
    v.update(days_ill=5, fever_days=4, temp_c=38.8)
    return v


# ---------- schema and simulator ----------

def test_schema_keys_unique():
    keys = [f["key"] for f in FEATURES]
    assert len(keys) == len(set(keys))
    assert set(TRACKS["A"]["features"]) == set(CLINICAL)
    assert set(TRACKS["B"]["features"]) == set(CLINICAL) | set(TESTS)


def test_simulator_is_balanced_and_reproducible(small):
    assert small["diagnosis"].value_counts().to_dict() == {c: 60 for c in CLASSES}
    again = simulate(seed=7, per_class=60)
    pd.testing.assert_frame_equal(small, again)


def test_simulated_values_in_range(small):
    for f in FEATURES:
        s = small[f["key"]].dropna()
        assert s.between(f["min"], f["max"]).all(), f["key"]
    assert (small["fever_days"] <= small["days_ill"]).all()


# ---------- API ----------

def test_health_and_schema():
    assert client.get("/api/health").json()["status"] == "ok"
    s = client.get("/api/schema").json()
    assert s["classes"] == CLASSES
    assert len(s["features"]) == len(FEATURES)


@pytest.mark.parametrize("track", ["A", "B"])
def test_models_report(track):
    m = client.get(f"/api/models/{track}").json()
    assert sum(x["selected"] for x in m["models"]) == 1
    for x in m["models"]:
        assert len(x["confusion"]) == len(CLASSES)
        assert sum(map(sum, x["confusion"])) == m["n_test"]


def test_selected_model_beats_baseline():
    m = client.get("/api/models/A").json()
    by = {x["id"]: x for x in m["models"]}
    assert by[m["selected"]]["test"]["macro_f1"] > by["baseline"]["test"]["macro_f1"] + 0.4


def test_predict_returns_distribution():
    r = client.post("/api/predict", json={"track": "A", "values": typical_case()})
    assert r.status_code == 200
    body = r.json()
    assert set(body["probabilities"]) == set(CLASSES)
    assert abs(sum(body["probabilities"].values()) - 1) < 1e-3
    assert body["predicted"] == next(iter(body["probabilities"]))


def test_predict_allows_blank_optional_labs():
    v = typical_case()
    v["crp"] = None
    r = client.post("/api/predict", json={"track": "A", "values": v})
    assert r.status_code == 200
    assert r.json()["blank"] == ["crp"]


def test_predict_rejects_bad_input():
    v = typical_case()
    v["fever_days"] = 9
    v["days_ill"] = 3
    r = client.post("/api/predict", json={"track": "A", "values": v})
    assert r.status_code == 422
    assert any("Days of fever" in p for p in r.json()["detail"])

    v = typical_case()
    v["spo2"] = 140
    assert client.post("/api/predict", json={"track": "A", "values": v}).status_code == 422


def test_sweep():
    r = client.post("/api/sweep", json={"track": "A", "values": typical_case(), "feature": "platelets", "points": 10})
    assert r.status_code == 200
    pts = r.json()["points"]
    assert len(pts) == 10
    assert pts[0]["x"] == BY_KEY["platelets"]["min"]


def test_errors_for_every_model():
    m = client.get("/api/models/A").json()
    for x in m["models"]:
        if x["id"] == "baseline":
            continue
        e = client.get(f"/api/errors/A?model={x['id']}").json()
        wrong = m["n_test"] - sum(x["confusion"][i][i] for i in range(len(CLASSES)))
        assert len(e["cases"]) == wrong
