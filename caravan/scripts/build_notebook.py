"""Write notebooks/indonesia_flood_whatif.ipynb (self-contained; runs in Google Colab or any Jupyter).

Basin labels for Indonesia (island, province, city) are embedded from labels.json, computed locally from
Natural Earth admin-1 (public domain) so the notebook does not need the 40 MB provinces file.
The news-reported flood days of the second test (Groundsource, CC BY 4.0) are embedded the same way, from the
extract that scripts/groundsource_extract.py writes, so the notebook needs no second download.
Usage: .venv/bin/python scripts/build_notebook.py <labels.json> [groundsource_idn.json] [--id] [--strings]
(any Python with nbformat)

--id writes the Bahasa Indonesia version, notebooks/indonesia_flood_whatif_id.ipynb. Its text is in
scripts/notebook_id.py, which checks every Indonesian cell against the English cell below, so edit both together.
--strings (with --id) also prints how each string in the code was translated.
"""
import json
import sys
from pathlib import Path

import nbformat as nbf

args = [a for a in sys.argv[1:] if not a.startswith("--")]
labels = json.load(open(args[0], encoding="utf-8"))
LABELS = {int(k): v for k, v in labels["labels"].items()}
CITIES = {int(k): v for k, v in labels["cities"].items()}
news = json.load(open(args[1] if len(args) > 1 else "data/product_b/groundsource_idn.json", encoding="utf-8"))
KNOWN = json.load(open("data/product_b/known_floods.json", encoding="utf-8"))["floods"]   # written by hand; local rain from build_cells.py
NEWS_INFO = {k: v for k, v in news.items() if k != "basins"}
NEWS_BITS = "{\n" + ",\n".join(f'    "{b}": "{s}"' for b, s in news["basins"].items()) + "\n}"

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md(r"""# Indonesia Flood What-If

Predict how likely a **satellite-visible river flood** is in an Indonesian river basin, given recent rain and soil wetness. A basin here is a HydroBASINS unit, not one of Indonesia's official river basins; Section 2 explains.

This notebook runs end to end on open data:

1. Downloads only the parts it needs (533 MB) from [DELUGE](https://zenodo.org/records/23733318), which links 43,978 satellite-mapped flood days to 11,124 river basins worldwide, with daily ERA5-Land weather from 1999 to 2026. DELUGE is CC BY 4.0; the flood maps it draws on (Global Flood Database, UNOSAT, WorldFloods) remain under their providers' terms.
2. Builds features: rain over the last 7 and 30 days and topsoil moisture, both raw and relative to each basin's own record.
3. Trains a gradient-boosted model on every basin outside Indonesia. "No flood" examples come from other days in the same basin, so the model learns *when* floods happen, not *where satellites looked*.
4. Tests on Indonesia's 123 basins and 416 mapped flood days, after cross-validating on unseen basins worldwide. The model is compared with scores that need no training: each signal on its own, the three signals added up, and the calendar alone.
5. Tests again on a record the model never saw and that was collected in a different way: floods reported in the news ([Groundsource](https://zenodo.org/records/18647054), CC BY 4.0), with more than 58,000 flood days in the same basins.
6. Checks the model against floods that everyone remembers, and reports a test on a 28 km grid.
7. Ends **ready for input**: call `predict(...)` or use the sliders.

**What the tests show, in short.**
- The model ranks Indonesian flood days well above chance: ROC AUC within basins is 0.787 on satellite-mapped floods, and 0.781 and 0.765 on news-reported floods.
- Part of that is the season. A score that knows only the date reaches 0.66 to 0.76, and ranked within the same calendar month the model scores 0.67 to 0.73.
- In Indonesia the trained model does no better than its three input signals added up (0.784, 0.780 and 0.765). Worldwide it does (0.815 against 0.747).
- It is at its best when rain is widespread and lasts for days, and weak for local storms inside a large basin.

**Runtime:** about 4 minutes from an empty folder on 2 CPU cores, the size of Colab's free tier (measured: 2.6 minutes to download 533 MB from Zenodo, whose speed varies, and about 1.7 minutes to compute). Peak memory is 3.2 GB. Use *Runtime → Run all*; no GPU is needed. Setting `RUN_ABLATIONS = True` adds four comparison models, about 40 seconds more.

**What it predicts, and what it does not.** Flood days come from satellite images (MODIS, Sentinel and others). Floods under cloud and small floods are often missed, so a "no flood" day may still have flooded. The output is a ranking of how flood-prone the conditions are *for that basin*, not a warning or a probability you can act on. Nearly half of the mapped flood days (46%) fell on days the model rates as ordinary, so a low level never means that no flood can happen.

*Versi bahasa Indonesia: `indonesia_flood_whatif_id.ipynb`.*
"""),
code(r"""# Packages. Colab already has most of them; numcodecs reads the compressed weather arrays.
# pip may say "you may need to restart the kernel": not needed here, nothing it installs was loaded yet.
%pip install -q numcodecs pyarrow shapely scikit-learn ipywidgets matplotlib joblib"""),
code(r"""import io, os, re, json, time, zlib, base64, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

DATA_DIR = os.environ.get("WHATIF_DATA", "flood_whatif_data")
DELUGE_ZIP = "https://zenodo.org/api/records/23733318/files/DELUGE_Spatial_Timeseries.zip/content"
NE_COUNTRIES = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_admin_0_countries.geojson"
RUN_ABLATIONS = os.environ.get("WHATIF_ABLATIONS") == "1"   # set to True to also train four comparison models
os.makedirs(DATA_DIR, exist_ok=True)
rng = np.random.default_rng(0)"""),
md(r"""## 1. Download the open data

DELUGE ships as one 6.4 GB zip. Instead of downloading all of it, the code reads the zip's table of contents over HTTP and fetches only the members it needs, several at a time. Each file is checked against the checksum stored in the zip, and files already on disk are skipped, so re-running is cheap."""),
code(r"""UA = {"User-Agent": "indonesia-flood-whatif-notebook"}

def http_get(url, start=None, end=None, tries=7):
    headers = dict(UA)
    if start is not None:
        headers["Range"] = f"bytes={start}-{end}"
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=180) as r:
                data, info = r.read(), r.headers
            if start is not None and len(data) != end - start + 1:
                raise IOError(f"short read: {len(data)} of {end - start + 1} bytes")
            return data, info
        except Exception as e:
            if k == tries - 1:
                raise
            wait = min(60, 2 ** k)
            print(f"  retrying in {wait}s after: {e}")
            time.sleep(wait)


class RemoteFile(io.RawIOBase):
    # Seekable read-only view of a URL, so the zipfile module can read the archive's directory.
    def __init__(self, url):
        self.url, self.pos = url, 0
        self.size = int(re.search(r"/(\d+)$", http_get(url, 0, 0)[1]["Content-Range"]).group(1))
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = (off, self.pos + off, self.size + off)[whence]
        return self.pos
    def readinto(self, b):
        if self.pos >= self.size:
            return 0
        data = http_get(self.url, self.pos, min(self.pos + len(b), self.size) - 1)[0]
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)


def fetch_zip_members(url, pattern, out_dir, workers=8, part=16 << 20, slack=64 << 10):
    remote = RemoteFile(url)
    zf = zipfile.ZipFile(io.BufferedReader(remote, buffer_size=1 << 20))
    want = [i for i in zf.infolist() if not i.is_dir() and re.match(pattern, i.filename)]
    todo = [i for i in want if not (os.path.exists(os.path.join(out_dir, i.filename))
                                    and os.path.getsize(os.path.join(out_dir, i.filename)) == i.file_size)]
    print(f"{len(want)} files wanted, {len(todo)} to download ({sum(i.compress_size for i in todo) / 1e6:.0f} MB)")
    end = lambda i: i.header_offset + 30 + len(i.filename.encode()) + slack + i.compress_size
    # neighbouring small members share one request; big members are split into parallel parts
    groups, cur = [], []
    for i in sorted(todo, key=lambda i: i.header_offset):
        if cur and (end(i) - cur[0].header_offset > part or i.compress_size > part):
            groups.append(cur); cur = []
        cur.append(i)
        if i.compress_size > part:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    jobs = []
    for gi, g in enumerate(groups):
        a, b = g[0].header_offset, min(end(g[-1]), remote.size) - 1
        jobs += [(gi, s, min(s + part, b + 1) - 1) for s in range(a, b + 1, part)]
    with ThreadPoolExecutor(workers) as ex:
        parts = list(ex.map(lambda j: (j[0], j[1], http_get(url, j[1], j[2])[0]), jobs))
    done = 0
    for gi, g in enumerate(groups):
        buf = b"".join(d for k, _, d in sorted(parts, key=lambda p: p[1]) if k == gi)
        base = g[0].header_offset
        for i in g:
            h = i.header_offset - base
            assert buf[h:h + 4] == b"PK\x03\x04", f"bad local header for {i.filename}"
            n, e = int.from_bytes(buf[h + 26:h + 28], "little"), int.from_bytes(buf[h + 28:h + 30], "little")
            raw = buf[h + 30 + n + e: h + 30 + n + e + i.compress_size]
            data = raw if i.compress_type == zipfile.ZIP_STORED else zlib.decompress(raw, -15)
            assert zlib.crc32(data) & 0xFFFFFFFF == i.CRC, f"checksum mismatch for {i.filename}"
            path = os.path.join(out_dir, i.filename)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            done += 1
    print(f"downloaded and verified {done} files")


t0 = time.time()
fetch_zip_members(DELUGE_ZIP,
                  r"^(A_Spatial/(attributes\.csv|basins\.geoparquet)$|B_Timeseries/meteorology\.zarr/"
                  r"(basin|date|total_precipitation|volumetric_soil_water_layer_1)/)", DATA_DIR)
ne_path = os.path.join(DATA_DIR, "ne_50m_admin_0_countries.geojson")
if not os.path.exists(ne_path):
    open(ne_path, "wb").write(http_get(NE_COUNTRIES)[0])
print(f"data ready in {time.time() - t0:.0f}s")"""),
md(r"""## 2. Load the weather and the flood record

The weather is stored as Zarr v3 arrays. A small reader decodes the chunks with `numcodecs` directly, which avoids version clashes with whatever `zarr` package the runtime has."""),
code(r"""import numcodecs

def read_zarr_v3(path):
    meta = json.load(open(os.path.join(path, "zarr.json")))
    shape, chunk = meta["shape"], meta["chunk_grid"]["configuration"]["chunk_shape"]
    dtype = np.dtype({"float32": "f4", "float64": "f8", "int64": "i8", "int32": "i4"}[meta["data_type"]])
    out = np.full(shape, meta.get("fill_value", 0) if dtype.kind != "f" else np.nan, dtype)
    for idx in np.ndindex(*[-(-s // c) for s, c in zip(shape, chunk)]):
        chunk_path = os.path.join(path, "c", *map(str, idx))
        if not os.path.exists(chunk_path):      # zarr omits chunks that hold only the fill value
            continue
        raw = open(chunk_path, "rb").read()
        for c in reversed(meta["codecs"]):
            name = c["name"]
            if name == "blosc":
                raw = numcodecs.Blosc().decode(raw)
            elif name == "zstd":
                raw = numcodecs.Zstd().decode(raw)
            elif name == "gzip":
                raw = numcodecs.GZip().decode(raw)
            elif name == "bytes":
                endian = "<" if c.get("configuration", {}).get("endian", "little") == "little" else ">"
                arr = np.frombuffer(raw, dtype=dtype.newbyteorder(endian)).reshape(chunk)
            else:
                raise ValueError(f"unsupported codec {name}")
        sl = tuple(slice(i * c, min((i + 1) * c, s)) for i, c, s in zip(idx, chunk, shape))
        out[sl] = arr[tuple(slice(0, x.stop - x.start) for x in sl)]
    return out

Z = os.path.join(DATA_DIR, "B_Timeseries/meteorology.zarr")
dates = pd.Timestamp("1970-01-01") + pd.to_timedelta(read_zarr_v3(f"{Z}/date"), unit="D")
basin_ids = read_zarr_v3(f"{Z}/basin")
P = read_zarr_v3(f"{Z}/total_precipitation")              # mm per day, basins x days
S = read_zarr_v3(f"{Z}/volumetric_soil_water_layer_1")    # m3/m3, top 7 cm of soil
P = np.nan_to_num(P, nan=0.0); P[P < 0] = 0               # ERA5-Land has small negative artefacts
import warnings
with warnings.catch_warnings():                           # a few tiny island basins have no soil data at all
    warnings.simplefilter("ignore", RuntimeWarning)
    S = np.where(np.isnan(S), np.nanmedian(S, axis=1, keepdims=True), S)
S = np.nan_to_num(S, nan=float(np.nanmedian(S)))
T = len(dates)
print(f"{len(basin_ids):,} basins x {T:,} days, {dates[0].date()} to {dates[-1].date()}")

basins = pd.read_parquet(os.path.join(DATA_DIR, "A_Spatial/basins.geoparquet"), columns=["flood_event_dates", "geometry"])
assert (basins.index.to_numpy() == basin_ids).all(), "basin order differs between files"
att = pd.read_csv(os.path.join(DATA_DIR, "A_Spatial/attributes.csv")).set_index("HYBAS_ID").loc[basin_ids]
events = {}
for i, s in enumerate(basins.flood_event_dates):
    ts = np.searchsorted(dates.values, pd.to_datetime(s.split(", ")).values)
    events[i] = sorted({int(t) for t in ts if 0 <= t < T})
print(f"{sum(len(v) for v in events.values()):,} mapped flood days")"""),
code(r"""import shapely

ne = {f["properties"]["ADM0_A3"]: (shapely.geometry.shape(f["geometry"]), f["properties"]["SUBREGION"])
      for f in json.load(open(ne_path))["features"]}
geom = shapely.from_wkb(basins.geometry.values)
idn_poly = ne["IDN"][0]
in_idn = shapely.contains(idn_poly, shapely.point_on_surface(geom))      # Indonesian test basins
touch_idn = shapely.intersects(idn_poly, geom)                           # never used for training
lat = shapely.get_y(shapely.point_on_surface(geom))
tropical = np.abs(lat) < 23.44
sea = shapely.union_all([p for p, s in ne.values() if s == "South-Eastern Asia"])
touch_sea = shapely.intersects(sea, geom)                                 # for the comparison runs
print(f"Indonesian basins: {in_idn.sum()} (test), touching Indonesia: {touch_idn.sum()} (excluded from training)")"""),
md(r"""### What a "basin" is here

DELUGE's units are HydroBASINS level-6 sub-basins, each joined with everything upstream of it. A unit is therefore one of two things: the whole catchment above a point on a river (so units on the same river are nested, and their outlines overlap), or a lump of small coastal catchments that sit side by side but share no river. They are not Indonesia's official river basins (*daerah aliran sungai*, DAS) or river regions (*wilayah sungai*). The cell below shows how much they differ.

Rain and soil moisture are averages over the whole unit. Heavy rain over one city can therefore vanish in the average of a large unit. Section 7 looks at what that costs."""),
code(r"""u_area = att["area"].to_numpy(float)[in_idn]
u_parts = shapely.get_num_geometries(geom[in_idn])
bb = shapely.bounds(geom[in_idn])
u_span = np.hypot((bb[:, 2] - bb[:, 0]) * 111 * np.cos(np.radians((bb[:, 1] + bb[:, 3]) / 2)), (bb[:, 3] - bb[:, 1]) * 111)
print(f"area of the {in_idn.sum()} Indonesian units: {u_area.min():,.0f} to {u_area.max():,.0f} km2, median {np.median(u_area):,.0f} km2")
print(f"{(u_parts > 1).sum()} units are made of several separate pieces; {(u_span > 300).sum()} stretch over more than 300 km")"""),
md(r"""### Rain around mapped flood days

Before choosing features, look at the data: average rain, as a standardised anomaly, in the days around each mapped flood."""),
code(r"""import matplotlib.pyplot as plt
LAGS = np.arange(-30, 6)
_mu, _sd = P.mean(1), P.std(1) + 1e-6

def composite(mask):
    ev = np.array([(i, t) for i in np.flatnonzero(mask) for t in events[i] if 30 <= t < T - 5])
    z = [((P[ev[:, 0], ev[:, 1] + L] - _mu[ev[:, 0]]) / _sd[ev[:, 0]]).mean() for L in LAGS]
    return np.array(z), len(ev)

fig, ax = plt.subplots(figsize=(7, 3))
for name, mask, color in [("Worldwide, outside Indonesia", ~touch_idn, "#2a78d6"), ("Indonesia", in_idn, "#eb6834")]:
    z, n = composite(mask)
    ax.plot(LAGS, z, color=color, lw=2, label=f"{name} ({n:,} flood days)")
    print(f"{name}: highest rain anomaly {LAGS[z.argmax()]} days from the mapped date")
ax.axhline(0, color="#898781", lw=1); ax.axvline(0, color="#c3c2b7", lw=1)
ax.set_xlabel("Days from the mapped flood date"); ax.set_ylabel("Rain anomaly (standard deviations)")
ax.set_title("Rain stays above normal for a month and peaks in the last few days", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8); plt.tight_layout(); plt.show()"""),
md(r"""## 3. Features

For each basin and day:

| Feature | Meaning |
|---|---|
| `rain_7d`, `rain_30d` | rain over the last 7 and 30 days, in mm |
| `soil` | topsoil moisture, m³/m³ |
| `rain_7d_rel`, `rain_30d_rel` | the same rain divided by that basin's 99th-percentile value |
| `soil_rel` | topsoil moisture scaled to the basin's own range (0 = driest 1%, 1 = wettest 1%) |
| basin attributes | log area, mean annual rain, aridity, slope, elevation, temperature (HydroATLAS) |

The windows come from the plot above. Rain stays above normal through the month before a mapped flood and peaks in the last few days; for Indonesia's floods it jumps three days before the mapped date. A 7-day window catches the peak and a 30-day window the wet spell.

The plot includes Indonesia, which is the test region, so the windows were chosen with the test data in view. A separate check that used only the training basins (`scripts/short_rain_experiment.py`: rain over 1 and 3 days and the wettest day of the week, compared by cross-validation) changed the score by 0.003, so the choice does not rest on Indonesia."""),
code(r"""# rain over the last 7 and 30 days for every basin and day, built in blocks of basins to keep memory low
R7, R30 = np.empty(P.shape, np.float32), np.empty(P.shape, np.float32)
for a in range(0, P.shape[0], 1024):
    c = np.concatenate([np.zeros((len(P[a:a + 1024]), 1)), np.cumsum(P[a:a + 1024], axis=1, dtype=np.float64)], axis=1)
    for k, R in ((7, R7), (30, R30)):
        R[a:a + 1024, k - 1:] = c[:, k:] - c[:, :T - k + 1]
        R[a:a + 1024, :k - 1] = c[:, 1:k]
del c
Q7 = np.quantile(R7, 0.99, axis=1) + 1e-3
Q30 = np.quantile(R30, 0.99, axis=1) + 1e-3
S_LO, S_HI = np.quantile(S, 0.01, axis=1), np.quantile(S, 0.99, axis=1) + 1e-4

STATIC = ["pre_mm_syr", "ari_ix_sav", "slp_dg_sav", "ele_mt_sav", "tmp_dc_syr"]
stat = np.c_[np.log10(att["area"].to_numpy(float)), att[STATIC].to_numpy(float)]
FEATURES = ["rain_7d", "rain_30d", "soil", "rain_7d_rel", "rain_30d_rel", "soil_rel", "log_area"] + STATIC

def features(i, t):
    i, t = np.asarray(i), np.asarray(t)
    return np.c_[R7[i, t], R30[i, t], S[i, t], R7[i, t] / Q7[i], R30[i, t] / Q30[i],
                 (S[i, t] - S_LO[i]) / (S_HI[i] - S_LO[i]), stat[i]]
print(f"{len(FEATURES)} features")"""),
md(r"""## 4. Train on the rest of the world

Every flood day outside Indonesia is a positive example. Negatives are ten random days from the **same basin**, at least ten days away from any of its mapped floods. Monotonic constraints make the model obey common sense: more rain or wetter soil can never lower the prediction."""),
code(r"""from sklearn.ensemble import HistGradientBoostingClassifier

def training_rows(mask, neg_per_pos=10, buffer=10, drop_year=None):
    I, Tt, y = [], [], []
    for i in np.where(mask)[0]:
        pos = [t for t in events[i] if t >= 30 and (drop_year is None or dates[t].year != drop_year)]
        if not pos:
            continue
        bad = np.zeros(T, bool); bad[:30] = True
        for t in events[i]:
            bad[max(t - buffer, 0):t + buffer + 1] = True
        cand = np.flatnonzero(~bad)
        neg = rng.choice(cand, size=min(len(cand), neg_per_pos * len(pos)), replace=False)
        I += [i] * (len(pos) + len(neg)); Tt += pos + list(neg); y += [1] * len(pos) + [0] * len(neg)
    return np.array(I), np.array(Tt), np.array(y)

MONO = [1, 1, 1, 1, 1, 1] + [0] * (1 + len(STATIC))
PARAMS = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, monotonic_cst=MONO, random_state=0)
def train(mask, drop_year=None):
    I, Tt, y = training_rows(mask, drop_year=drop_year)
    return HistGradientBoostingClassifier(**PARAMS).fit(features(I, Tt), y), (I, Tt, y)

t0 = time.time()
model, (I_tr, T_tr, y_tr) = train(~touch_idn)
n_pos = int(y_tr.sum())
print(f"trained on {n_pos:,} flood days from {(~touch_idn).sum():,} basins outside Indonesia in {time.time() - t0:.0f}s")"""),
md(r"""### Training curve

While training, scikit-learn set aside a random 10% of these rows (same basins, same flood share) and fitted the trees on the other 90%. After every boosting round it scored both parts. Lower log loss is better; a held-out curve turning upward would mean the model was memorising its training rows."""),
code(r"""fig, ax = plt.subplots(figsize=(7, 3))
ax.plot(-model.train_score_, color="#2a78d6", lw=2, label="rows the trees were fitted on (90%)")
ax.plot(-model.validation_score_, color="#eb6834", lw=2, label="held-out rows (10%)")
ax.set_xlabel("Boosting round"); ax.set_ylabel("Log loss")
ax.set_title("Held-out loss keeps falling, more slowly, through all 300 rounds", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8); plt.tight_layout(); plt.show()
v = -model.validation_score_
stop = "never triggered" if model.n_iter_ == PARAMS["max_iter"] else f"stopped training at round {model.n_iter_}"
print(f"held-out log loss: {v[0]:.4f} before training, {v[100]:.4f} after 100 rounds, {v[-1]:.4f} after {model.n_iter_}; "
      f"lowest at round {v.argmin()}, so early stopping {stop}")"""),
