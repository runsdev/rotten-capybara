"""Build every basin's reference record from the Open-Meteo archive (the same data the live site fetches), check the
site's method against the DELUGE pipeline the model was tested on, and write the site's basin data.

Run from caravan/ after build_site.py, openmeteo_history.py, fix_sea_points.py and extend_history.py, with the
scikit-learn version the model was saved with (1.6.1):
  <colab-like venv>/bin/python scripts/basin_history.py [acceptance test2_ifs.csv]
Rewrites site/data/basins.json and site/data/basins.geojson from data/site_base/*.base.* (copied from build_site.py's output on
first run), so re-running never duplicates basins.
"""
import json
import os
import shutil
import sys
from pathlib import Path

import joblib
import numcodecs
import numpy as np
import pandas as pd
import shapely

H = Path("data/om_history")
P = json.load(open(H / "points.json"))
full = [tuple(p) for p in P["full"]]
FI = {p: k for k, p in enumerate(full)}
YEARS = range(1999, 2022)
dates = pd.date_range("1999-01-01", "2021-12-31", freq="D")
rain = np.concatenate([np.load(H / f"rain_{y}.npy") for y in YEARS], axis=1)
soil = np.concatenate([np.load(H / f"soil_{y}.npy") for y in YEARS], axis=1)
assert rain.shape == soil.shape == (len(full), len(dates)), (rain.shape, len(dates))
bad = {p for k, p in enumerate(full) if np.isnan(soil[k]).any() or np.isnan(rain[k]).any()}
print(f"{len(full)} points with 1999-2021 history; {len(bad)} unusable (sea cells)")

model = joblib.load("data/product_b/whatif_model.joblib")
meta = json.load(open("data/product_b/whatif_meta.json"))
Q = np.array(meta["record_quantiles"])
static_ba = {int(k): v for k, v in json.load(open("data/product_b/l6_catchments.json"))["static"].items()}
MB = {b["id"]: b for b in meta["basins"]}
LEVELS = [(0.99, 3), (0.95, 2), (0.80, 1), (0.0, 0)]
lvl = lambda p: np.select([np.asarray(p) >= c for c, _ in LEVELS], [v for _, v in LEVELS])


def site_pct(rec, p):
    """Percentile exactly as site/whatif.js computes it from the stored quantiles."""
    rec, p = np.asarray(rec), np.atleast_1d(p)
    k = np.clip(np.searchsorted(rec, p, "right") - 1, 0, len(rec) - 1)
    k1 = np.minimum(k + 1, len(rec) - 1)
    span = np.where(rec[k1] > rec[k], rec[k1] - rec[k], 1)
    return np.where(p < rec[0], 0.0, Q[k] + np.where(rec[k1] > rec[k], (Q[k1] - Q[k]) * (p - rec[k]) / span, 0))


def rolling(r, k):
    cs = np.r_[0, np.cumsum(r)]
    t = np.arange(len(r))
    return cs[t + 1] - cs[np.maximum(t + 1 - k, 0)]


def score(c, stat, r7, r30, s):
    X = np.c_[r7, r30, s, r7 / c["q7"], r30 / c["q30"], (s - c["s_lo"]) / (c["s_hi"] - c["s_lo"]), np.tile(stat, (len(r7), 1))]
    return model.predict_proba(X)[:, 1]


def record_from(r, s, stat):
    r7, r30 = rolling(r, 7), rolling(r, 30)
    c = {"q7": float(np.quantile(r7, 0.99) + 1e-3), "q30": float(np.quantile(r30, 0.99) + 1e-3),
         "s_lo": float(np.quantile(s, 0.01)), "s_hi": float(np.quantile(s, 0.99) + 1e-4)}
    sc = score(c, stat, r7, r30, s)
    c |= {"record": np.quantile(sc, Q).tolist(), "r7_med": float(np.median(r7)), "r30_med": float(np.median(r30)),
          "r7_max": float(r7.max()), "r30_max": float(r30.max())}
    return c, r7, r30


