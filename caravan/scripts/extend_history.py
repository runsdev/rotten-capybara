"""Read the full 1999-2021 archive history for every remaining valid sample point, so all basins can use records built
from the same source as the live inputs. Appends rows to data/om_history/{rain,soil}_<year>.npy and updates points.json.
Run from caravan/: .venv/bin/python scripts/extend_history.py
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from openmeteo_history import OUT, YEARS, read_batch  # noqa: E402

P = json.load(open(OUT / "points.json"))
full = [tuple(p) for p in P["full"]]
check = [tuple(p) for p in P["check"]]
cs = np.load(OUT / "check_soil_2021.npy")
known_bad = {p for k, p in enumerate(check) if np.isnan(cs[k]).any()}
in_use = {tuple(p) for b in P["basins"].values() for p in b["points"]}
need = sorted(in_use - set(full) - known_bad)            # includes replacement land points from fix_sea_points.py
print(f"reading 1999-2021 history for {len(need)} more points")
tasks = [(var, y, need) for var in ("rain", "soil") for y in YEARS]
with ProcessPoolExecutor(8) as ex:
    for var, y, arr in ex.map(read_batch, tasks):
        np.save(OUT / f"{var}_{y}.npy", np.concatenate([np.load(OUT / f"{var}_{y}.npy"), arr]))
        print(f"{var} {y}: missing {np.isnan(arr).mean():.2%}", flush=True)
P["full"] = [list(p) for p in full + need]
json.dump(P, open(OUT / "points.json", "w"))
print("done:", len(P["full"]), "points with full history")