md(r"""### Cross-validation on unseen basins

The held-out rows above come from basins the model also trained on. A stricter check splits the training basins into five groups, trains on four and scores the fifth, so every scored basin is new to the model. Non-flood rows come from the same basins as the flood rows, so the score measures *when* floods happen, not *where*. There are two references that need no training: rain over 7 days (relative to the basin's record) on its own, and the three relative signals simply added up (`rain_7d_rel + rain_30d_rel + soil_rel`). These non-flood rows are at least 10 days from any flood, while the Indonesia test below keeps every day more than 3 days from one, so the two scores are not directly comparable."""),
code(r"""from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score, log_loss

X_tr = features(I_tr, T_tr)
cv = []
for k, (a, b) in enumerate(GroupKFold(n_splits=5).split(X_tr, y_tr, groups=I_tr)):
    p = HistGradientBoostingClassifier(**PARAMS).fit(X_tr[a], y_tr[a]).predict_proba(X_tr[b])[:, 1]
    cv.append({"fold": k + 1, "basins": len(np.unique(I_tr[b])), "flood days": int(y_tr[b].sum()),
               "ROC AUC": roc_auc_score(y_tr[b], p), "rain 7 days only, ROC AUC": roc_auc_score(y_tr[b], X_tr[b, 3]),
               "sum of the three signals, ROC AUC": roc_auc_score(y_tr[b], X_tr[b, 3:6].sum(1)),
               "average precision": average_precision_score(y_tr[b], p), "log loss": log_loss(y_tr[b], p)})
CV = pd.DataFrame(cv).set_index("fold")
print(f"ROC AUC on unseen basins: {CV['ROC AUC'].mean():.3f} ± {CV['ROC AUC'].std():.3f} across folds "
      f"(rain over 7 days alone: {CV['rain 7 days only, ROC AUC'].mean():.3f}; "
      f"the three relative signals added up, with no training: {CV['sum of the three signals, ROC AUC'].mean():.3f}); "
      f"flood share {y_tr.mean():.3f}, the average precision of a random guess")
CV.round(3)"""),
md(r"""## 5. Test on Indonesia

Indonesia was never seen in training. For each of its 123 basins, every day from 2002 to 2016 (the years its floods were mapped) is scored, and each mapped flood day is ranked against that basin's other days. A rank of 0.5 is chance; 1.0 means the flood day was the most flood-prone day in the record. Days within three days of a flood are left out because the image date can trail the flood. The confidence interval resamples the 38 flood dates.

What a flood date is matters for reading the result. Indonesia's dates in DELUGE come from the Global Flood Database, where the date is the day the Dartmouth Flood Observatory says an event began, and one event often covers several provinces. So many units share a date (43 of them on 18 January 2016), a long flood counts as one day, and well-known floods can be missing altogether: the unit that holds Jakarta has two dates, neither of them one of the city's big floods (Section 7).

Five simpler scores stand beside the model, and none of them is trained: each single signal, the three relative signals added up, and the calendar alone. *Calendar only* gives each day the 30-day rain that is usual for that date in the other years, so it knows the season and nothing about the weather of that day. The column *same calendar month* ranks a flood day only against the basin's non-flood days of the same calendar month; it shows what is left once the season is taken out."""),
code(r"""t_lo, t_hi = np.searchsorted(dates.values, np.datetime64("2002-01-01")), np.searchsorted(dates.values, np.datetime64("2016-12-31"))
EI, ET, EY = [], [], []
for i in np.flatnonzero(in_idn):
    lab = np.zeros(T, int); amb = np.zeros(T, bool)
    for t in events[i]:
        amb[max(t - 3, 0):t + 4] = True
    for t in events[i]:
        lab[t], amb[t] = 1, False
    ts = np.array([t for t in range(t_lo, t_hi + 1) if not amb[t]])
    EI += [i] * len(ts); ET += list(ts); EY += list(lab[ts])
EI, ET, EY = map(np.array, (EI, ET, EY))
MOY = dates.month.to_numpy()

def flood_day_ranks(score, same_month=False):
    # mid-rank of each flood day's score among the same basin's non-flood days;
    # with same_month, only among those of the same calendar month, which takes the season out
    key = EI * 13 + (MOY[ET] if same_month else 0)
    rows = []
    for k in np.unique(key[EY == 1]):
        m = key == k
        neg = np.sort(score[m][EY[m] == 0])
        for t, v in zip(ET[m][EY[m] == 1], score[m][EY[m] == 1]):
            rows.append((t, (np.searchsorted(neg, v, "left") + np.searchsorted(neg, v, "right")) / 2 / len(neg)))
    return pd.DataFrame(rows, columns=["t", "rank"])

def block_ci(values, blocks, boot=2000):
    # 95% interval of the mean, resampling whole blocks: flood dates here, calendar months in Section 6
    g = pd.Series(np.asarray(values)).groupby(np.asarray(blocks)).agg(["sum", "size"]).to_numpy()
    pick = np.random.default_rng(0).integers(0, len(g), (boot, len(g)))
    return np.quantile(g[pick, 0].sum(1) / g[pick, 1].sum(1), [.025, .975])

def report(name, r):
    lo, hi = block_ci(r["rank"], r["t"])
    return {"method": name, "mean rank": round(r["rank"].mean(), 3), "95% CI": f"{lo:.3f}-{hi:.3f}",
            "in basin's top 20%": round((r["rank"] >= 0.80).mean(), 3),
            "top 5%": round((r["rank"] >= 0.95).mean(), 3), "top 1%": round((r["rank"] >= 0.99).mean(), 3)}

def calendar_only(series):
    # what the calendar alone knows: each day gets the average of the same calendar date (31-day window) in the OTHER years
    yr, doy = dates.year.to_numpy() - dates.year[0], np.minimum(dates.dayofyear.to_numpy(), 365) - 1
    A = np.full((yr.max() + 1, 365), np.nan); A[yr, doy] = series
    Ap = np.concatenate([A[:, -15:], A, A[:, :15]], axis=1)
    ok = ~np.isnan(Ap)
    cs = np.concatenate([np.zeros((len(A), 1)), np.cumsum(np.where(ok, Ap, 0), axis=1)], axis=1)
    cn = np.concatenate([np.zeros((len(A), 1)), np.cumsum(ok, axis=1)], axis=1)
    s, n = cs[:, 31:] - cs[:, :-31], cn[:, 31:] - cn[:, :-31]
    return ((s.sum(0) - s) / np.maximum(n.sum(0) - n, 1))[yr, doy]

IDN_ROWS = np.flatnonzero(in_idn)
CALENDAR = np.array([calendar_only(R30[i]) for i in IDN_ROWS])          # basins x days
X_eval = features(EI, ET)
SCORES = {"model": model.predict_proba(X_eval)[:, 1], "rain over 7 days only": X_eval[:, 3],
          "rain over 30 days only": X_eval[:, 4], "soil moisture only": X_eval[:, 5],
          "sum of the three signals": X_eval[:, 3:6].sum(1), "calendar only": CALENDAR[np.searchsorted(IDN_ROWS, EI), ET]}
ranks = {k: flood_day_ranks(s) for k, s in SCORES.items()}
results = pd.DataFrame([report(k, v) for k, v in ranks.items()]).set_index("method")
results.insert(2, "same calendar month", [round(flood_day_ranks(s, same_month=True)["rank"].mean(), 3) for s in SCORES.values()])
print(f"{EY.sum()} flood days on {len(np.unique(ET[EY == 1]))} dates in {len(np.unique(EI))} Indonesian basins")
results"""),
code(r"""# Is the model better than each simpler score? Paired bootstrap over the flood dates.
def paired(a, b):
    d = a["rank"] - b["rank"]                             # the same flood days in the same order
    lo, hi = block_ci(d, a["t"])
    return {"diff": round(float(d.mean()), 3), "lo": round(float(lo), 3), "hi": round(float(hi), 3)}

PAIRED = {k: paired(ranks["model"], ranks[k]) for k in ranks if k != "model"}
for k, v in PAIRED.items():
    verdict = "clearly better" if v["lo"] > 0 else "not clearly better"
    print(f"model minus {k}: {v['diff']:+.3f} (95% CI {v['lo']:+.3f} to {v['hi']:+.3f}): {verdict}")

# Optional: does the training data's geography or 2022's flood surge matter? Each run is compared with the main model.
ABLATIONS = []
if RUN_ABLATIONS:
    for name, mask, dy in [("trained outside the tropics only", ~touch_idn & ~tropical, None),
                           ("trained in the tropics only", ~touch_idn & tropical, None),
                           ("trained without Southeast Asia", ~touch_sea, None),
                           ("trained without 2022 floods", ~touch_idn, 2022)]:
        m2, (_, _, y2) = train(mask, drop_year=dy)
        n2 = int(y2.sum())
        r2 = flood_day_ranks(m2.predict_proba(X_eval)[:, 1])
        row = report(name, r2) | {"flood_days": n2, "vs_main": paired(r2, ranks["model"])}
        ABLATIONS.append(row)
        v = row["vs_main"]
        print(f"{name} ({n2:,} flood days): mean rank {row['mean rank']}, minus main model {v['diff']:+.3f} (95% CI {v['lo']:+.3f} to {v['hi']:+.3f})")"""),
