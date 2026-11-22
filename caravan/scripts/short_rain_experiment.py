"""Short-window rain and longer training: do they add skill to the Flood What-If model?

Runs the code cells of notebooks/indonesia_flood_whatif.ipynb (so the data, features, training rows, model and both
Indonesian test sets are exactly the notebook's), then tries:
  - three more rain features, each raw and relative to the basin's 99th percentile: rain on the day itself, rain over
    3 days, and the wettest single day of the last 7;
  - up to 1,000 boosting rounds instead of 300 (scikit-learn's early stopping decides where to stop).

Protocol, fixed before the first run:
  1. Variants are compared by cross-validation on unseen basins worldwide, on the notebook's own training rows.
     Indonesia plays no part in the choice.
  2. Two candidates go on to the Indonesian tests, each only if it beats the notebook's model in every fold: the
     variant with the highest cross-validated ROC AUC, and the best variant without new features (it would not
     change the inputs of the web page).
  3. Adopt a candidate only if within-basin ROC AUC on the news record rises by more than 0.01 in both periods,
     with a 95% interval that excludes zero.

Usage (from caravan/, with the notebook's data folder in WHATIF_DATA):
  python scripts/short_rain_experiment.py
"""
import json
import time

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd

g = {"__name__": "__notebook__"}
for cell in json.load(open("notebooks/indonesia_flood_whatif.ipynb", encoding="utf-8"))["cells"]:
    src = "".join(cell["source"])
    if cell["cell_type"] == "markdown" and src.startswith("## 7."):
        break
    if cell["cell_type"] == "code" and "%pip" not in src:
        exec(compile(src, "<notebook cell>", "exec"), g)
P, T, features, PARAMS, MONO = g["P"], g["T"], g["features"], g["PARAMS"], g["MONO"]
I_tr, T_tr, y_tr, X_tr = g["I_tr"], g["T_tr"], g["y_tr"], g["X_tr"]
EI, ET, ranks, flood_day_ranks, paired = g["EI"], g["ET"], g["ranks"], g["flood_day_ranks"], g["paired"]
IDN_ROWS, NEWS, DAILY, PERIODS = g["IDN_ROWS"], g["NEWS"], g["DAILY"], g["PERIODS"]
flood_ranks, month_ci, window = g["flood_ranks"], g["block_ci"], g["window"]
HGB, GroupKFold, roc_auc_score, log_loss = g["HistGradientBoostingClassifier"], g["GroupKFold"], g["roc_auc_score"], g["log_loss"]
print("\n" + "=" * 100)

# rain over 3 days and the wettest day of the last 7, for every basin and day (rain on the day itself is P)
R3, M7 = np.empty(P.shape, np.float32), np.empty(P.shape, np.float32)
for a in range(0, P.shape[0], 1024):
    p = P[a:a + 1024]
    c = np.concatenate([np.zeros((len(p), 1)), np.cumsum(p, axis=1, dtype=np.float64)], axis=1)
    R3[a:a + 1024, 2:] = c[:, 3:] - c[:, :T - 2]
    R3[a:a + 1024, :2] = c[:, 1:3]
    m = p.copy()
    for k in range(1, 7):
        m[:, k:] = np.maximum(m[:, k:], p[:, :-k])
    M7[a:a + 1024] = m
Q1, Q3, QM = (np.quantile(A, 0.99, axis=1) + 1e-3 for A in (P, R3, M7))
EXTRA = ["rain_1d", "rain_3d", "rain_max1_7d", "rain_1d_rel", "rain_3d_rel", "rain_max1_7d_rel"]
SETS = {"notebook features": [], "+ 1-day and 3-day rain": [0, 1, 3, 4], "+ wettest day of the last 7": [2, 5], "+ all three": [0, 1, 2, 3, 4, 5]}


def extra(i, t):
    i, t = np.asarray(i), np.asarray(t)
    return np.c_[P[i, t], R3[i, t], M7[i, t], P[i, t] / Q1[i], R3[i, t] / Q3[i], M7[i, t] / QM[i]]


def design(X, E, cols):
    return np.c_[X, E[:, cols]] if cols else X


def params(cols, rounds):
    return PARAMS | {"monotonic_cst": MONO + [1] * len(cols), "max_iter": rounds}


print("\n1. Cross-validation on unseen basins worldwide (5 folds, the notebook's training rows)")
E_tr = extra(I_tr, T_tr)
folds = list(GroupKFold(n_splits=5).split(X_tr, y_tr, groups=I_tr))
CV = {}
for name, cols in SETS.items():
    for rounds in (300, 1000):
        t0, auc, ll, used = time.time(), [], [], []
        X = design(X_tr, E_tr, cols)
        for a, b in folds:
            m = HGB(**params(cols, rounds)).fit(X[a], y_tr[a])
            p = m.predict_proba(X[b])[:, 1]
            auc.append(roc_auc_score(y_tr[b], p)); ll.append(log_loss(y_tr[b], p)); used.append(m.n_iter_)
        CV[name, rounds] = np.array(auc)
        d = CV[name, rounds] - CV["notebook features", 300]
        print(f"  {name:28s} up to {rounds:4d} rounds (used {min(used)}-{max(used)}): ROC AUC {np.mean(auc):.4f}, log loss {np.mean(ll):.4f}; "
              f"ROC AUC minus the notebook's model per fold {np.round(d, 4).tolist()} ({time.time() - t0:.0f}s)")

base = ("notebook features", 300)
beats = {k: v for k, v in CV.items() if k != base and (v > CV[base]).all()}
candidates = []
if beats:
    candidates.append(max(beats, key=lambda k: beats[k].mean()))
    plain = {k: v for k, v in beats.items() if k[0] == "notebook features"}
    if plain and max(plain, key=lambda k: plain[k].mean()) not in candidates:
        candidates.append(max(plain, key=lambda k: plain[k].mean()))
print("  candidates for the Indonesian tests:", candidates or "none beats the notebook's model in every fold")

print("\n2. Indonesian tests of the candidates. Within-basin ROC AUC, with the difference from the notebook's model and its 95% interval")
print(f"  {'notebook model':44s} satellite {ranks['model']['rank'].mean():.3f}" + "".join(
    f" | news {pname} {flood_ranks(NEWS, DAILY['model'], window(a, b))['rank'].mean():.3f}" for pname, a, b in PERIODS))
X_eval, E_eval = features(EI, ET), extra(EI, ET)
for name, rounds in candidates:
    cols = SETS[name]
    m = HGB(**params(cols, rounds)).fit(design(X_tr, E_tr, cols), y_tr)
    r = flood_day_ranks(m.predict_proba(design(X_eval, E_eval, cols))[:, 1])
    p = paired(r, ranks["model"])
    line = f"  {name + f', {m.n_iter_} rounds':44s} satellite {r['rank'].mean():.3f} ({p['diff']:+.3f}, {p['lo']:+.3f} to {p['hi']:+.3f})"
    daily = np.empty(DAILY["model"].shape)
    for k, i in enumerate(IDN_ROWS):
        daily[k] = m.predict_proba(design(features(np.full(T, i), np.arange(T)), extra(np.full(T, i), np.arange(T)), cols))[:, 1]
    for pname, a, b in PERIODS:
        rn, rb = flood_ranks(NEWS, daily, window(a, b)), flood_ranks(NEWS, DAILY["model"], window(a, b))
        d = rn["rank"] - rb["rank"]
        lo, hi = month_ci(d, rn["month"])
        line += f" | news {pname} {rn['rank'].mean():.3f} ({d.mean():+.3f}, {lo:+.3f} to {hi:+.3f})"
    print(line)
