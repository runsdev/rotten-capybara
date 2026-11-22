"""Local rain reference for the live site, and local rain percentiles for the well-known floods.

For every 0.25-degree cell (scripts/cell_history.py) this stores quantiles of its 7-day rain over 1999-2025, so the
site can say how unusual the rain at the chosen point is, next to the level of the whole unit. The unit level stays
the tested score: scripts/cell_experiment.py found that local rain alone ranks reported floods no better.

Run from caravan/:  .venv/bin/python scripts/build_cells.py
Writes site/data/cells.json and the field local_rain7_pct in data/product_b/known_floods.json.
"""
import json

import numpy as np
import pandas as pd

LEVELS = [0, .1, .2, .3, .4, .5, .6, .7, .8, .85, .9, .92, .94, .95, .96, .97, .98, .99, .995, .999, 1]
cells = json.load(open("data/cells/cells.json"))["cells"]
rain = np.load("data/cells/rain.npy").astype(np.float64)
days = pd.date_range("1999-01-01", periods=rain.shape[1])
ref = np.asarray(days <= "2025-12-31")

c = np.concatenate([np.zeros((len(rain), 1)), np.cumsum(rain, axis=1)], axis=1)
R7 = np.empty(rain.shape)
R7[:, 6:] = c[:, 7:] - c[:, :-7]
R7[:, :6] = c[:, 1:7]
q = np.quantile(R7[:, ref], LEVELS, axis=1).T                       # cells x levels, mm
site = {"levels": LEVELS, "record_years": "1999–2025", "unit": "0.1 mm of rain over 7 days",
        "source": "ERA5 hourly precipitation (Copernicus Climate Change Service) via Open-Meteo's public archive, CC BY 4.0",
        "cells": {f"{round(la * 4)},{round(lo * 4)}": np.round(v * 10).astype(int).tolist() for (la, lo, *_), v in zip(cells, q)}}
json.dump(site, open("site/data/cells.json", "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)

cid = {(round(la * 4), round(lo * 4)): k for k, (la, lo, *_) in enumerate(cells)}
doc = json.load(open("data/product_b/known_floods.json", encoding="utf-8"))
for f in doc["floods"]:
    k, t = cid.get((round(f["lat"] / 0.25), round(f["lon"] / 0.25))), int(np.searchsorted(days.values, np.datetime64(f["date"])))
    best = R7[k, max(t - 3, 0):t + 4].max()
    f["local_rain7_mm"] = round(float(best), 1)
    f["local_rain7_pct"] = round(100 * float((R7[k, ref] <= best).mean()), 1)
with open("data/product_b/known_floods.json", "w", encoding="utf-8") as fh:
    fh.write('{\n "note": ' + json.dumps(doc["note"], ensure_ascii=False) + ',\n "floods": [\n'
             + ",\n".join("  " + json.dumps(f, ensure_ascii=False) for f in doc["floods"]) + "\n ]\n}\n")
size = len(json.dumps(site, separators=(",", ":")))
print(f"site/data/cells.json: {len(cells)} cells x {len(LEVELS)} quantiles, {size / 1e3:.0f} kB")
for f in doc["floods"]:
    print(f"  {f['name']:42s} {f['date']}  7-day rain {f['local_rain7_mm']:6.1f} mm, higher than {f['local_rain7_pct']:5.1f}% of the cell's days")
