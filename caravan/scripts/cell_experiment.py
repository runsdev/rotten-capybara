"""Local test: does scoring the 0.25-degree cell (about 28 km) a flood was reported in beat scoring its whole
level-6 unit?

Why: news-reported floods are local (median polygon 4 km2), while the notebook's units have a median size of
6,254 km2 and some are groups of unconnected coastal catchments up to 85,670 km2. A unit average hides local rain:
on 2 February 2007 the "Jakarta" unit's 7-day rain was at its 76th percentile, the Jakarta cell's at its 99th.

Runs the code cells of notebooks/indonesia_flood_whatif.ipynb (so the model, the unit scores and the dates are the
notebook's), then scores every cell-day with local ERA5 rain from data/cells (scripts/cell_events.py, then
scripts/cell_history.py) and ranks each news-reported flood day among the same cell's other days.

Protocol, fixed before the first run:
  1. Label: a cell-day is a flood day if a Groundsource event whose point-on-surface lies in the cell is under way
     (events capped at 7 days, as in the notebook). Measure: ROC AUC within each cell, 2002-2016 and 2017 on;
     95% intervals resample calendar months.
  2. Scale: the local score replaces the unit score on the live site only if it is higher by more than 0.02 in both
     periods, on the same cell-days, with an interval that excludes zero.
  3. Learning: a model trained on Indonesian news floods (islands held out in turn) replaces the no-training sum
     only if it is higher by more than 0.01 in both periods and in every held-out island group.

Usage (from caravan/, with the notebook's data folder in WHATIF_DATA):
  python scripts/cell_experiment.py [--train]
Writes the key numbers to data/product_b/cell_test.json.
"""
import json
import sys
import time

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd
import shapely

g = {"__name__": "__notebook__"}
for cell in json.load(open("notebooks/indonesia_flood_whatif.ipynb", encoding="utf-8"))["cells"]:
    src = "".join(cell["source"])
    if cell["cell_type"] == "markdown" and src.startswith("## 7."):
        break
    if cell["cell_type"] == "code" and "%pip" not in src:
        exec(compile(src, "<notebook cell>", "exec"), g)
dates, T, model, stat, DAILY, IDN_ROWS = g["dates"], g["T"], g["model"], g["stat"], g["DAILY"], g["IDN_ROWS"]
geom, basin_ids, PERIODS, window, month = g["geom"], g["basin_ids"], g["PERIODS"], g["window"], g["month"]
R7u, R30u, Q7u, Q30u, Su, S_LO, S_HI = g["R7"], g["R30"], g["Q7"], g["Q30"], g["S"], g["S_LO"], g["S_HI"]
HGB, PARAMS = g["HistGradientBoostingClassifier"], g["PARAMS"]
print("\n" + "=" * 110)
assert str(dates[0].date()) == "1999-01-01"

# ---------- cells: local rain, parent unit, news labels ----------
cells = np.array(json.load(open("data/cells/cells.json"))["cells"])
rain = np.load("data/cells/rain.npy")[:, :T]                           # float32 throughout, to keep memory low
assert rain.shape == (len(cells), T), rain.shape
polys = geom[IDN_ROWS]
hit_c, hit_u = shapely.STRtree(polys).query(shapely.points(cells[:, 1], cells[:, 0]), predicate="within")
u_area = g["att"]["area"].to_numpy(float)[IDN_ROWS]
parent = np.full(len(cells), -1)
for c, u in sorted(zip(hit_c, hit_u), key=lambda cu: -u_area[cu[1]]):  # DELUGE units include everything upstream, so they nest:
    parent[c] = u                                                       # keep the smallest unit that holds the cell

ev = pd.read_parquet("data/cells/idn_events.parquet")
cid = {(int(round(la * 4)), int(round(lo * 4))): k for k, (la, lo) in enumerate(cells[:, :2])}
ek = np.array([cid[int(round(a * 4)), int(round(b * 4))] for a, b in zip(np.round(ev.lat / 0.25) * 0.25, np.round(ev.lon / 0.25) * 0.25)])
s0 = (ev.start - dates[0]).dt.days.to_numpy()
dur = ((ev.end - ev.start).dt.days + 1).clip(upper=7).to_numpy()
NEWS_C = np.zeros((len(cells), T), bool)
for k, s, d in zip(ek, s0, dur):
    if s < T:
        NEWS_C[k, max(s, 0):s + d] = True
inu = parent >= 0
print(f"{len(cells)} cells; {int(inu.sum())} lie in one of the 123 tested units; {int(NEWS_C.any(1).sum())} have a news flood; "
      f"{int(NEWS_C[inu].sum()):,} flood cell-days in tested units, {int(NEWS_C.sum()):,} in all")