code(r"""import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.hist(ranks["model"]["rank"], bins=20, range=(0, 1), color="#2a78d6", edgecolor="white")
ax.axhline(len(ranks["model"]) / 20, color="#898781", lw=1)
ax.set_xlabel("Rank of each mapped flood day within its basin's 2002-2016 days (1 = most flood-prone day)")
ax.set_ylabel("Flood days")
ax.set_title("Indonesia, never seen in training: flood days rank high", loc="left", fontsize=11)
ax.text(0.02, len(ranks["model"]) / 20 * 1.05, "what chance would give", color="#52514e", fontsize=8)
plt.tight_layout(); plt.show()"""),
md(r"""**What the first test shows**

- **Flood days rank high.** The model puts a mapped flood day above 78.7% of the unit's other days on average, and 54% of flood days land in the unit's top fifth.
- **Much of that is the season.** The calendar alone reaches 0.757, and the model is not clearly ahead of it (+0.030, interval −0.020 to +0.081). Ranked within the same calendar month the model scores 0.669.
- **The model is clearly ahead of only one simpler score**, rain over 7 days (+0.028). Against rain over 30 days and soil moisture the intervals include zero.
- **Adding up the three signals does as well as the trained model**: 0.784 against 0.787, a difference of 0.002 (−0.004 to +0.010). Worldwide the trained model was well ahead of that sum (0.815 against 0.747 in the cross-validation above), so what training adds elsewhere does not show in Indonesia.

With 38 flood dates this test cannot settle more than that. Section 6 repeats it on a record 140 times larger."""),
md(r"""### Standard metrics

The mean rank above is already a ROC AUC: the chance that a flood day scores higher than a non-flood day **of the same basin**, averaged over flood days (the code checks this against scikit-learn). The pooled versions rank all of Indonesia's basin-days together, so they also count differences *between* basins. Average precision looks small because mapped flood days are rare (base rate printed below) and satellites miss many floods, so some "false alarms" are floods nobody mapped.

Pooled ROC AUC is the one place where the trained model is ahead of the three-signal sum (0.779 against 0.757). Pooled ranking also compares basins with each other, which the model can do with its basin attributes and the sum cannot. The What-If levels compare a basin only with its own days, so this lead does not reach them.

Pooled average precision does not separate the model from soil moisture alone: it rests on the few flood days at the very top of the pooled ranking. For the top of each basin's own days, which is how the What-If levels work, see the top 1% column of the results table above: the model, rain over 30 days and the three-signal sum each catch 6.0% of the flood days there, and soil moisture alone 2.4%."""),
code(r"""per_basin = [(roc_auc_score(EY[m], SCORES["model"][m]), EY[m].sum()) for m in (EI == i for i in np.unique(EI[EY == 1]))]
auc_b, n_b = np.array(per_basin).T
assert np.isclose(np.average(auc_b, weights=n_b), ranks["model"]["rank"].mean())   # mean rank = within-basin ROC AUC
METRICS = pd.DataFrame({k: {"ROC AUC within basins (= mean rank)": ranks[k]["rank"].mean(), "ROC AUC pooled": roc_auc_score(EY, s),
                            "average precision, pooled": average_precision_score(EY, s)} for k, s in SCORES.items()}).T
print(f"base rate: {EY.mean():.3%} of {len(EY):,} Indonesian basin-days are mapped flood days (the average precision of a random guess)")
METRICS.round(4)"""),
md(r"""### ROC curve and the alert levels

Flag a day when its score is in the basin's top x% of days. Then x is the false-alarm rate, and the share of mapped flood days flagged is the hit rate. The dots are the What-If levels: Elevated, High and Very high flag a basin's top 20%, 5% and 1% of days. In the table, precision is the share of flagged days that were mapped flood days, and lift is precision divided by the base rate.

**Precision has a ceiling set by the flood record, not by the model.** The last column is the precision of a perfect model: one that flags the same share of each basin's days and puts every mapped flood day on top. Satellites mapped so few flood days here that even this perfect model would be wrong about most of the days it flags. Section 6 repeats the test on a fuller record.

**Typical is not an all-clear.** Days below Elevated are called Typical, and 46% of the mapped flood days fell on such days."""),
code(r"""COLORS = {"model": "#2a78d6", "rain over 7 days only": "#eb6834", "rain over 30 days only": "#1baf7a", "soil moisture only": "#eda100",
          "sum of the three signals": "#8a63d2", "calendar only": "#898781"}
CUTS = [(0.99, "Very high"), (0.95, "High"), (0.80, "Elevated")]
x = np.linspace(0, 1, 501)
fig, ax = plt.subplots(figsize=(5.5, 4.6))
for k, r in ranks.items():
    ax.plot(x, (r["rank"].to_numpy()[:, None] >= 1 - x).mean(0), color=COLORS[k], lw=2, label=f"{k} (AUC {r['rank'].mean():.3f})")
ax.plot([0, 1], [0, 1], color="#898781", lw=1, ls="--", label="chance (AUC 0.5)")
for c, name in CUTS:
    hit = (ranks["model"]["rank"] >= c).mean()
    ax.scatter(1 - c, hit, s=36, color="#2a78d6", edgecolor="white", zorder=3)
    ax.annotate(f"{name}: {hit:.0%}", (1 - c, hit), xytext=(8, -4), textcoords="offset points", fontsize=8, color="#52514e")
ax.set_xlabel("False-alarm rate (share of non-flood days flagged)"); ax.set_ylabel("Hit rate (share of flood days flagged)")
ax.set_title("ROC within each basin, Indonesia 2002-2016", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8, loc="lower right"); plt.tight_layout(); plt.show()

# non-flood days ranked among their own basin's non-flood days, with the same mid-rank as flood_day_ranks
neg = EY == 0
g = pd.Series(SCORES["model"][neg]).groupby(EI[neg])
neg_rank = ((g.rank() - 0.5) / g.transform("size")).to_numpy()
fr, basin_years = ranks["model"]["rank"], len(np.unique(EI)) * (t_hi - t_lo + 1) / 365.25

def best_precision(floods, days, share):
    # a perfect model flags `share` of each basin's days and puts that basin's flood days first
    return np.minimum(floods, share * days).sum() / (share * days.sum())

per_basin_days = pd.Series(EY).groupby(EI).agg(["sum", "size"])
rows = []
for c, name in CUTS:
    hits, fa = int((fr >= c).sum()), int((neg_rank >= c).sum())
    rows.append({"level": name, "flags top": f"{1 - c:.0%}", "flood days caught": hits, "missed": len(fr) - hits,
                 "false alarms": fa, "hit rate": hits / len(fr), "precision": hits / (hits + fa),
                 "lift": hits / (hits + fa) / EY.mean(), "flagged days per basin-year": (hits + fa) / basin_years,
                 "precision of a perfect model": best_precision(per_basin_days["sum"], per_basin_days["size"], 1 - c)})
LEVEL_TABLE = pd.DataFrame(rows).set_index("level")
print(f"{(fr < 0.80).mean():.0%} of the mapped flood days fall below Elevated, on days the What-If calls Typical")
LEVEL_TABLE.round({"hit rate": 3, "precision": 4, "lift": 1, "flagged days per basin-year": 1, "precision of a perfect model": 4})"""),
md(r"""## 6. A second test: floods reported in the news

The satellite record is thin: 416 flood days on 38 dates in fifteen years. Floods under cloud, short floods and small floods never reach it, so many of the "false alarms" above may be floods that nobody mapped.

[Groundsource](https://zenodo.org/records/18647054) (Mayo et al., Google, 2026, CC BY 4.0) is a different kind of record: 2.6 million flood events found in news articles, each with a place, a start date and an end date. The next cell holds a small extract made for this notebook by `scripts/groundsource_extract.py`. For each of the 123 test basins it stores one bit per day from 2001 to early 2026: was at least one news-reported flood under way in the basin? An event is assigned to every basin that contains a point inside its reported area. Basins are nested, so one event can count for several; there are 288,395 such pairs of event and basin.

The model was trained on satellite-mapped floods outside Indonesia and has never seen this record. News has blind spots of its own: the number of reports grows strongly over the years and favours cities, so a day without a report is still not proof that nothing flooded. The reports were read by a language model, and its authors found 60% of the events correct in both place and date and 82% correct enough to be useful. Most are local floods in towns, and a unit counts as flooded when any place inside it is reported, so in the unit that holds Jakarta 72% of days since 2017 are flood days."""),
code("# Groundsource extract for the 123 test basins. NEWS_INFO says where it comes from and how it was changed.\n"
     "# Each value decodes to one bit per day: numpy.unpackbits(zlib.decompress(base64.b64decode(value))).\n"
     f"NEWS_INFO = {json.dumps(NEWS_INFO, indent=4)}\n"
     f"NEWS_BITS = {NEWS_BITS}"),
