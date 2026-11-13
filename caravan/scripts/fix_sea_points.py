"""Replace sample points that fall on sea cells (no ERA5-Land soil value, so the live API returns null).

For each basin left with no valid point, pick up to 3 ERA5-Land land cells nearest the basin's interior point,
checked to have soil values, and read their full 1999-2021 history if the basin has no DELUGE record.
Updates data/om_history/points.json and appends the new points' rows to the yearly arrays.
Run from caravan/ after openmeteo_history.py: .venv/bin/python scripts/fix_sea_points.py
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).parent))
from openmeteo_history import OUT, YEARS, read_batch  # noqa: E402

P = json.load(open(OUT / "points.json"))
full = [tuple(p) for p in P["full"]]
check = [tuple(p) for p in P["check"]]
fs = np.concatenate([np.load(OUT / f"soil_{y}.npy") for y in YEARS], axis=1)
cs = np.load(OUT / "check_soil_2021.npy")
bad = {p for k, p in enumerate(full) if np.isnan(fs[k]).any()} | {p for k, p in enumerate(check) if np.isnan(cs[k]).any()}
geo = {f["properties"]["id"]: shapely.geometry.shape(f["geometry"]) for f in json.load(open("site/data/basins.geojson"))["features"]}
todo = [int(b) for b, v in P["basins"].items() if not [p for p in v["points"] if tuple(p) not in bad]]
print("basins without a valid point:", todo)

cands = {}
for bid in todo:
    g = geo[bid]
    c = shapely.point_on_surface(g)
    x0, y0, x1, y1 = g.buffer(0.3).bounds
    cells = [(round(y, 1), round(x, 1)) for y in np.arange(np.floor(y0 * 10) / 10, y1, 0.1) for x in np.arange(np.floor(x0 * 10) / 10, x1, 0.1)]
    cells.sort(key=lambda p: (not g.contains(shapely.Point(p[1], p[0])), (p[0] - c.y) ** 2 + (p[1] - c.x) ** 2))
    cands[bid] = cells[:40]                                    # cells inside the basin first, then the nearest outside
pool = sorted({p for v in cands.values() for p in v})
_, _, soil21 = read_batch(("soil", 2021, pool))
ok = {p for p, s in zip(pool, soil21) if not np.isnan(s).any()}
chosen = {bid: [p for p in cands[bid] if p in ok][:3] for bid in todo}
print({bid: v for bid, v in chosen.items()})

need = sorted({p for bid, v in chosen.items() if P["basins"][str(bid)]["new"] for p in v} - set(full))
if need:
    tasks = [(var, y, need) for var in ("rain", "soil") for y in YEARS]
    with ProcessPoolExecutor(8) as ex:
        for var, y, arr in ex.map(read_batch, tasks):
            np.save(OUT / f"{var}_{y}.npy", np.concatenate([np.load(OUT / f"{var}_{y}.npy"), arr]))
    P["full"] = [list(p) for p in full + need]
    print(f"read 1999-2021 history for {len(need)} replacement points")
for bid, v in chosen.items():
    P["basins"][str(bid)]["points"] = [list(p) for p in v]
json.dump(P, open(OUT / "points.json", "w"))
print("still without a valid point:", [b for b, v in chosen.items() if not v])