def roll(A, k):
    c = np.concatenate([np.zeros((len(A), 1)), np.cumsum(A, axis=1, dtype=np.float64)], axis=1)
    out = np.empty(A.shape, np.float32)
    out[:, k - 1:] = c[:, k:] - c[:, :A.shape[1] - k + 1]
    out[:, :k - 1] = c[:, 1:k]
    return out


def rel(A):
    return (A / (np.quantile(A, 0.99, axis=1, keepdims=True) + 1e-3)).astype(np.float32)


def calendar_only(series):
    """each day gets the average of the same calendar date (31-day window) in the OTHER years"""
    yr, doy = dates.year.to_numpy() - dates.year[0], np.minimum(dates.dayofyear.to_numpy(), 365) - 1
    A = np.full((yr.max() + 1, 365), np.nan)
    A[yr, doy] = series
    Ap = np.concatenate([A[:, -15:], A, A[:, :15]], axis=1)
    ok = ~np.isnan(Ap)
    cs = np.concatenate([np.zeros((len(A), 1)), np.cumsum(np.where(ok, Ap, 0), axis=1)], axis=1)
    cn = np.concatenate([np.zeros((len(A), 1)), np.cumsum(ok, axis=1)], axis=1)
    s, n = cs[:, 31:] - cs[:, :-31], cn[:, 31:] - cn[:, :-31]
    return ((s.sum(0) - s) / np.maximum(n.sum(0) - n, 1))[yr, doy]


R1, R3, R7, R30 = rain, roll(rain, 3), roll(rain, 7), roll(rain, 30)
r1, r3, r7, r30 = rel(R1), rel(R3), rel(R7), rel(R30)
ui = IDN_ROWS[np.maximum(parent, 0)]                                    # the parent unit's row in the notebook's arrays
u7, u30 = (R7u[ui] / Q7u[ui, None]).astype(np.float32), (R30u[ui] / Q30u[ui, None]).astype(np.float32)
usoil = ((Su[ui] - S_LO[ui, None]) / (S_HI[ui, None] - S_LO[ui, None])).astype(np.float32)

SC = {
    "unit: the notebook's model": DAILY["model"].astype(np.float32)[np.maximum(parent, 0)],
    "unit: sum of the three signals": u7 + u30 + usoil,
    "cell: calendar only": np.array([calendar_only(x) for x in R30], dtype=np.float32),
    "cell: rain 7 + 30 days": r7 + r30,
    "cell: rain 7 + 30 days, unit soil": r7 + r30 + usoil,
    "cell: rain 1 + 3 + 7 + 30 days": r1 + r3 + r7 + r30,
    "cell: rain 1 + 3 + 7 + 30 days, unit soil": r1 + r3 + r7 + r30 + usoil,
    "cell rain 7 + 30 days + unit's three signals": r7 + r30 + u7 + u30 + usoil,
}
t0 = time.time()
cm = np.empty((len(cells), T), np.float32)
for k in np.flatnonzero(inu):                                           # the notebook's model fed local rain
    st = stat[ui[k]].copy()
    st[0] = np.log10(770 * np.cos(np.radians(cells[k, 0])))             # the cell's own area
    X = np.c_[R7[k], R30[k], Su[ui[k]], r7[k], r30[k], usoil[k], np.tile(st, (T, 1))]
    cm[k] = model.predict_proba(X)[:, 1]
SC["cell: the notebook's model fed local rain"] = cm
print(f"model scored on local rain in {time.time() - t0:.0f}s")


def ranks(Y, S, w, rows, same_month=False):
    """mid-rank of each flood day among the same cell's non-flood days in the window (optionally same calendar month)"""
    moy = dates.month.to_numpy()[w]
    out = []
    for k in rows:
        y, s = Y[k, w], S[k, w]
        for sel in ([moy == m for m in range(1, 13)] if same_month else [slice(None)]):
            yy, ss = y[sel], s[sel]
            if yy.any() and not yy.all():
                neg = np.sort(ss[~yy])
                r = (np.searchsorted(neg, ss[yy], "left") + np.searchsorted(neg, ss[yy], "right")) / 2 / len(neg)
                out.append(pd.DataFrame({"cell": k, "month": month[w][sel][yy], "rank": r}))
    return pd.concat(out, ignore_index=True)


def block_ci(values, blocks, boot=2000):
    gsum = pd.DataFrame({"v": np.asarray(values), "b": np.asarray(blocks)}).groupby("b")["v"].agg(["sum", "size"]).to_numpy()
    pick = np.random.default_rng(0).integers(0, len(gsum), (boot, len(gsum)))
    return np.quantile(gsum[pick, 0].sum(1) / gsum[pick, 1].sum(1), [.025, .975])