def valid_points(bid):
    return [p for p in P["basins"][str(bid)]["points"] if tuple(p) not in bad and tuple(p) in FI]


def series(pts):
    k = [FI[tuple(p)] for p in pts]
    return rain[k].mean(0), soil[k].mean(0)


# ---------- DELUGE pipeline (what the model was tested on) ----------
def read_zarr_v3(path):
    m = json.load(open(os.path.join(path, "zarr.json")))
    shape, chunk = m["shape"], m["chunk_grid"]["configuration"]["chunk_shape"]
    dt = np.dtype({"float32": "f4", "int64": "i8"}[m["data_type"]])
    out = np.full(shape, np.nan if dt.kind == "f" else 0, dt)
    for idx in np.ndindex(*[-(-s // c) for s, c in zip(shape, chunk)]):
        f = os.path.join(path, "c", *map(str, idx))
        if not os.path.exists(f):
            continue
        raw = open(f, "rb").read()
        for c in reversed(m["codecs"]):
            if c["name"] == "blosc": raw = numcodecs.Blosc().decode(raw)
            elif c["name"] == "zstd": raw = numcodecs.Zstd().decode(raw)
            elif c["name"] == "bytes": arr = np.frombuffer(raw, dtype=dt).reshape(chunk)
        sl = tuple(slice(i * c, min((i + 1) * c, s)) for i, c, s in zip(idx, chunk, shape))
        out[sl] = arr[tuple(slice(0, x.stop - x.start) for x in sl)]
    return out


Z = "data/deluge/B_Timeseries/meteorology.zarr"
ddates = pd.Timestamp("1970-01-01") + pd.to_timedelta(read_zarr_v3(f"{Z}/date"), unit="D")
drow = {int(b): i for i, b in enumerate(read_zarr_v3(f"{Z}/basin"))}
DP = np.nan_to_num(read_zarr_v3(f"{Z}/total_precipitation"), nan=0.0); DP[DP < 0] = 0
DS = read_zarr_v3(f"{Z}/volumetric_soil_water_layer_1")

# ---------- check: site method (archive inputs + archive record) vs DELUGE pipeline, all tested basins, 2002-2016 ----------
win = (dates >= "2002-01-01") & (dates <= "2016-12-31")
tw = np.searchsorted(ddates.values, dates[win].values)
rows, floods, records = [], [], {}
for bid, mb in MB.items():
    pts = valid_points(bid)
    if not pts:
        continue
    r, s = series(pts)
    c, r7, r30 = record_from(r, s, mb["stat"])
    records[bid] = c
    i = drow[bid]
    d7, d30, ds = rolling(DP[i], 7), rolling(DP[i], 30), DS[i]
    rec_d = np.sort(score(mb, mb["stat"], d7, d30, ds))
    p_site = site_pct(c["record"], score(c, mb["stat"], r7[win], r30[win], s[win]))
    p_del = np.searchsorted(rec_d, score(mb, mb["stat"], d7[tw], d30[tw], ds[tw]), "right") / len(rec_d)
    rows.append(pd.DataFrame({"basin": bid, "date": dates[win], "site": p_site, "deluge": p_del}))
    fd = pd.to_datetime([f["date"] for f in mb["floods"]])
    floods.append(pd.DataFrame({"basin": bid, "date": fd[(fd >= "2002-01-01") & (fd <= "2016-12-31")]}))
v = pd.concat(rows)
fl = pd.concat(floods).merge(v, on=["basin", "date"])
agree_era5 = float(np.mean(lvl(v.site) == lvl(v.deluge)))
gap = (v.site - v.deluge).abs()
print(f"site method vs DELUGE pipeline, {v.basin.nunique()} tested basins x {len(v) // v.basin.nunique()} days (2002-2016):")
print(f"  same level {agree_era5:.1%}; percentile gap median {gap.median() * 100:.1f}, p90 {gap.quantile(0.9) * 100:.1f} points")
print(f"  on the {len(fl)} mapped flood days: mean percentile site {fl.site.mean():.3f} vs DELUGE {fl.deluge.mean():.3f}; "
      f"in top 5%: site {np.mean(fl.site >= 0.95):.0%} vs DELUGE {np.mean(fl.deluge >= 0.95):.0%}")

# ECMWF IFS inputs (cached 2018 test, 6 basins, 4 points) against the archive records
agree_ifs = None
ifs_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if ifs_csv and ifs_csv.exists():
    t2 = pd.read_csv(ifs_csv, parse_dates=["date"])
    t2 = t2[t2.basin.isin(records)]
    p_site = np.concatenate([site_pct(records[b]["record"], score(records[b], MB[b]["stat"], g.o7.values, g.o30.values, g.osoil.values))
                             for b, g in t2.groupby("basin")])
    p_del = np.concatenate([g.p_del.values for _, g in t2.groupby("basin")])
    agree_ifs = float(np.mean(lvl(p_site) == lvl(p_del)))
    print(f"ECMWF IFS inputs (2018, {t2.basin.nunique()} basins): same level as DELUGE pipeline {agree_ifs:.1%}")

# ---------- write the site's basin data ----------
ISLANDS = [("Papua", "Papua"), ("Maluku", "Maluku"), ("Kalimantan", "Kalimantan"), ("Sulawesi", "Sulawesi"), ("Gorontalo", "Sulawesi"),
           ("Nusa Tenggara", "Bali & Nusa Tenggara"), ("Bali", "Bali & Nusa Tenggara"), ("Jawa", "Java"), ("Jakarta", "Java"),
           ("Banten", "Java"), ("Yogyakarta", "Java")]
pv = [f for f in json.load(open("data/ref/ne_10m_admin_1_states_provinces.geojson"))["features"] if f["properties"]["adm0_a3"] == "IDN"]
ptree = shapely.STRtree([shapely.geometry.shape(f["geometry"]) for f in pv])
BASE = Path("data/site_base")                                   # build_site.py's output, kept outside the deploy folder
BASE.mkdir(parents=True, exist_ok=True)
for name in ("basins.json", "basins.geojson"):
    stem, ext = name.split(".")
    if not (BASE / f"{stem}.base.{ext}").exists():
        shutil.copy(f"site/data/{name}", BASE / f"{stem}.base.{ext}")
site = json.load(open(BASE / "basins.base.json"))
geo = json.load(open(BASE / "basins.base.geojson"))
gshape = {f["properties"]["id"]: shapely.geometry.shape(f["geometry"]) for f in geo["features"]}
out = []
for b in site["basins"]:                                         # tested basins: archive record, DELUGE statics
    if b["id"] in records:
        out.append(b | records[b["id"]] | {"points": valid_points(b["id"]), "record_years": "1999–2021", "tested": True})
for bid_s, pb in P["basins"].items():                            # basins with no mapped floods
    bid = int(bid_s)
    if not pb["new"]:
        continue
    pts = valid_points(bid)
    if not pts:
        continue
    r, s = series(pts)
    c, *_ = record_from(r, s, static_ba[bid])
    prov = pv[ptree.nearest(shapely.point_on_surface(gshape[bid]))]["properties"]["name"]
    out.append({"id": bid, "city": None, "island": next((g for k, g in ISLANDS if k in prov), "Sumatra"), "province": prov,
                "stat": static_ba[bid], "floods": [], "points": pts, "record_years": "1999–2021", "tested": False, **c})
site["basins"] = out
ok = {b["id"] for b in out}
for f in geo["features"]:
    f["properties"]["ok"] = int(f["properties"]["id"] in ok)
site["agreement"] = {"era5": round(agree_era5, 3), "ifs": round(agree_ifs, 3) if agree_ifs is not None else site["agreement"]["ifs"]}
json.dump(site, open("site/data/basins.json", "w"), separators=(",", ":"))
json.dump(geo, open("site/data/basins.geojson", "w"), separators=(",", ":"))
print(f"site: {len(out)} basins ({sum(b['tested'] for b in out)} tested, {sum(not b['tested'] for b in out)} without mapped floods); "
      f"unavailable: {sum(1 for f in geo['features'] if not f['properties']['ok'])}")
