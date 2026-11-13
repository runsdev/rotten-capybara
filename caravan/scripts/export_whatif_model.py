"""Export the notebook's trained HistGradientBoostingClassifier to JSON for the browser, plus a test set.

Run with the same scikit-learn version that trained the model (it reads sklearn internals):
  python export_whatif_model.py <data_dir> <out_dir>
Writes <out_dir>/whatif_model.json and <out_dir>/whatif_testcases.json (1,000 inputs with sklearn's answers).
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np

data, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
model = joblib.load(data / "whatif_model.joblib")
meta = json.load(open(data / "whatif_meta.json"))

trees = []
for (pred,) in model._predictors:          # binary classification: one tree per boosting iteration
    n = pred.nodes
    trees.append({"f": n["feature_idx"].tolist(), "t": [round(float(v), 6) for v in n["num_threshold"]],
                  "l": n["left"].tolist(), "r": n["right"].tolist(), "m": n["missing_go_to_left"].astype(int).tolist(),
                  "leaf": n["is_leaf"].astype(int).tolist(), "v": [round(float(v), 7) for v in n["value"]]})
assert not any(np.any(p[0].nodes["is_categorical"]) for p in model._predictors)
json.dump({"baseline": float(np.ravel(model._baseline_prediction)[0]), "features": meta["features"], "trees": trees},
          open(out / "whatif_model.json", "w"), separators=(",", ":"))

# 1,000 scenario inputs built exactly as predict() builds them, with sklearn's probabilities
rng = np.random.default_rng(1)
X = []
for _ in range(1000):
    b = meta["basins"][rng.integers(len(meta["basins"]))]
    r7 = float(rng.uniform(0, b["r7_max"]))
    r30 = max(float(rng.uniform(0, b["r30_max"])), r7)
    w = float(rng.uniform(0, 1))
    X.append([r7, r30, b["s_lo"] + w * (b["s_hi"] - b["s_lo"]), r7 / b["q7"], r30 / b["q30"], w] + b["stat"])
p = model.predict_proba(np.array(X))[:, 1]
json.dump({"X": X, "p": p.tolist()}, open(out / "whatif_testcases.json", "w"))
print(f"{len(trees)} trees, {sum(len(t['f']) for t in trees):,} nodes -> {out / 'whatif_model.json'}"
      f" ({(out / 'whatif_model.json').stat().st_size / 1e3:.0f} kB)")