OUTJ = {}


def table(rows, title, names=None, ref="unit: the notebook's model", key=None):
    print(f"\n{title}")
    for pname, a, b in PERIODS:
        w = window(a, b)
        base = ranks(NEWS_C, SC[ref], w, rows) if ref else None
        for name in names or SC:
            r = ranks(NEWS_C, SC[name], w, rows)
            lo, hi = block_ci(r["rank"], r["month"])
            line = (f"  {pname}  {name:46s} {r['rank'].mean():.3f} ({lo:.3f}-{hi:.3f})  top 20/5/1%: "
                    f"{(r['rank'] >= .8).mean():.3f} {(r['rank'] >= .95).mean():.3f} {(r['rank'] >= .99).mean():.3f}")
            if ref and name != ref:
                d = r["rank"] - base["rank"]
                lo, hi = block_ci(d, r["month"])
                line += f"  minus {ref.split(':')[0]} score: {d.mean():+.3f} ({lo:+.3f} to {hi:+.3f})"
            print(line + f"  n={len(r):,}")
            if key:
                e = {"auc": round(float(r["rank"].mean()), 3), "flood_cell_days": len(r)}
                if ref and name != ref:
                    e |= {"minus_reference": round(float(d.mean()), 3), "lo": round(float(lo), 3), "hi": round(float(hi), 3)}
                OUTJ.setdefault(key, {"reference": ref}).setdefault(pname, {})[name] = e


IN = np.flatnonzero(inu & NEWS_C.any(1))
table(IN, "1. Within-cell ROC AUC on news-reported floods, cells inside the 123 tested units (same cell-days for every score)", key="scale")
best = "cell: rain 1 + 3 + 7 + 30 days, unit soil"
BOTH = "cell rain 7 + 30 days + unit's three signals"

# does the answer depend on what kind of unit the cell sits in?
u_parts = shapely.get_num_geometries(polys)
print("\n1b. By kind of unit (2017 on; cell minus unit score in brackets)")
w2 = window(*PERIODS[1][1:])
GROUPS = [("unit in one piece", u_parts[parent] == 1), ("unit of 2-10 pieces", (u_parts[parent] > 1) & (u_parts[parent] <= 10)),
          ("unit of more than 10 pieces", u_parts[parent] > 10), ("unit under 5,000 km2", u_area[parent] < 5000),
          ("unit 5,000-20,000 km2", (u_area[parent] >= 5000) & (u_area[parent] < 20000)), ("unit over 20,000 km2", u_area[parent] >= 20000),
          ("the Jakarta unit", basin_ids[IDN_ROWS][parent] == 5060008510)]
for gname, mask in GROUPS:
    rows = [k for k in IN if mask[k]]
    ru = ranks(NEWS_C, SC["unit: the notebook's model"], w2, rows)
    line = f"  {gname:28s} {len(rows):4d} cells, n={len(ru):6,}: unit model {ru['rank'].mean():.3f}"
    for name in ("cell: rain 7 + 30 days, unit soil", BOTH):
        d = ranks(NEWS_C, SC[name], w2, rows)["rank"] - ru["rank"]
        lo, hi = block_ci(d, ru["month"])
        line += f" | {name.split(': ')[-1][:34]} {d.mean() + ru['rank'].mean():.3f} ({d.mean():+.3f}, {lo:+.3f} to {hi:+.3f})"
    print(line)

# well-known floods: where each score put the day, as a percentile of that place's 1999-2026 days (best of the 3 days either side)
known = json.load(open("data/product_b/known_floods.json", encoding="utf-8"))["floods"]
PCT = {n: None for n in ("unit: the notebook's model", "cell: rain 7 + 30 days", BOTH)}
print("\n1c. Well-known floods: percentile of the day among the place's own days, best of +-3 days (unit model | cell rain | both)")
for f in known:
    k = cid.get((int(round(f["lat"] / 0.25)), int(round(f["lon"] / 0.25))))
    t = int(np.searchsorted(dates.values, np.datetime64(f["date"])))
    if k is None or parent[k] < 0 or t >= T:
        print(f"  {f['name']:40s} {f['date']}  outside the tested units or the weather record")
        continue
    out = []
    for n in PCT:
        s = SC[n][k]
        out.append(np.searchsorted(np.sort(s), s[max(t - 3, 0):t + 4].max(), "right") / T)
    lev = lambda p: "Very high" if p >= .99 else "High" if p >= .95 else "Elevated" if p >= .8 else "Typical"
    print(f"  {f['name']:40s} {f['date']}  " + " | ".join(f"{100 * p:5.1f}% {lev(p):9s}" for p in out))
