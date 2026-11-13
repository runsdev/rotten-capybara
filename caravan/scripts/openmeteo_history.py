"""Daily rain and topsoil moisture at every sample point, read from Open-Meteo's public archive on AWS (no account).

It is the database the Open-Meteo API serves (ERA5 rain on 0.25 degrees, ERA5-Land soil on 0.1 degrees), so basin
histories built from it match the live site's inputs. Year files cover 1999-2021; 2022+ is split into small chunks
and skipped. Resumable: each (variable, year) is saved as soon as it is read.

Points: all sample points of the 108 basins without a DELUGE record, plus the 12 acceptance-test basins (to check the
method against DELUGE); for every other basin, one year of soil to find points that fall on sea cells.
Run from caravan/: .venv/bin/python scripts/openmeteo_history.py
"""
import json
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import omfiles
import pyogrio
import s3fs
import shapely

sys.path.insert(0, str(Path(__file__).parent))
from points import era5_index, era5land_index, sample_points  # noqa: E402

OUT = Path("data/om_history")
OUT.mkdir(parents=True, exist_ok=True)
PATH = {"rain": "openmeteo/data/copernicus_era5/precipitation/year_{y}.om",
        "soil": "openmeteo/data/copernicus_era5_land/soil_moisture_0_to_7cm/year_{y}.om"}
YEARS = range(1999, 2022)
TEST = [5060008510, 5060010710, 5060009510, 5060005140, 5060003180, 5060004000, 5060015660, 5060021180,
        5060015870, 5060031240, 5060047230, 5060011560]


def build_points():
    site = json.load(open("site/data/basins.json"))
    known = {b["id"]: [tuple(p) for p in b["points"]] for b in site["basins"]}
    cat = json.load(open("data/product_b/l6_catchments.json"))
    _, t = pyogrio.read_arrow("data/hydroatlas/BasinATLAS_v10_shp/BasinATLAS_v10_lev06.shp", bbox=(90, -15, 150, 10), columns=["HYBAS_ID"])
    l6 = t.to_pandas()
    geom = dict(zip(l6.HYBAS_ID, shapely.from_wkb(l6[next(c for c in l6.columns if "geom" in c.lower())].values)))
    new = {int(k): sample_points(shapely.union_all([geom[m] for m in v])) for k, v in cat["members"].items() if int(k) not in known}
    basins = {**{k: {"points": v, "new": False} for k, v in known.items()}, **{k: {"points": v, "new": True} for k, v in new.items()}}
    full = sorted({p for k, b in basins.items() if b["new"] or k in TEST for p in b["points"]})
    check = sorted({p for b in basins.values() for p in b["points"]} - set(full))
    json.dump({"basins": {str(k): v for k, v in basins.items()}, "full": full, "check": check}, open(OUT / "points.json", "w"))
    return full, check


def read_batch(task):
    var, year, pts = task
    path = PATH[var].format(y=year)
    local = threading.local()

    def one(p):
        if not hasattr(local, "r"):
            local.r = omfiles.OmFileReader.from_fsspec(s3fs.S3FileSystem(anon=True, default_block_size=1 << 20), path)
        i, j = era5_index(*p) if var == "rain" else era5land_index(*p)
        for attempt in range(5):
            try:
                h = np.asarray(local.r[i, j, :], dtype=np.float64).reshape(-1, 24)
                return h.sum(1) if var == "rain" else h.mean(1)
            except Exception:
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"{var} {year} {p}: read failed")

    with ThreadPoolExecutor(12) as ex:
        return var, year, np.array(list(ex.map(one, pts)), dtype=np.float32)


if __name__ == "__main__":
    full, check = build_points()
    print(f"{len(full)} points with full 1999-2021 history, {len(check)} points checked for sea cells")
    tasks = []
    for var in ("rain", "soil"):
        for y in YEARS:
            if not (OUT / f"{var}_{y}.npy").exists():
                tasks.append((var, y, full))
    if not (OUT / "check_soil_2021.npy").exists():
        tasks.append(("soil", 2021, check))
    t0 = time.time()
    with ProcessPoolExecutor(8) as ex:
        for var, year, arr in ex.map(read_batch, tasks):
            name = f"check_soil_{year}.npy" if arr.shape[0] == len(check) and len(check) != len(full) else f"{var}_{year}.npy"
            np.save(OUT / name, arr)
            print(f"{name}: {arr.shape}, missing {np.isnan(arr).mean():.2%}  ({time.time() - t0:.0f}s)", flush=True)
    print("done")
