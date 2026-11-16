"""GEOGLOWS discharge experiment: does modelled river discharge add skill to the Flood What-If model?

Runs the code cells of notebooks/indonesia_flood_whatif.ipynb (so the data, features, model and both Indonesian test
sets are exactly the notebook's), then adds discharge from scripts/geoglows_discharge.py and reports:
  1. discharge on its own, and blended with the model's score, on the Indonesian tests (no training);
  2. the same model retrained with two discharge features, against a model retrained without them, both on the
     training basins that have discharge: cross-validation on unseen basins, then the Indonesian tests.

Usage (from caravan/, with the notebook's data folder in WHATIF_DATA):
  python scripts/geoglows_experiment.py data/geoglows/discharge_1000.npz
"""
import json
import sys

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
dates, T, basin_ids, touch_idn = g["dates"], g["T"], g["basin_ids"], g["touch_idn"]
features, training_rows, PARAMS, MONO, model = g["features"], g["training_rows"], g["PARAMS"], g["MONO"], g["model"]
EI, ET, ranks, flood_day_ranks, paired = g["EI"], g["ET"], g["ranks"], g["flood_day_ranks"], g["paired"]
IDN_ROWS, NEWS, DAILY, PERIODS = g["IDN_ROWS"], g["NEWS"], g["DAILY"], g["PERIODS"]
flood_ranks, month_ci, window = g["flood_ranks"], g["month_ci"], g["window"]
HGB, GroupKFold, roc_auc_score = g["HistGradientBoostingClassifier"], g["GroupKFold"], g["roc_auc_score"]
print("\n" + "=" * 100)

# discharge: basins x reaches x days -> per basin and day, the mean over its reaches of two basin-relative values
z = np.load(sys.argv[1])
assert str(z["start"]) == str(dates[0].date()) and z["Q"].shape[2] >= T
row = np.full(len(basin_ids), -1)
row[pd.Index(basin_ids).get_indexer(z["basin"])] = np.arange(len(z["basin"]))
Q = z["Q"][:, :, :T].astype(np.float64)
with np.errstate(all="ignore"):
    D_PCT = np.nanmean((pd.DataFrame(Q.reshape(-1, T)).rank(axis=1).to_numpy().reshape(Q.shape) - 0.5) / T, axis=1)   # rank in the reach's own record
    D_REL = np.nanmean(Q / (np.nanquantile(Q, 0.99, axis=2, keepdims=True) + 1e-6), axis=1)                           # share of the reach's 99th percentile
have = ~np.isnan(D_PCT).all(1)
print(f"discharge for {have.sum():,} of {len(have):,} fetched basins, up to {Q.shape[1]} reaches each; "
      f"{have[row[IDN_ROWS]].sum()} of {len(IDN_ROWS)} Indonesian test basins")


def with_discharge(X, i, t):
    return np.c_[X, D_PCT[row[i], t], D_REL[row[i], t]]


def tests(name, sat_score, daily_score, base_sat, base_daily):
    # Indonesian tests of one score against a reference score: satellite record, then the news record in both periods
    r = flood_day_ranks(sat_score)
    p = paired(r, base_sat)
    line = f"  {name:44s} satellite {r['rank'].mean():.3f} ({p['diff']:+.3f}, {p['lo']:+.3f} to {p['hi']:+.3f})"
    for pname, a, b in PERIODS:
        rn, rb = flood_ranks(NEWS, daily_score, window(a, b)), flood_ranks(NEWS, base_daily, window(a, b))
        d = rn["rank"] - rb["rank"]
        lo, hi = month_ci(d, rn["month"])
        line += f" | news {pname} {rn['rank'].mean():.3f} ({d.mean():+.3f}, {lo:+.3f} to {hi:+.3f})"
    print(line)


pct_rows = lambda A: (pd.DataFrame(A).rank(axis=1).to_numpy() - 0.5) / A.shape[1]
k_of = {int(i): k for k, i in enumerate(IDN_ROWS)}
ek = np.array([k_of[int(i)] for i in EI])
D_IDN = np.nan_to_num(D_PCT[row[IDN_ROWS]], nan=0.5)             # a basin without a reach gets a constant, which ranks at chance
M_IDN = pct_rows(DAILY["model"])

