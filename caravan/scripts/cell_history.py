"""Daily ERA5 rain for every 0.25-degree cell of Indonesia, read from Open-Meteo's public archive on AWS (no account).

It is the database the Open-Meteo API serves, so cell histories built from it match what the live site fetches
(checked: daily sums equal the API's precipitation_sum for timezone=UTC). Year files cover 1999-2021; later data is in
21-day chunk files (chunk n starts n x 504 hours after 1970-01-01).

Cells: every grid cell that is at least 10% Indonesian land (Natural Earth 1:50m), plus any cell that holds a
news-reported flood (Groundsource). Resumable: each file is saved as soon as it is read.
Run from caravan/ after scripts/cell_events.py:  .venv/bin/python scripts/cell_history.py
Writes data/cells/cells.json and data/cells/rain.npy (cells x days from 1999-01-01, mm per UTC day, float32).
"""
import json
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import shapely

OUT = Path("data/cells")
RAIN = "openmeteo/data/copernicus_era5/precipitation/"
YEARS = range(1999, 2022)
CHUNK_H = 504
DAY0 = pd.Timestamp("1999-01-01")


def build_cells():
    ne = json.load(open("data/whatif/ne_50m_admin_0_countries.geojson", encoding="utf-8"))
    idn = next(shapely.geometry.shape(f["geometry"]) for f in ne["features"] if f["properties"]["ADM0_A3"] == "IDN")
    shapely.prepare(idn)
    ev = pd.read_parquet(OUT / "idn_events.parquet", columns=["lat", "lon"])
    n_ev = pd.Series(1, index=pd.MultiIndex.from_arrays([np.round(ev.lat / 0.25).astype(int), np.round(ev.lon / 0.25).astype(int)])).groupby(level=[0, 1]).sum()
    x0, y0, x1, y1 = idn.bounds
    cells = []
    for a in range(int(np.floor(y0 / 0.25)), int(np.ceil(y1 / 0.25)) + 1):
        for b in range(int(np.floor(x0 / 0.25)), int(np.ceil(x1 / 0.25)) + 1):
            box = shapely.box(b * 0.25 - 0.125, a * 0.25 - 0.125, b * 0.25 + 0.125, a * 0.25 + 0.125)
            land = shapely.area(shapely.intersection(idn, box)) / 0.0625 if shapely.intersects(idn, box) else 0.0
            n = int(n_ev.get((a, b), 0))
            if land >= 0.1 or n:
                cells.append([a * 0.25, b * 0.25, round(float(land), 3), n])
    json.dump({"cells": cells, "columns": ["lat", "lon", "land_fraction", "news_events"]}, open(OUT / "cells.json", "w"))
    return cells


def read_file(task):
    """One archive file: daily rain for the wanted cells, read as blocks of 6 longitudes (the file's chunk width)."""
    import omfiles
    import s3fs
    name, cells = task
    out = OUT / f"rain_{name}.npy"
    if out.exists():
        return name, None
    ij = [(round((la + 90) / 0.25), round((lo + 180) / 0.25)) for la, lo, *_ in cells]
    blocks = sorted({(i, j // 6 * 6) for i, j in ij})
    local = threading.local()

    def one(b):
        if not hasattr(local, "r"):
            local.r = omfiles.OmFileReader.from_fsspec(s3fs.S3FileSystem(anon=True, default_block_size=1 << 17), RAIN + name + ".om")
        for attempt in range(6):
            try:
                h = np.asarray(local.r[b[0], b[1]:b[1] + 6, :], dtype=np.float64)
                return b, h.reshape(6, -1, 24).sum(-1)
            except Exception as e:
                err = e
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"{name} {b}: {err}")

    with ThreadPoolExecutor(16) as ex:
        got = dict(ex.map(one, blocks))
    arr = np.stack([got[i, j // 6 * 6][j % 6] for i, j in ij]).astype(np.float32)
    np.save(out, arr)
    return name, arr.shape


if __name__ == "__main__":
    cells = build_cells()
    print(f"{len(cells)} cells ({sum(c[2] >= 0.1 for c in cells)} at least 10% land, {sum(c[3] > 0 for c in cells)} with news floods)")
    import omfiles
    import s3fs
    fs = s3fs.S3FileSystem(anon=True)
    last = max(int(f.split("chunk_")[1][:-3]) for f in fs.ls(RAIN) if "chunk_" in f)
    first = int((pd.Timestamp("2022-01-01") - pd.Timestamp("1970-01-01")).days * 24 // CHUNK_H)
    names = [f"year_{y}" for y in YEARS] + [f"chunk_{n}" for n in range(first, last + 1)]
    t0 = time.time()
    with ProcessPoolExecutor(8) as ex:
        for name, shape in ex.map(read_file, [(n, cells) for n in names]):
            if shape:
                print(f"{name}: {shape} ({time.time() - t0:.0f}s)", flush=True)

    # one array from 1999-01-01; chunk files overlap the year files and each other only at their edges
    end = pd.Timestamp("1970-01-01") + pd.Timedelta(hours=(last + 1) * CHUNK_H)
    rain = np.full((len(cells), (end - DAY0).days), np.nan, np.float32)
    for n in names:
        a = np.load(OUT / f"rain_{n}.npy")
        start = pd.Timestamp(f"{n[5:]}-01-01") if n.startswith("year") else pd.Timestamp("1970-01-01") + pd.Timedelta(hours=int(n[6:]) * CHUNK_H)
        s = (start - DAY0).days
        ok = ~np.isnan(a).all(0)                                 # the newest chunk is only partly filled
        rain[:, s:s + a.shape[1]][:, ok] = a[:, ok]
    filled = ~np.isnan(rain).any(0)
    n_days = int(np.flatnonzero(filled)[-1]) + 1
    assert filled[:n_days].all(), "gap in the daily record"
    np.save(OUT / "rain.npy", rain[:, :n_days])
    print(f"rain.npy: {len(cells)} cells x {n_days} days, {DAY0.date()} to {(DAY0 + pd.Timedelta(days=n_days - 1)).date()}")