code(r"""d0 = int(np.searchsorted(dates.values, np.datetime64(NEWS_INFO["first_day"])))
n_news = min(NEWS_INFO["n_days"], T - d0)
NEWS = np.zeros((len(IDN_ROWS), T), bool)                     # basins x days: was a flood reported in the news?
SAT = np.zeros((len(IDN_ROWS), T), bool)                      # the satellite record in the same layout
DAILY = {k: np.empty((len(IDN_ROWS), T)) for k in SCORES}     # every method's score for every day of every test basin
for k, i in enumerate(IDN_ROWS):
    bits = np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(NEWS_BITS[str(int(basin_ids[i]))])), np.uint8))
    NEWS[k, d0:d0 + n_news] = bits[:n_news]
    SAT[k, events[i]] = True
    X = features(np.full(T, i), np.arange(T))
    DAILY["model"][k], DAILY["rain over 7 days only"][k] = model.predict_proba(X)[:, 1], X[:, 3]
    DAILY["rain over 30 days only"][k], DAILY["soil moisture only"][k] = X[:, 4], X[:, 5]
    DAILY["sum of the three signals"][k], DAILY["calendar only"][k] = X[:, 3:6].sum(1), CALENDAR[k]
news_end = dates[d0 + n_news - 1]
both = sum(NEWS[k, max(t - 3, 0):t + 4].any() for k, t in zip(*np.nonzero(SAT)))
print(f"news record: {NEWS.sum():,} flood days in {NEWS.any(1).sum()} basins, {NEWS_INFO['first_day']} to {news_end.date()}")
print(f"satellite record: {SAT.sum()} flood days in {SAT.any(1).sum()} basins")
print(f"{both} of {SAT.sum()} satellite-mapped flood days ({both / SAT.sum():.0%}) have a news-reported flood in the same basin within 3 days")

years = np.arange(2002, news_end.year + 1)
fig, axes = plt.subplots(2, 1, figsize=(7, 3.8), sharex=True)
for ax, A, name, color in [(axes[0], SAT, "Mapped by satellite", "#eb6834"), (axes[1], NEWS, "Reported in the news", "#2a78d6")]:
    ax.bar(years, pd.Series(A.sum(0)).groupby(dates.year).sum().reindex(years, fill_value=0), color=color)
    ax.set_ylabel("Flood days")
    ax.set_title(f"{name}: {int(A.sum()):,} flood days in the 123 test basins", loc="left", fontsize=10)
axes[1].set_xlabel(f"Year ({news_end.year} is incomplete)")
plt.tight_layout(); plt.show()"""),
md(r"""### Ranking skill on the news record

The measure is the same as in Section 5: the ROC AUC within each basin, which is the average rank of a flood day among the same basin's non-flood days. Here every day is scored and none is left out, because a news event has a start and an end date.

Two periods are scored separately. In 2002–2016, the years of the satellite test, news reports are still sparse. From 2017 on they are dense, and these are years the satellite test does not cover. The confidence intervals resample whole calendar months, because floods in the same month are not independent."""),
code(r"""month = (dates.year * 12 + dates.month).to_numpy()
PERIODS = [("2002-2016", "2002-01-01", "2016-12-31"), (f"2017-{news_end.year}", "2017-01-01", str(news_end.date()))]

def window(a, b):
    return slice(int(np.searchsorted(dates.values, np.datetime64(a))), int(np.searchsorted(dates.values, np.datetime64(b))) + 1)

def flood_ranks(Y, S, w, same_month=False):
    # mid-rank of each flood day among the same basin's non-flood days in the window (with same_month: of the same
    # calendar month); the mean is the within-basin ROC AUC
    out = []
    for y, s in zip(Y[:, w], S[:, w]):
        for sel in ([MOY[w] == m for m in range(1, 13)] if same_month else [slice(None)]):
            yy, ss = y[sel], s[sel]
            if yy.any() and not yy.all():
                neg = np.sort(ss[~yy])
                r = (np.searchsorted(neg, ss[yy], "left") + np.searchsorted(neg, ss[yy], "right")) / 2 / len(neg)
                out.append(pd.DataFrame({"month": month[w][sel][yy], "rank": r}))
    return pd.concat(out, ignore_index=True)

rows = []
for name, a, b in PERIODS:
    R = {k: flood_ranks(NEWS, s, window(a, b)) for k, s in DAILY.items()}
    for k, r in R.items():
        lo, hi = block_ci(r["rank"], r["month"])
        row = {"period": name, "method": k, "flood days": len(r), "ROC AUC within basins": round(r["rank"].mean(), 3),
               "95% CI": f"{lo:.3f}-{hi:.3f}",
               "same calendar month": round(flood_ranks(NEWS, DAILY[k], window(a, b), same_month=True)["rank"].mean(), 3),
               "model minus this method (95% CI)": ""}
        if k != "model":
            d = R["model"]["rank"] - r["rank"]
            lo, hi = block_ci(d, r["month"])
            row["model minus this method (95% CI)"] = f"{d.mean():+.3f} ({lo:+.3f} to {hi:+.3f})"
        rows.append(row)
NEWS_RESULTS = pd.DataFrame(rows).set_index(["period", "method"])
NEWS_RESULTS"""),
md(r"""### Alert levels against both records

Now flag each basin's top 1%, 5% and 20% of days in the period and count how many flagged days had a flood on record. The satellite rows repeat Section 5 with every day kept in, so they differ slightly from the table there."""),
code(r"""def level_table(Y, S, w):
    y, s = Y[:, w], S[:, w]
    pct = (pd.DataFrame(s).rank(axis=1).to_numpy() - 0.5) / s.shape[1]      # each day's rank among all days of its basin
    rows = []
    for c, name in CUTS:
        flag = pct >= c
        hits = int((flag & y).sum())
        rows.append({"level": name, "flags top": f"{1 - c:.0%}", "flagged days": int(flag.sum()), "of them flood days": hits,
                     "hit rate": hits / y.sum(), "base rate": y.mean(), "precision": hits / flag.sum(), "lift": hits / flag.sum() / y.mean(),
                     "precision of a perfect model": best_precision(y.sum(1), np.full(len(y), y.shape[1]), 1 - c)})
    return pd.DataFrame(rows).set_index("level")

BOTH_LEVELS = pd.concat({f"satellite, {PERIODS[0][0]}": level_table(SAT, DAILY["model"], window(*PERIODS[0][1:])),
                         **{f"news, {name}": level_table(NEWS, DAILY["model"], window(a, b)) for name, a, b in PERIODS}}, names=["record"])
BOTH_LEVELS.round({"hit rate": 3, "base rate": 4, "precision": 4, "lift": 1, "precision of a perfect model": 4})"""),
md(r"""**What the second test shows**

- **The ranking skill carries over.** Within-basin ROC AUC is 0.781 on news-reported floods in 2002–2016 and 0.765 from 2017 on, against 0.787 on the satellite record. The two records barely overlap (13% of satellite flood days have a news report within three days), so this is close to an independent check.
- **The weather of the day now counts for more than the season.** The calendar alone reaches only 0.656 and 0.663 on this record, and the model is 0.125 and 0.101 ahead of it, with intervals well clear of zero. Ranked within the same calendar month the model still scores 0.731 and 0.708.
- **The model now clearly beats every single signal, but not their sum.** With 20 to 120 times more flood days, the differences that stayed within noise in Section 5 are clear in both periods: the model ranks flood days higher than rain over 7 days, rain over 30 days or soil moisture alone. The three signals added up, with no training, score 0.780 and 0.765, the same as the model (differences +0.001 and −0.001, both within noise). In Indonesia the What-If levels could be worked out from three numbers; the trained model is kept because it is what the tests ran on and because it is ahead worldwide.
- **Precision follows the record, not the model.** On Very high days it goes from 0.4% (satellite) to 7.9% (news, 2002–2016) to 39% (news, from 2017) with the same model and the same alert rule. What changed is how many floods the record holds, as the perfect-model column shows. News reports are incomplete too, so the true share of Very high days with flooding somewhere in the basin is unknown.
- **Lift falls as the record fills up** (5.8, 6.4 and 3.2 times the base rate). From 2017 on, ten basins have a news-reported flood on more than a third of all days, and the busiest on 72%, which leaves little room above the base rate. Lift cannot be compared across records; ROC AUC can."""),
md(r"""## 7. Well-known floods, and a test on a 28 km grid

Two questions remain. What does the model say about floods that everyone remembers? And does it matter that the units are so large?

**Well-known floods.** The next cell lists floods that made national news, with dates from official and humanitarian reports (the sources are in `data/product_b/known_floods.json` in the repository). For each flood the code finds the smallest unit that holds the place and shows where the model put that unit, taking the best of the three days either side of the date. The last rain column looks at the place itself: how unusual the 7-day rain was on the 28 km ERA5 grid cell around it, again at its highest in those same days, worked out beforehand by `scripts/build_cells.py` from Open-Meteo's public archive. The live site scores the one date you pick, so its figures for a flood can be lower than the ones here."""),
code("# Well-known floods: name, date, latitude, longitude, and how unusual the 7-day rain was on the 28 km grid cell at the\n"
     "# place (percent of that cell's 1999-2025 days with less rain; worked out by scripts/build_cells.py).\n"
     "KNOWN_FLOODS = [\n" + ",\n".join("    " + json.dumps([f["name"], f["date"], f["lat"], f["lon"], f["local_rain7_pct"]], ensure_ascii=False) for f in KNOWN) + "\n]"),
