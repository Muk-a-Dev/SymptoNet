"""Permutation importance for the selected model on each track.

Each feature is shuffled in the test set (10 repeats) and the drop in
macro-F1 is recorded. Importance is also summed by feature group.

Run after pipeline.train:  python -m pipeline.explain
"""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.inspection import permutation_importance

from pipeline.schema import BY_KEY, TARGET, TRACKS
from pipeline.train import ART, MODELS, SEED, load_split

REPEATS = 10


def main():
    _, _, test = load_split()
    for track, spec in TRACKS.items():
        meta = json.loads((ART / f"models_{track}.json").read_text())
        mid = meta["selected"]
        model = joblib.load(MODELS / f"{track}_{mid}.joblib")
        cols = spec["features"]
        res = permutation_importance(model, test[cols], test[TARGET], scoring="f1_macro",
                                     n_repeats=REPEATS, random_state=SEED, n_jobs=-1)
        rows = sorted(
            (dict(key=k, label=BY_KEY[k]["label"], group=BY_KEY[k]["group"],
                  mean=round(float(m), 4), sd=round(float(s), 4))
             for k, m, s in zip(cols, res.importances_mean, res.importances_std)),
            key=lambda r: -r["mean"],
        )
        groups = {}
        for r in rows:
            groups[r["group"]] = groups.get(r["group"], 0) + max(r["mean"], 0)
        out = dict(track=track, model=mid, repeats=REPEATS, features=rows,
                   groups=[dict(group=g, total=round(v, 4)) for g, v in sorted(groups.items(), key=lambda x: -x[1])])
        (ART / f"importance_{track}.json").write_text(json.dumps(out, indent=1))
        top = ", ".join(r["key"] for r in rows[:5])
        print(f"Track {track} ({mid}): top features {top}")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