print("\n2. The same, ranking a flood day only against the cell's non-flood days of the same calendar month")
for pname, a, b in PERIODS:
    for name in ("unit: the notebook's model", "cell: calendar only", "cell: rain 7 + 30 days", best):
        r = ranks(NEWS_C, SC[name], window(a, b), IN, same_month=True)
        print(f"  {pname}  {name:46s} {r['rank'].mean():.3f}  n={len(r):,}")
ALL = np.flatnonzero(NEWS_C.any(1))
table(ALL, "3. Every cell with a news flood, including the 108 units the notebook could not test (cell-only scores)",
      names=["cell: calendar only", "cell: rain 7 + 30 days", "cell: rain 1 + 3 + 7 + 30 days"], ref=None)

# ---------- 4. learning from Indonesian news floods, islands held out in turn ----------
if "--train" in sys.argv:
    labels = json.load(open("data/product_b/idn_labels.json", encoding="utf-8"))["labels"]
    island = np.array([labels[str(int(basin_ids[i]))][0] for i in IDN_ROWS])[np.maximum(parent, 0)]
    w2 = window(*PERIODS[1][1:])
    rng = np.random.default_rng(0)

    def design(k, t):
        st = stat[ui[k]].copy()
        st[:, 0] = np.log10(770 * np.cos(np.radians(cells[k, 0])))
        return np.c_[R1[k, t], R3[k, t], R7[k, t], R30[k, t], r1[k, t], r3[k, t], r7[k, t], r30[k, t], u7[k, t], u30[k, t], usoil[k, t], st]

    MONO = [1] * 11 + [0] * stat.shape[1]
    K, Tt, y = [], [], []
    for k in IN:
        pos = np.flatnonzero(NEWS_C[k, w2]) + w2.start
        if not len(pos):
            continue
        near = np.zeros(T, bool)
        for d in range(-7, 8):
            near[np.clip(pos + d, 0, T - 1)] = True
        cand = np.flatnonzero(~near[w2]) + w2.start
        neg = rng.choice(cand, size=min(len(cand), 4 * len(pos)), replace=False)
        K += [k] * (len(pos) + len(neg)); Tt += list(pos) + list(neg); y += [1] * len(pos) + [0] * len(neg)
    K, Tt, y = map(np.array, (K, Tt, y))
    X = design(K, Tt)
    print(f"\n4. Learning from news floods: {int(y.sum()):,} flood cell-days from 2017 on and {int((1 - y).sum()):,} other days of the same cells")
    SC["cell: model trained on news floods"] = np.full((len(cells), T), np.nan, np.float32)
    params = PARAMS | {"monotonic_cst": MONO}
    for isl in sorted(set(island[IN])):
        held = island[K] == isl
        m = HGB(**params).fit(X[~held], y[~held])
        rows = [k for k in IN if island[k] == isl]
        for k in rows:
            SC["cell: model trained on news floods"][k, w2] = m.predict_proba(design(np.full(w2.stop - w2.start, k), np.arange(w2.start, w2.stop)))[:, 1]
        res = {n: ranks(NEWS_C, SC[n], w2, rows)["rank"].mean() for n in ("unit: the notebook's model", "unit: sum of the three signals", BOTH, "cell: model trained on news floods")}
        print(f"  held out {isl:22s} ({len(rows):4d} cells): " + " | ".join(f"{n.split(': ')[-1][:28]} {v:.3f}" for n, v in res.items()))
    w1 = window(*PERIODS[0][1:])
    m = HGB(**params).fit(X, y)                                         # all islands, 2017 on -> scored on the earlier years
    for k in IN:
        SC["cell: model trained on news floods"][k, w1] = m.predict_proba(design(np.full(w1.stop - w1.start, k), np.arange(w1.start, w1.stop)))[:, 1]
    table(IN, "   Within-cell ROC AUC (2017 on: islands held out in turn; 2002-2016: trained on 2017 on)", key="learning",
          names=["unit: sum of the three signals", "unit: the notebook's model", BOTH, "cell: model trained on news floods"], ref="unit: sum of the three signals")

# ---------- the key numbers, for the notebook text, the site and PLAN.md ----------
OUTJ["cells_in_tested_units_with_news_floods"] = int(len(IN))
json.dump(OUTJ, open("data/product_b/cell_test.json", "w", encoding="utf-8"), indent=1)
print("\nwrote data/product_b/cell_test.json")