code(r"""rows = []
for name, day, la, lo, local_pct in KNOWN_FLOODS:
    inside = np.flatnonzero(shapely.contains(geom[IDN_ROWS], shapely.Point(lo, la)))
    t = int(np.searchsorted(dates.values, np.datetime64(day)))
    if not len(inside) or t >= T:
        continue                                              # the place is outside the 123 tested units
    k = inside[u_area[inside].argmin()]                       # units are nested: take the smallest one that holds the place
    days3 = slice(max(t - 3, 0), t + 4)
    pct = np.searchsorted(np.sort(DAILY["model"][k]), DAILY["model"][k][days3].max(), "right") / T
    rows.append({"flood": name, "date": day, "unit id": int(basin_ids[IDN_ROWS[k]]), "unit area, km2": int(round(u_area[k])),
                 "model: above % of the unit's days": round(100 * pct, 1),
                 "level": next((lv for cut, lv in CUTS if pct >= cut), "Typical"),
                 "rain at the place: above % of days": local_pct,
                 "satellite record": "yes" if SAT[k, days3].any() else "no", "news record": "yes" if NEWS[k, days3].any() else "no"})
KNOWN_TABLE = pd.DataFrame(rows).set_index("flood")
n_level = KNOWN_TABLE["level"].value_counts()
print(f"{len(KNOWN_TABLE)} floods in tested units; the model put " + ", ".join(f"{n_level.get(lv, 0)} at {lv}" for lv in ["Very high", "High", "Elevated", "Typical"]))
print(f"{(KNOWN_TABLE['satellite record'] == 'yes').sum()} of them are in the satellite record and {(KNOWN_TABLE['news record'] == 'yes').sum()} in the news record")
KNOWN_TABLE"""),
md(r"""**What the table shows.** Of the 21 floods that lie in tested units, the model rated 11 High or Very high, 8 Elevated and 2 Typical. It is at its best when rain is widespread and lasts for days: South Kalimantan in January 2021 and Cyclone Senyar in November 2025 sit above 99% of their unit's days. It is weakest where the unit is large and the rain was local. The clearest case is Jakarta in February 2007. The unit that holds Jakarta covers 26,201 km², from the western tip of Java to Cirebon, and the model put those days at 64% (Typical), while rain on the Jakarta cell was above 99% of days. Flash floods after one night of rain are hard for both views: Garut in 2016 was rated Typical, and its local 7-day rain was at 78%.

Only one of the 21 floods is in the satellite record, which is why the test set of Section 5 is thin. All 21 are in the news record.

**A test on a 28 km grid.** If the units are too coarse, scoring the place itself should work better. `scripts/cell_experiment.py` tests this on the news record, where each report is local: half of the reported areas are smaller than 5 km². It gives every report to the 28 km ERA5 cell it lies in and ranks each cell's flood days among that cell's other days, once with the unit's score and once with rain measured on the cell itself. The rule was fixed before the first run: the local score replaces the unit's score only if it is better by more than 0.02 in both periods.

| Score given to the cell's days (ROC AUC within cells) | 2002–2016 | 2017–2026 |
|---|---|---|
| The unit's model score, as in this notebook | 0.795 | 0.757 |
| The unit's three signals added up, no training | 0.795 | 0.758 |
| Rain on the cell over 7 and 30 days, relative to the cell's own record | 0.789 | 0.753 |
| Cell rain and the unit's three signals added up | 0.798 | 0.761 |
| A model trained on Indonesian news floods, islands held out in turn | 0.806 | 0.763 |

- **Local rain alone is not better.** It scores about 0.005 lower than the unit in both periods. Averaging over a unit loses some local storms, but it also smooths out the errors ERA5 makes in placing tropical rain, and the two roughly cancel.
- **Adding local rain to the unit's signals helps a little**, by 0.003 and 0.004. The gain is largest in units made of many pieces (0.007) and in the unit that holds Jakarta (0.011). It does not reach the bar set beforehand, so the What-If levels still use the unit's score. The live site shows the local 7-day rain next to the level, so a case like Jakarta in 2007 is visible.
- **Learning from Indonesia's own floods adds little.** A gradient-boosted model was trained on 118,244 news-reported flood days in these cells, with rain over 1, 3, 7 and 30 days on the cell plus the unit's signals, and tested on islands it had not seen. It is ahead of the unit's no-training sum by 0.012 and 0.005, and ahead on every island, but the rule asked for more than 0.01 in both periods and the second falls short.

**Where the limit is.** More training basins, modelled river discharge, shorter rain windows, a finer grid and training on Indonesia's own floods have each moved the score by about 0.01 or less (the first three are in `PLAN.md`). The learner is not what holds the score back, and neither is the size of the units. What is left to try is the rain itself: ERA5 is known to miss heavy tropical rain, and satellite products such as CHIRPS, IMERG and GSMaP are the next input to test."""),
md(r"""## 8. Ready for input

`predict(basin, rain_7d_mm, rain_30d_mm, soil_wetness_pct)` scores a scenario for one Indonesian basin. The result is compared with **every day in that basin's 1999–2026 record**, so "higher than 97% of days" means only 3% of real days looked more flood-prone.

Levels, and how often Indonesia's mapped flood days reached them in the test above:"""),
code(f"""# Indonesian test basins: island, province (Natural Earth admin-1), and a major city where one lies inside.
BASIN_LABELS = {json.dumps({str(k): v for k, v in LABELS.items()})}
CITY = {json.dumps({str(k): v for k, v in CITIES.items()})}"""),
code(r"""IDN = [int(basin_ids[i]) for i in np.flatnonzero(in_idn)]
IDX = {int(b): i for i, b in enumerate(basin_ids)}

def label(b):
    isl, prov = BASIN_LABELS.get(str(b), ("Indonesia", ""))
    city = CITY.get(str(b))
    return (f"{city} area · " if city else "") + f"{prov}, {isl} · basin {b}"

# every day of each Indonesian basin's record (scored in Section 6), so a scenario can be ranked against it
RECORD = {b: np.sort(DAILY["model"][k]) for k, b in enumerate(IDN)}

LEVELS = [(0.99, "Very high"), (0.95, "High"), (0.80, "Elevated"), (0.0, "Typical")]
reach = {name: float((ranks["model"]["rank"] >= cut).mean()) for cut, name in LEVELS}
for cut, name in LEVELS[:-1]:
    print(f"{name:9s} = top {100 - cut * 100:.0f}% of the basin's days; reached by {reach[name]:.0%} of Indonesia's mapped flood days")

def predict(basin, rain_7d_mm, rain_30d_mm, soil_wetness_pct):
    # Score a scenario for one Indonesian basin. soil_wetness_pct: 0 = driest 1% of days, 100 = wettest 1%.
    i = IDX[int(basin)]
    rain_30d_mm = max(rain_30d_mm, rain_7d_mm)            # 30-day rain includes the last 7 days
    w = min(max(soil_wetness_pct, 0), 100) / 100
    soil = S_LO[i] + w * (S_HI[i] - S_LO[i])
    x = np.r_[rain_7d_mm, rain_30d_mm, soil, rain_7d_mm / Q7[i], rain_30d_mm / Q30[i], w, stat[i]][None, :]
    p = float(model.predict_proba(x)[0, 1])
    pct = float(np.searchsorted(RECORD[int(basin)], p, "right") / len(RECORD[int(basin)]))
    level = next(name for cut, name in LEVELS if pct >= cut)
    return {"basin": label(basin), "level": level, "higher_than_pct_of_days": round(100 * pct, 1), "model_score": round(p, 4)}

JAKARTA = 5060008510
print(predict(JAKARTA, rain_7d_mm=60, rain_30d_mm=250, soil_wetness_pct=50))
print(predict(JAKARTA, rain_7d_mm=250, rain_30d_mm=600, soil_wetness_pct=95))"""),
code(r"""def plot_history(basin, start="2002-01-01", end="2016-12-31"):
    # The model replayed over real weather, with the satellite-mapped flood days marked.
    i = IDX[int(basin)]
    t = np.arange(np.searchsorted(dates.values, np.datetime64(start)), np.searchsorted(dates.values, np.datetime64(end)))
    p = model.predict_proba(features(np.full(len(t), i), t))[:, 1]
    pct = np.searchsorted(RECORD[int(basin)], p, "right") / len(RECORD[int(basin)])
    fig, ax = plt.subplots(figsize=(10, 2.8))
    ax.plot(dates[t], 100 * pct, color="#2a78d6", lw=0.6)
    for e in events[i]:
        if t[0] <= e <= t[-1]:
            ax.axvline(dates[e], color="#eb6834", lw=1.5)
    ax.set_ylim(0, 101); ax.set_ylabel("Higher than % of days")
    ax.set_title(f"{label(basin)}: model replay (blue) and satellite-mapped floods (orange)", loc="left", fontsize=10)
    plt.tight_layout(); plt.show()

plot_history(JAKARTA)"""),
code(r"""import ipywidgets as W
from IPython.display import display

options = sorted(((label(b), b) for b in IDN), key=lambda o: (CITY.get(str(o[1])) is None, o[0]))
pick = W.Dropdown(options=options, value=JAKARTA, description="Basin", layout=W.Layout(width="95%"))
r7 = W.FloatSlider(description="Rain, 7 days (mm)", min=0, max=400, step=5, style={"description_width": "150px"}, layout=W.Layout(width="95%"))
r30 = W.FloatSlider(description="Rain, 30 days (mm)", min=0, max=1200, step=10, style={"description_width": "150px"}, layout=W.Layout(width="95%"))
sw = W.FloatSlider(description="Soil wetness (%)", min=0, max=100, step=1, value=50, style={"description_width": "150px"}, layout=W.Layout(width="95%"))
out = W.Output()

def set_basin(change=None):
    i = IDX[int(pick.value)]
    r7.max, r30.max = float(np.ceil(R7[i].max() / 10) * 10), float(np.ceil(R30[i].max() / 10) * 10)
    r7.value, r30.value = float(np.median(R7[i])), float(np.median(R30[i]))
    show()

def show(change=None):
    res = predict(pick.value, r7.value, r30.value, sw.value)
    out.clear_output()
    with out:
        print(f"{res['level']}: these conditions are more flood-prone than {res['higher_than_pct_of_days']}% of days "
              f"in this basin's 1999-2026 record.")
        print(f"Indonesia's mapped flood days reached this level {reach[res['level']]:.0%} of the time.")

pick.observe(set_basin, "value")
for s in (r7, r30, sw):
    s.observe(show, "value")
display(W.VBox([pick, r7, r30, sw, out]))
set_basin()   # draw the first result now (also makes it appear when the notebook runs without a browser)"""),
md(r"""## 9. Save the trained model

Writes the model and the Indonesian basin data that the companion web page uses. Download them from the file browser on the left if you want to keep them."""),
code(r"""import joblib
joblib.dump(model, os.path.join(DATA_DIR, "whatif_model.joblib"))
print("saved", os.path.join(DATA_DIR, "whatif_model.joblib"))"""),
code(r"""# The basin data for the web page. Its method and level names are the English ones, which the page's build scripts read.
q = np.r_[np.linspace(0, 0.9, 91), np.linspace(0.901, 1, 100)]
meta = {"features": FEATURES, "static": STATIC, "dates": [str(dates[0].date()), str(dates[-1].date())],
        "results": results.reset_index().to_dict("records"), "reach": reach, "n_train_floods": n_pos,
        "paired": PAIRED, "ablations": ABLATIONS, "typical_share": float((fr < 0.80).mean()),
        "news": [{"period": p, "method": m, "flood_days": int(r["flood days"]), "auc": float(r["ROC AUC within basins"]),
                  "same_month": float(r["same calendar month"])} for (p, m), r in NEWS_RESULTS.iterrows()],
        "known_floods": KNOWN_TABLE.reset_index().to_dict("records"),
        "levels": [[c, n] for c, n in LEVELS], "record_quantiles": q.round(3).tolist(), "basins": []}
for b in IDN:
    i = IDX[b]
    full = model.predict_proba(features(np.full(T, i), np.arange(T)))[:, 1]
    pct = np.searchsorted(RECORD[b], full, "right") / len(RECORD[b])
    meta["basins"].append({
        "id": b, "label": label(b), "city": CITY.get(str(b)), "island": BASIN_LABELS[str(b)][0], "province": BASIN_LABELS[str(b)][1],
        "lat": round(float(lat[i]), 3), "q7": float(Q7[i]), "q30": float(Q30[i]), "s_lo": float(S_LO[i]), "s_hi": float(S_HI[i]),
        "stat": stat[i].round(4).tolist(), "r7_max": float(R7[i].max()), "r30_max": float(R30[i].max()),
        "r7_med": float(np.median(R7[i])), "r30_med": float(np.median(R30[i])),
        "record": np.quantile(RECORD[b], q).tolist(),
        "history": base64.b64encode(np.round(pct * 200).astype(np.uint8).tobytes()).decode(),
        "floods": [{"date": str(dates[t].date()), "rain_7d": round(float(R7[i, t]), 1), "rain_30d": round(float(R30[i, t]), 1),
                    "soil_wetness": round(float(np.clip((S[i, t] - S_LO[i]) / (S_HI[i] - S_LO[i]), 0, 1) * 100), 1)} for t in events[i]],
    })
json.dump(meta, open(os.path.join(DATA_DIR, "whatif_meta.json"), "w"))
print("saved", os.path.join(DATA_DIR, "whatif_meta.json"))"""),
]

name = "indonesia_flood_whatif.ipynb"
if "--id" in sys.argv:
    import notebook_id
    cells = notebook_id.translate(cells, {"news_info": NEWS_INFO, "news_bits": NEWS_BITS, "labels": LABELS, "cities": CITIES, "known": KNOWN},
                                  show_strings="--strings" in sys.argv)
    name = "indonesia_flood_whatif_id.ipynb"
nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"},
    "colab": {"provenance": [], "name": name}})
out = Path("notebooks") / name
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print("wrote", out, f"({len(cells)} cells)")
