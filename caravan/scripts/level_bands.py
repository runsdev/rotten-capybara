"""What each percentage on the What-If scale means: how often floods fell in each band of a unit's own days.

Runs the English What-If notebook's code up to its alert-level table (the data must already be on disk), then, for
the satellite test and both news periods, counts the flood days whose score fell in each percentile band of the
unit's record. "lift" is how many times more often a flood was on record on such days than on an average day of the
same unit (1 = average). The site's scale and the README table are read from the output.
Run from caravan/:  WHATIF_DATA=data/whatif python scripts/level_bands.py   (about 2 minutes)
"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import nbformat
import numpy as np
import pandas as pd

OUT = sys.argv[1] if len(sys.argv) > 1 else "data/product_b/level_bands.json"
nb = nbformat.read("notebooks/indonesia_flood_whatif.ipynb", 4)
ns = {}
for i, c in enumerate(nb.cells):
    if c.cell_type != "code" or i == 1:          # cell 1 is the %pip install
        continue
    src = "\n".join(l for l in c.source.splitlines() if not l.lstrip().startswith(("%", "!")))
    exec(compile(src, f"cell{i}", "exec"), ns)
    if "BOTH_LEVELS =" in c.source:
        break

EDGES = [0.0, 0.5, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0000001]
out = {}

# satellite test: each mapped flood day's rank among its unit's non-flood days (Section 5)
r = ns["ranks"]["model"]["rank"].to_numpy()
rows = []
for lo, hi in zip(EDGES[:-1], EDGES[1:]):
    share = float(((r >= lo) & (r < hi)).mean())
    rows.append({"band": f"{lo:.2f}-{min(hi, 1):.2f}", "flood_share": round(share, 5), "lift": round(share / (min(hi, 1) - lo), 2)})
out["satellite"] = {"flood_days": int(len(r)), "bands": rows}
# the run must reproduce the notebook's stored result: the bands from 80% up add up to the Elevated reach
reach = json.load(open("data/product_b/whatif_meta.json", encoding="utf-8"))["reach"]
assert abs(sum(b["flood_share"] for b in rows[3:]) - reach["Elevated"]) < 0.005

# news test: every day ranked among all its unit's days in the period; band precision over base rate
for name, a, b in ns["PERIODS"]:
    w = ns["window"](a, b)
    y, s = ns["NEWS"][:, w].astype(bool), ns["DAILY"]["model"][:, w]
    pct = (pd.DataFrame(s).rank(axis=1).to_numpy() - 0.5) / s.shape[1]
    base = y.mean()
    rows = []
    for lo, hi in zip(EDGES[:-1], EDGES[1:]):
        band = (pct >= lo) & (pct < hi)
        rows.append({"band": f"{lo:.2f}-{min(hi, 1):.2f}", "flood_share": round(float((band & y).sum() / y.sum()), 5),
                     "lift": round(float((band & y).sum() / band.sum() / base), 2)})
    out[f"news {name}"] = {"flood_days": int(y.sum()), "base_rate": round(float(base), 4), "bands": rows}

json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(out, indent=1))