print("\n1. No training. Within-basin ROC AUC, with the difference from the notebook's model and its 95% interval")
print(f"  {'notebook model':44s} satellite {ranks['model']['rank'].mean():.3f}" + "".join(
    f" | news {pname} {flood_ranks(NEWS, DAILY['model'], window(a, b))['rank'].mean():.3f}" for pname, a, b in PERIODS))
for name, A in [("discharge alone", D_IDN), ("0.75 model + 0.25 discharge (percentiles)", 0.75 * M_IDN + 0.25 * D_IDN),
                ("0.50 model + 0.50 discharge (percentiles)", 0.5 * M_IDN + 0.5 * D_IDN)]:
    tests(name, A[ek, ET], A, ranks["model"], DAILY["model"])
rho = np.array([pd.Series(D_IDN[k]).corr(pd.Series(DAILY["model"][k]), method="spearman") for k in range(len(IDN_ROWS)) if have[row[IDN_ROWS[k]]]])
print(f"  rank correlation between discharge and the model's score within a basin: median {np.nanmedian(rho):.2f} "
      f"({np.isnan(rho).sum()} basins skipped: no variation in one of the two)")

print("\n2. Retrained on the training basins that have discharge, with and without the two discharge features")
sub = np.zeros(len(basin_ids), bool)
sub[pd.Index(basin_ids).get_indexer(z["basin"][have])] = True
sub &= ~touch_idn
I, Tt, y = training_rows(sub)
XA = features(I, Tt)
XB = with_discharge(XA, I, Tt)
PB = PARAMS | {"monotonic_cst": MONO + [1, 1]}
print(f"  {sub.sum():,} training basins, {int(y.sum()):,} flood days (the notebook's model uses {(~touch_idn).sum():,} basins)")
cv = []
for a, b in GroupKFold(n_splits=5).split(XA, y, groups=I):
    cv.append((roc_auc_score(y[b], HGB(**PARAMS).fit(XA[a], y[a]).predict_proba(XA[b])[:, 1]),
               roc_auc_score(y[b], HGB(**PB).fit(XB[a], y[a]).predict_proba(XB[b])[:, 1])))
cv = np.array(cv)
print(f"  cross-validation on unseen basins, ROC AUC: without discharge {cv[:, 0].mean():.3f}, with {cv[:, 1].mean():.3f}; "
      f"difference per fold {np.round(cv[:, 1] - cv[:, 0], 3).tolist()}")
mA, mB = HGB(**PARAMS).fit(XA, y), HGB(**PB).fit(XB, y)
X_eval = features(EI, ET)
sat_A, sat_B = mA.predict_proba(X_eval)[:, 1], mB.predict_proba(with_discharge(X_eval, EI, ET))[:, 1]
day_A, day_B = np.empty(DAILY["model"].shape), np.empty(DAILY["model"].shape)
for k, i in enumerate(IDN_ROWS):
    X = features(np.full(T, i), np.arange(T))
    day_A[k], day_B[k] = mA.predict_proba(X)[:, 1], mB.predict_proba(with_discharge(X, np.full(T, i), np.arange(T)))[:, 1]
print("  Indonesian tests; differences are from the model retrained WITHOUT discharge on the same basins")
rA = flood_day_ranks(sat_A)
print(f"  {'retrained without discharge':44s} satellite {rA['rank'].mean():.3f}" + "".join(
    f" | news {pname} {flood_ranks(NEWS, day_A, window(a, b))['rank'].mean():.3f}" for pname, a, b in PERIODS))
tests("retrained with discharge", sat_B, day_B, rA, day_A)
nan_k = [k for k in range(len(IDN_ROWS)) if have[row[IDN_ROWS[k]]] and (np.std(D_IDN[k]) == 0 or np.std(DAILY["model"][k]) == 0)]
if nan_k:
    print("  test basins with a constant discharge percentile or model score:", [(int(basin_ids[IDN_ROWS[k]]), float(np.std(D_IDN[k])), float(np.std(DAILY["model"][k]))) for k in nan_k])
