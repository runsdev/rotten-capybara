"""Fetch GEOGLOWS v2 retrospective river discharge for DELUGE basins (the discharge experiment in PLAN.md).

GEOGLOWS v2 (https://geoglows.ecmwf.int, CC BY 4.0; river network from TDX-Hydro, CC BY-SA 4.0; runoff from ERA5)
gives daily discharge for 6.8 million river reaches, 1940 to 2026, as a public Zarr store on AWS.

For each basin the script keeps the reaches whose point lies inside the polygon and that drain no more than the
basin's own area (rivers that rise inside the basin), takes the larger half of them by drained area, and picks up
to K spread evenly over that half, largest first. It saves their daily discharge from START on.

Usage:
  python scripts/fetch_ranges.py https://geoglows-v2.s3.us-west-2.amazonaws.com/tables/v2-model-table.parquet data/geoglows/v2-model-table.parquet
  python scripts/fetch_ranges.py https://geoglows-v2.s3.us-west-2.amazonaws.com/tables/package-metadata-table.parquet data/geoglows/package-metadata-table.parquet
  python scripts/geoglows_discharge.py <whatif data dir> data/geoglows <out.npz> [idn | all | <n>] [K]
With <n>, the Indonesian test basins plus n random basins that do not touch Indonesia are fetched.
Each chunk of the store is about 3 MB and holds 50 reaches, so expect roughly 3 MB of download per reach.
"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numcodecs
import numpy as np
import pandas as pd
import shapely

ZARR = "https://geoglows-v2.s3.us-west-2.amazonaws.com/retrospective/daily.zarr"
START = "1999-01-01"
data_dir, gg_dir, out = sys.argv[1:4]
scope = sys.argv[4] if len(sys.argv) > 4 else "idn"
K = int(sys.argv[5]) if len(sys.argv) > 5 else 4


def get(key, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(f"{ZARR}/{key}", timeout=120) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(2 ** k)


meta = json.loads(get(".zmetadata"))["metadata"]
q_meta = meta["Q/.zarray"]
(ct, cr), (nt, nr) = q_meta["chunks"], q_meta["shape"]
blosc = numcodecs.Blosc()

# reach order along the river axis, and the time axis
n_id_chunks = -(-nr // meta["river_id/.zarray"]["chunks"][0])
with ThreadPoolExecutor(16) as ex:
    river_id = np.concatenate([np.frombuffer(blosc.decode(b), "<i4") for b in ex.map(lambda i: get(f"river_id/{i}"), range(n_id_chunks))])[:nr]
secs = np.concatenate([np.frombuffer(blosc.decode(get(f"time/{i}")), "<f8") for i in range(-(-nt // meta["time/.zarray"]["chunks"][0]))])[:nt]
days = pd.Timestamp("1940-01-01") + pd.to_timedelta(secs, unit="s")
assert (np.diff(secs) == 86400).all(), "time axis is not daily"
t0 = int(np.searchsorted(days.values, np.datetime64(START)))
print(f"{nr:,} reaches, {days[0].date()} to {days[-1].date()}; keeping {nt - t0:,} days from {START}")

# reaches: position on the river axis, coordinates, drained area
tab = pd.read_parquet(os.path.join(gg_dir, "v2-model-table.parquet"), columns=["LINKNO", "DSContArea"])
xy = pd.read_parquet(os.path.join(gg_dir, "package-metadata-table.parquet"), columns=["LINKNO", "lat", "lon"])
tab = tab.merge(xy, on="LINKNO", validate="one_to_one")
tab["pos"] = pd.Series(np.arange(nr), index=river_id).reindex(tab.LINKNO.to_numpy()).to_numpy()
assert tab.pos.notna().all(), "reach missing from the discharge store"

# basins
basins = pd.read_parquet(os.path.join(data_dir, "A_Spatial/basins.geoparquet"), columns=["geometry"])
area = pd.read_csv(os.path.join(data_dir, "A_Spatial/attributes.csv")).set_index("HYBAS_ID").loc[basins.index, "area"].to_numpy()
geom = shapely.from_wkb(basins.geometry.values)
ne = json.load(open(os.path.join(data_dir, "ne_50m_admin_0_countries.geojson"), encoding="utf-8"))
idn_poly = next(shapely.geometry.shape(f["geometry"]) for f in ne["features"] if f["properties"]["ADM0_A3"] == "IDN")
in_idn = shapely.contains(idn_poly, shapely.point_on_surface(geom))
if scope == "idn":
    sel = np.flatnonzero(in_idn)
elif scope == "all":
    sel = np.arange(len(geom))
else:
    rest = np.flatnonzero(~shapely.intersects(idn_poly, geom))
    sel = np.sort(np.r_[np.flatnonzero(in_idn), np.random.default_rng(0).choice(rest, int(scope), replace=False)])
print(f"{len(sel):,} basins selected ({scope})")

# reaches inside each basin that drain no more than the basin's own area
b = shapely.total_bounds(geom[sel])
near = tab[(tab.lon >= b[0]) & (tab.lon <= b[2]) & (tab.lat >= b[1]) & (tab.lat <= b[3])].reset_index(drop=True)
pi, bi = shapely.STRtree(geom[sel]).query(shapely.points(near.lon.to_numpy(), near.lat.to_numpy()), predicate="within")
hit = pd.DataFrame({"k": bi, "km2": near.DSContArea.to_numpy()[pi] / 1e6, "pos": near.pos.to_numpy()[pi].astype(int),
                    "linkno": near.LINKNO.to_numpy()[pi]})
hit = hit[hit.km2 <= 1.05 * area[sel][hit.k.to_numpy()]]
picks = []
for k, grp in hit.groupby("k"):
    top = grp.sort_values("km2", ascending=False).iloc[: max(len(grp) // 2, 1)]
    take = top.iloc[np.unique(np.linspace(0, len(top) - 1, K).round().astype(int))]
    picks.append(take.assign(j=np.arange(len(take))))
picks = pd.concat(picks)
print(f"{picks.k.nunique():,} of {len(sel):,} basins have a reach; {len(picks):,} reaches picked, "
      f"largest per basin drains a median of {picks[picks.j == 0].km2.median():,.0f} km2")

# fetch each needed chunk once; a chunk holds `cr` neighbouring reaches for one block of days
picks["chunk"], picks["col"] = picks.pos // cr, picks.pos % cr
t_chunks = range(t0 // ct, -(-nt // ct))
Q = np.full((len(sel), K, nt - t0), np.nan, np.float32)


def one(item):
    c, grp = item
    parts = [np.frombuffer(blosc.decode(get(f"Q/{tc}.{c}")), "<f4").reshape(ct, cr)[:, grp.col.to_numpy()] for tc in t_chunks]
    return grp, np.concatenate(parts)[t0 - t_chunks[0] * ct: nt - t_chunks[0] * ct]


t_start, groups = time.time(), list(picks.groupby("chunk"))
with ThreadPoolExecutor(16) as ex:
    for done, (grp, series) in enumerate(ex.map(one, groups), 1):
        for n, (k, j) in enumerate(zip(grp.k, grp.j)):
            Q[k, j] = series[:, n]
        if done % 500 == 0:
            print(f"  {done:,} of {len(groups):,} chunks, {time.time() - t_start:.0f}s", flush=True)
wide = lambda col: picks.pivot(index="k", columns="j", values=col).reindex(index=range(len(sel)), columns=range(K)).to_numpy()
np.savez_compressed(out, basin=basins.index.to_numpy()[sel], start=START, Q=Q, drained_km2=wide("km2"),
                    linkno=np.nan_to_num(wide("linkno"), nan=-1).astype("int64"))
print(f"saved {out}: {Q.shape[0]:,} basins x {K} reaches x {Q.shape[2]:,} days, {len(groups):,} chunks in {time.time() - t_start:.0f}s")
