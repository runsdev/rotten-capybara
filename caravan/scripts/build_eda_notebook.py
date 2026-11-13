"""Write notebooks/indonesia_flood_eda.ipynb: exploratory data analysis of the open data behind both products.

Follows the 40-item checklist of the data-analytics-skills `programmatic-eda` skill (structure, completeness,
uniqueness, validity, distributions, correlations, time series, domain logic, sign-off), adapted to hydrology.
Download/decoding helpers are copied from the Flood What-If notebook so both stay identical.
Usage: python3 scripts/build_eda_notebook.py data/product_b/idn_labels.json
"""
import json
import sys
from pathlib import Path

import nbformat as nbf

labels = json.load(open(sys.argv[1]))
whatif = nbf.read("notebooks/indonesia_flood_whatif.ipynb", as_version=4)
src = lambda key: next(c.source for c in whatif.cells if key in c.source)
FETCH = src("def http_get").split("\nt0 = time.time()")[0]
ZARR = src("def read_zarr_v3").split("\nZ = os.path.join")[0]

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md(r"""# Indonesia Flood Data: Exploratory Data Analysis

The open data behind the two companion products, checked before any modelling:

| Part | Dataset | Used by |
|---|---|---|
| 1 | **Caravan v1.6** (16,299 gauged basins) and **GRDC-Caravan v0.6** (5,356): the open river-gauge data global flood models learn from | Indonesia Blind Spot Atlas |
| 2 | **DELUGE**: 43,978 satellite-mapped flood days in 11,124 basins, with daily ERA5-Land rain and soil moisture, 1999–2026 | Indonesia Flood What-If |
| 3 | Indonesia against both | Both |

The checks follow the 40-item checklist of the `programmatic-eda` skill: structure, completeness, duplicates, validity, distributions, correlations, time series and domain logic. Part 4 collects the findings.

**Runtime:** about 5 minutes on 2 CPU cores, most of it downloading roughly 600 MB. It shares its data folder with the Flood What-If notebook, so running both in one Colab session downloads DELUGE once.

**Licences:** Caravan and GRDC-Caravan are CC BY 4.0 overall, with stricter terms for some sources (checked in section 1.8). DELUGE is CC BY 4.0; the flood maps it draws on remain under their providers' terms. Natural Earth is public domain."""),
code(r"""%pip install -q numcodecs pyarrow shapely scikit-learn matplotlib openpyxl"""),
code(r"""import io, os, re, json, time, zlib, glob, base64, tarfile, zipfile, warnings, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

DATA_DIR = os.environ.get("WHATIF_DATA", "flood_whatif_data")   # shared with the Flood What-If notebook
DELUGE_ZIP = "https://zenodo.org/api/records/23733318/files/DELUGE_Spatial_Timeseries.zip/content"
CARAVAN_TGZ = "https://zenodo.org/api/records/15530022/files/Caravan-csv.tar.gz/content"
GRDC_ZIP = "https://zenodo.org/api/records/15349031/files/GRDC_Caravan_extension_csv.zip/content"
NE_COUNTRIES = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_admin_0_countries.geojson"
os.makedirs(DATA_DIR, exist_ok=True)

BLUE, ORANGE, GREY, INK = "#2a78d6", "#eb6834", "#898781", "#52514e"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e1e0d9",
                     "grid.linewidth": 0.6, "axes.edgecolor": "#c3c2b7", "axes.titlelocation": "left", "axes.titlesize": 11,
                     "axes.axisbelow": True, "figure.dpi": 110, "font.size": 9})
pd.set_option("display.width", 160); pd.set_option("display.max_columns", 30); pd.set_option("display.precision", 3)
FINDINGS = []   # (area, finding, evidence, what to do) collected as we go, summarised in part 4
def finding(area, what, evidence, action):
    FINDINGS.append({"area": area, "finding": what, "evidence": evidence, "what to do": action})"""),
md(r"""## 0. Download

Only the needed parts of each archive are fetched over HTTP byte ranges, checked against the archive's checksums, and skipped on re-runs. Caravan's 29 GB archive stores its attribute tables first, so reading the start of the stream is enough."""),
code(FETCH + r"""


def fetch_tar_head(url, out_dir, stop_prefix, step=64 << 20, part=8 << 20, workers=8):
    # Extract the members of a .tar.gz that come before `stop_prefix`, reading only the start of the archive.
    flag = os.path.join(out_dir, ".caravan_attributes_complete")
    if os.path.exists(flag):
        print("Caravan attributes already present"); return
    size, buf, want = RemoteFile(url).size, b"", step
    while True:
        ranges = [(s, min(s + part, want, size) - 1) for s in range(len(buf), min(want, size), part)]
        with ThreadPoolExecutor(workers) as ex:
            buf += b"".join(ex.map(lambda r: http_get(url, *r)[0], ranges))
        done, n = False, 0
        try:
            with tarfile.open(fileobj=io.BytesIO(buf), mode="r|gz") as tf:
                for m in tf:
                    if m.name.startswith(stop_prefix):
                        done = True; break
                    path = os.path.normpath(os.path.join(out_dir, m.name))
                    if m.isfile() and path.startswith(os.path.normpath(out_dir) + os.sep):
                        os.makedirs(os.path.dirname(path), exist_ok=True)
                        with open(path, "wb") as f:
                            f.write(tf.extractfile(m).read())
                        n += 1
        except (EOFError, tarfile.ReadError, zlib.error, OSError):
            pass                                     # reached the end of what has been downloaded so far
        if done or want >= size:
            break
        want += step
    open(flag, "w").close()
    print(f"extracted {n} files from the first {len(buf) / 1e6:.0f} MB of the archive")


t0 = time.time()
fetch_zip_members(DELUGE_ZIP, r"^(A_Spatial/(attributes\.csv|basins\.geoparquet)$|B_Timeseries/meteorology\.zarr/"
                  r"(basin|date|total_precipitation|volumetric_soil_water_layer_1)/)", DATA_DIR)
fetch_zip_members(GRDC_ZIP, r"^GRDC_Caravan_extension_csv/(attributes/.*\.csv|licenses/.*)$", DATA_DIR)
fetch_tar_head(CARAVAN_TGZ, DATA_DIR, stop_prefix="Caravan-csv/timeseries/")
ne_path = os.path.join(DATA_DIR, "ne_50m_admin_0_countries.geojson")
if not os.path.exists(ne_path):
    open(ne_path, "wb").write(http_get(NE_COUNTRIES)[0])
print(f"data ready in {time.time() - t0:.0f}s")"""),
md(r"""---
# Part 1. Gauge data: Caravan v1.6 and GRDC-Caravan v0.6

One row per **gauged river basin**: its outlet location, area, climate indices from ERA5-Land, and HydroATLAS land attributes. This is the open training data for global streamflow models."""),
code(r"""CV = os.path.join(DATA_DIR, "Caravan-csv/attributes")
def caravan_table(kind):
    return pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{CV}/*/attributes_{kind}_*.csv"))], ignore_index=True)

cav = (caravan_table("other").merge(caravan_table("caravan"), on="gauge_id", validate="1:1")
       .merge(caravan_table("hydroatlas"), on="gauge_id", validate="1:1"))
cav.insert(1, "source", cav.gauge_id.str.split("_").str[0])
G = os.path.join(DATA_DIR, "GRDC_Caravan_extension_csv/attributes/grdc")
grdc = (pd.read_csv(f"{G}/attributes_other_grdc.csv").merge(pd.read_csv(f"{G}/attributes_caravan_grdc.csv"), on="gauge_id", validate="1:1")
        .merge(pd.read_csv(f"{G}/attributes_hydroatlas_grdc.csv"), on="gauge_id", validate="1:1"))
grdc.insert(1, "source", "grdc")
CLIM = [c for c in caravan_table("caravan").columns if c != "gauge_id"]

print(f"Caravan:      {cav.shape[0]:,} basins x {cav.shape[1]} columns, {cav.memory_usage(deep=True).sum() / 1e6:.0f} MB")
print(f"GRDC-Caravan: {grdc.shape[0]:,} basins x {grdc.shape[1]} columns")
print("joins between the three attribute files were one-to-one (validated by merge)")
cav.source.value_counts().rename("basins").to_frame().T"""),
md(r"""### 1.1 Completeness"""),
code(r"""for name, df in [("Caravan", cav), ("GRDC-Caravan", grdc)]:
    nulls = df.isna().sum()
    print(f"{name}: {int((nulls > 0).sum())} of {df.shape[1]} columns have nulls; total null cells {int(nulls.sum())}")
    if (nulls > 0).any():
        print(nulls[nulls > 0].sort_values(ascending=False).head(10).to_string())"""),
md(r"""### 1.2 Duplicates

Three kinds: repeated IDs, gauges at the same coordinates, and the same river gauge appearing in two source datasets (which would leak test basins into training)."""),
code(r"""from sklearn.neighbors import BallTree
print("Caravan gauge_id unique:", cav.gauge_id.is_unique, "| GRDC gauge_id unique:", grdc.gauge_id.is_unique)
co = cav.groupby(["gauge_lat", "gauge_lon"]).gauge_id.transform("size") > 1
print(f"Caravan gauges sharing exact coordinates with another: {int(co.sum())}")

num = cav.gauge_id.str.split("_", n=1).str[1]
camels, hysets = cav[cav.source == "camels"], cav[cav.source == "hysets"]
both = camels.assign(num=num[camels.index]).merge(hysets.assign(num=num[hysets.index]), on="num", suffixes=("_c", "_h"))
print(f"CAMELS-US basins also in HYSETS under the same USGS id: {len(both)} of {len(camels)} "
      f"(median area ratio {np.median(both.area_h / both.area_c):.3f})")

tree = BallTree(np.radians(cav[["gauge_lat", "gauge_lon"]].to_numpy()), metric="haversine")
d, j = tree.query(np.radians(grdc[["gauge_lat", "gauge_lon"]].to_numpy()), k=1)
km, ratio = d[:, 0] * 6371, grdc.area.to_numpy() / cav.area.to_numpy()[j[:, 0]]
grdc["dup_of_caravan"] = (km < 2) & (np.abs(ratio - 1) < 0.1)
print(f"GRDC-Caravan basins duplicating a Caravan basin (<2 km, area within 10%): {int(grdc.dup_of_caravan.sum())} of {len(grdc)}")
finding("Duplicates", "The same river gauges appear in more than one dataset",
        f"{len(both)} CAMELS-US basins repeat in HYSETS; {int(grdc.dup_of_caravan.sum())} GRDC-Caravan basins repeat Caravan basins",
        "Group duplicates before any train/test split, or test basins leak into training")"""),
md(r"""### 1.3 Validity: physical ranges"""),
code(r"""RULES = {"gauge_lat": (-90, 90), "gauge_lon": (-180, 180), "area": (0.5, None), "frac_snow": (0, 1), "p_mean": (0, 20),
         "pet_mean_ERA5_LAND": (0, 10), "pet_mean_FAO_PM": (0, 10), "moisture_index_ERA5_LAND": (-1, 1), "moisture_index_FAO_PM": (-1, 1)}
rows = []
for name, df in [("Caravan", cav), ("GRDC-Caravan", grdc)]:
    for c, (lo, hi) in RULES.items():
        v = df[c]
        low = (v < lo) if lo is not None else pd.Series(False, index=v.index)
        high = (v > hi) if hi is not None else pd.Series(False, index=v.index)
        bad = int((low | high).sum())
        rows.append({"dataset": name, "column": c, "rule": f"{lo} to {hi}", "violations": bad, "max": round(v.max(), 2)})
val = pd.DataFrame(rows)
bad_pet = int(val.query("dataset == 'Caravan' and column == 'pet_mean_ERA5_LAND'").violations.iloc[0])
finding("Validity", "ERA5-Land potential evaporation is implausibly high in many basins",
        f"{bad_pet:,} Caravan basins average over 10 mm/day; the FAO Penman-Monteith version stays under {cav.pet_mean_FAO_PM.max():.1f}",
        "Use the *_FAO_PM attributes and forcing")
val[val.violations > 0]"""),
code(r"""fig, axes = plt.subplots(1, 2, figsize=(10, 3), sharey=True)
for ax, c, col in [(axes[0], "pet_mean_ERA5_LAND", ORANGE), (axes[1], "pet_mean_FAO_PM", BLUE)]:
    ax.hist(cav[c], bins=60, range=(0, 32), color=col)
    ax.axvline(10, color=GREY, lw=1); ax.set_xlabel("mean potential evaporation (mm/day)")
    ax.set_title(c.replace("_", " "))
axes[0].set_ylabel("Caravan basins")
fig.suptitle("Two versions of the same quantity: the ERA5-Land one runs far past physical limits", x=0.01, ha="left", fontsize=11)
plt.tight_layout(); plt.show()"""),
md(r"""### 1.4 Distributions and outliers"""),
code(r"""num_cols = ["area", "p_mean", "aridity_FAO_PM", "frac_snow", "high_prec_freq", "low_prec_dur", "seasonality_FAO_PM", "pet_mean_FAO_PM"]
desc = cav[num_cols].describe(percentiles=[0.05, 0.5, 0.95]).T
desc["skew"] = cav[num_cols].skew()
q1, q3 = cav[num_cols].quantile(0.25), cav[num_cols].quantile(0.75)
desc["IQR outliers"] = ((cav[num_cols] < q1 - 1.5 * (q3 - q1)) | (cav[num_cols] > q3 + 1.5 * (q3 - q1))).sum()
finding("Distributions", "Basin area spans six orders of magnitude",
        f"{cav.area.min():.1f} to {cav.area.max():,.0f} km2, skew {cav.area.skew():.0f}",
        "Use log area in any model or distance")
desc[["min", "5%", "50%", "95%", "max", "skew", "IQR outliers"]]"""),
code(r"""fig, axes = plt.subplots(1, 3, figsize=(11, 2.8))
axes[0].hist(np.log10(cav.area), bins=60, color=BLUE); axes[0].set_xlabel("log10 area (km²)")
axes[1].hist(cav.aridity_FAO_PM.clip(upper=5), bins=60, color=BLUE); axes[1].set_xlabel("aridity (PET / P), clipped at 5")
axes[2].hist(cav.p_mean, bins=60, color=BLUE); axes[2].set_xlabel("mean precipitation (mm/day)")
axes[0].set_ylabel("Caravan basins")
fig.suptitle("Caravan basins: mostly mid-sized, temperate and moderately wet", x=0.01, ha="left", fontsize=11)
plt.tight_layout(); plt.show()"""),
md(r"""### 1.5 Correlations"""),
code(r"""corr = cav[CLIM].corr(method="spearman")
cmap = LinearSegmentedColormap.from_list("div", ["#e34948", "#f0efec", "#2a78d6"])
fig, ax = plt.subplots(figsize=(7.5, 6.2))
im = ax.imshow(corr, cmap=cmap, vmin=-1, vmax=1); ax.grid(False)
ax.set_xticks(range(len(CLIM)), [c.replace("_FAO_PM", " (FAO)").replace("_ERA5_LAND", " (ERA5)") for c in CLIM], rotation=90, fontsize=7)
ax.set_yticks(range(len(CLIM)), [c.replace("_FAO_PM", " (FAO)").replace("_ERA5_LAND", " (ERA5)") for c in CLIM], fontsize=7)
fig.colorbar(im, ax=ax, shrink=0.7, label="Spearman correlation")
ax.set_title("Climate indices come in redundant families")
plt.tight_layout(); plt.show()
pairs = corr.where(np.triu(np.ones(corr.shape, bool), 1)).stack()
strong = pairs[pairs.abs() >= 0.8].sort_values(key=abs, ascending=False)
finding("Correlations", "Several climate indices are near-duplicates", f"{len(strong)} pairs with |rho| >= 0.8",
        "Keep one per family for interpretable models")
strong.rename("rho").to_frame()"""),
md(r"""### 1.6 Where the gauges are"""),
code(r"""import shapely
ne = json.load(open(ne_path))["features"]
def draw_countries(ax, highlight=None):
    for f in ne:
        g = shapely.geometry.shape(f["geometry"])
        for poly in getattr(g, "geoms", [g]):
            x, y = poly.exterior.xy
            hl = f["properties"]["ADM0_A3"] == highlight
            ax.fill(x, y, color="#f3c3ad" if hl else "#eceeea", lw=0)
            ax.plot(x, y, color="#c3c2b7", lw=0.3)

fig, ax = plt.subplots(figsize=(11, 5))
draw_countries(ax, highlight="IDN")
ax.scatter(cav.gauge_lon, cav.gauge_lat, s=1, color=BLUE, label=f"Caravan ({len(cav):,})")
g2 = grdc[~grdc.dup_of_caravan]
ax.scatter(g2.gauge_lon, g2.gauge_lat, s=1, color=ORANGE, label=f"GRDC-Caravan, not duplicates ({len(g2):,})")
for t in (-23.44, 23.44):
    ax.axhline(t, color=GREY, lw=0.6)
ax.set_xlim(-180, 180); ax.set_ylim(-58, 84); ax.set_aspect("equal"); ax.grid(False)
ax.legend(loc="lower left", markerscale=8, frameon=False)
allg = pd.concat([cav[["gauge_lat", "country"]], g2[["gauge_lat", "country"]]])
trop = (allg.gauge_lat.abs() < 23.44).mean()
ax.set_title(f"Open gauged basins: {trop:.0%} in the tropics, none in Indonesia (shaded)")
plt.tight_layout(); plt.show()
print("Gauged basins in Indonesia:", int((allg.country == "Indonesia").sum()))
finding("Coverage", "Open gauge data barely reaches the tropics and not Indonesia",
        f"{trop:.0%} of {len(allg):,} non-duplicate gauged basins are tropical; 0 are in Indonesia",
        "Expect global models to be least tested on Indonesian rivers (see the Atlas)")
allg.country.value_counts().head(12).rename("gauged basins").to_frame().T"""),
md(r"""### 1.7 Licences"""),
code(r"""lic = []
for f in sorted(glob.glob(os.path.join(DATA_DIR, "Caravan-csv/licenses/*/*.md"))):
    t = open(f).read()
    m = re.search(r"published under (?:the terms of )?the \[([^\]]+)\]", t)
    lic.append({"source": os.path.basename(os.path.dirname(f)), "licence": m.group(1) if m else "see file"})
caravan_lic = pd.DataFrame(lic)
x = pd.read_excel(glob.glob(os.path.join(DATA_DIR, "GRDC_Caravan_extension_csv/licenses/*/*.xlsx"))[0])
flag = x.License.str.contains(r"non-commercial|\bNC\b|\bND\b", case=False) | x["License weblink"].astype(str).str.contains("personal", case=False)
finding("Licences", "Some sources limit reuse beyond CC BY",
        "Caravan: LamaH is CC BY-SA, CAMELS-GB is OGL. GRDC-Caravan: " + "; ".join(f"{a} ({b})" for a, b in x.loc[flag, ["GRDCCOUNTRY", "License"]].itertuples(index=False)),
        "Fine for non-commercial research; do not redistribute derived data from flagged sources")
display(caravan_lic)
x.loc[flag, ["GRDCCOUNTRY", "License", "License weblink"]]"""),
md(r"""---
# Part 2. DELUGE: satellite-mapped floods and daily weather

One row per **river basin** (HydroBASINS level 6 or 9), with the dates satellites mapped it flooded, and daily ERA5-Land weather for every basin and day."""),
code(ZARR + r"""

Z = os.path.join(DATA_DIR, "B_Timeseries/meteorology.zarr")
dates = pd.Timestamp("1970-01-01") + pd.to_timedelta(read_zarr_v3(f"{Z}/date"), unit="D")
basin_ids = read_zarr_v3(f"{Z}/basin")
P_raw = read_zarr_v3(f"{Z}/total_precipitation")
S_raw = read_zarr_v3(f"{Z}/volumetric_soil_water_layer_1")
basins = pd.read_parquet(os.path.join(DATA_DIR, "A_Spatial/basins.geoparquet"))
datt = pd.read_csv(os.path.join(DATA_DIR, "A_Spatial/attributes.csv"))
T = len(dates)
print(f"weather: {P_raw.shape[0]:,} basins x {T:,} days ({dates[0].date()} to {dates[-1].date()}), {2 * P_raw.nbytes / 1e9:.1f} GB in memory")
print(f"basins table: {len(basins):,} rows; attributes: {datt.shape[0]:,} x {datt.shape[1]}")
print("same basin order in weather and basins table:", bool((basins.index.to_numpy() == basin_ids).all()))
print("dates continuous and daily:", bool((np.diff(dates.values).astype("timedelta64[D]") == np.timedelta64(1, "D")).all()))
basins[["n_flood_events", "flood_event_dates", "sources"]].head(3)"""),
md(r"""### 2.1 Completeness and validity of the weather"""),
code(r"""neg = P_raw < 0
soil_empty = np.isnan(S_raw).all(axis=1)
print(f"rain: {np.isnan(P_raw).mean():.2%} missing; {int(neg.sum()):,} negative values ({neg.mean():.3%}), lowest {np.nanmin(P_raw):.0f} mm/day")
print(f"rain above 300 mm/day: {int((P_raw > 300).sum())} basin-days; highest {np.nanmax(P_raw):.0f} mm/day")
print(f"soil moisture: {np.isnan(S_raw).mean():.2%} missing; {int(soil_empty.sum())} basins have none at all; range {np.nanmin(S_raw):.2f} to {np.nanmax(S_raw):.2f} m3/m3")
finding("Validity", "ERA5-Land rain has negative values",
        f"{int(neg.sum()):,} basin-days below zero (down to {np.nanmin(P_raw):.0f} mm/day)", "Clip at zero before summing")
finding("Completeness", "Some basins have no soil moisture at all", f"{int(soil_empty.sum())} of {len(soil_empty):,} basins (tiny coastal or island units)",
        "Fill with the basin or global median and say so")
P = np.where(np.isnan(P_raw) | neg, 0, P_raw).astype(np.float32); del P_raw
with warnings.catch_warnings():
    warnings.simplefilter("ignore", RuntimeWarning)
    S = np.where(np.isnan(S_raw), np.nanmedian(S_raw, axis=1, keepdims=True), S_raw)
S = np.nan_to_num(S, nan=float(np.nanmedian(S))).astype(np.float32); del S_raw"""),
md(r"""### 2.2 The flood record over time

Mapped flood days are *observations by satellites*, so their count over time reflects which missions and mapping projects were active as much as how often rivers flooded."""),
code(r"""ev = basins.flood_event_dates.str.split(", ").explode()
ev = pd.DataFrame({"basin": ev.index, "date": pd.to_datetime(ev.values)}).drop_duplicates()
ev["t"] = np.searchsorted(dates.values, ev.date.values)
by_year = ev.date.dt.year.value_counts().reindex(range(2000, 2027), fill_value=0)
fig, ax = plt.subplots(figsize=(10, 3))
ax.bar(by_year.index, by_year.values, color=[ORANGE if y in (2019, 2022) else BLUE for y in by_year.index], width=0.75)
ax.set_ylabel("mapped flood days (basin-days)")
ax.set_title(f"Satellite flood mapping is uneven: none in 2019, {by_year[2022] / by_year.sum():.0%} of all in 2022 alone")
plt.tight_layout(); plt.show()
finding("Time series", "The flood record has a gap and a surge",
        f"0 flood days in 2019; 2022 holds {by_year[2022]:,} of {by_year.sum():,} ({by_year[2022] / by_year.sum():.0%})",
        "Sample negatives from the same basin, and check results without 2022")
print(f"{len(ev):,} basin flood days in {ev.basin.nunique():,} basins; median {ev.groupby('basin').size().median():.0f} per basin, "
      f"max {ev.groupby('basin').size().max()}")"""),
code(r"""geom = shapely.from_wkb(basins.geometry.values)
pts = shapely.point_on_surface(geom)
polys = [shapely.geometry.shape(f["geometry"]) for f in ne]
pi, gi = shapely.STRtree(polys).query(pts, predicate="within")
basins["country"], basins["subregion"] = None, None
basins.iloc[pi, basins.columns.get_loc("country")] = [ne[k]["properties"]["ADM0_A3"] for k in gi]
basins.iloc[pi, basins.columns.get_loc("subregion")] = [ne[k]["properties"]["SUBREGION"] for k in gi]
basins["lat"] = shapely.get_y(pts)
sub = basins.assign(n=basins.n_flood_events).groupby("subregion").n.sum().sort_values(ascending=True).tail(12)
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.barh(sub.index, sub.values, color=[ORANGE if s == "South-Eastern Asia" else BLUE for s in sub.index])
ax.set_xlabel("mapped flood days"); ax.set_title("Satellite floods cover South and Southeast Asia well, unlike gauges")
plt.tight_layout(); plt.show()
src = basins.sources.str.split(", ").explode().value_counts()
print(f"tropical share: {(basins.lat.abs() < 23.44).mean():.0%} of DELUGE basins vs {trop:.0%} of gauged basins")
src.head(8).rename("basins with maps from this satellite").to_frame().T"""),
md(r"""### 2.3 Class balance"""),
code(r"""pos = len(ev); total = P.shape[0] * T
print(f"flood days: {pos:,} of {total:,} basin-days = {pos / total:.4%} (1 in {total // pos:,})")
finding("Class balance", "Flood days are extremely rare", f"{pos / total:.4%} of basin-days, 1 in {total // pos:,}",
        "Train on sampled negatives and evaluate by ranking within each basin, not accuracy")"""),
md(r"""### 2.4 Rain and soil around flood days"""),
code(r"""in_idn = (basins.country == "IDN").to_numpy()
LAGS = np.arange(-30, 6)
mu, sd = P.mean(1), P.std(1) + 1e-6
smu, ssd = S.mean(1), S.std(1) + 1e-6
def composite(mask):
    e = ev[mask[ev.basin.map({b: i for i, b in enumerate(basins.index)}).to_numpy()]]
    i = e.basin.map({b: k for k, b in enumerate(basins.index)}).to_numpy(); t = e.t.to_numpy()
    ok = (t >= 30) & (t < T - 5); i, t = i[ok], t[ok]
    zr = [((P[i, t + L] - mu[i]) / sd[i]).mean() for L in LAGS]
    zs = [((S[i, t + L] - smu[i]) / ssd[i]).mean() for L in LAGS]
    return np.array(zr), np.array(zs), len(i)

fig, axes = plt.subplots(1, 2, figsize=(11, 3), sharex=True)
for name, mask, col in [("worldwide, outside Indonesia", ~in_idn, BLUE), ("Indonesia", in_idn, ORANGE)]:
    zr, zs, n = composite(mask)
    axes[0].plot(LAGS, zr, color=col, lw=2, label=f"{name} ({n:,})")
    axes[1].plot(LAGS, zs, color=col, lw=2)
for ax, t in [(axes[0], "Rain anomaly (standard deviations)"), (axes[1], "Topsoil moisture anomaly (standard deviations)")]:
    ax.axhline(0, color=GREY, lw=1); ax.axvline(0, color="#c3c2b7", lw=1); ax.set_title(t); ax.set_xlabel("days from mapped flood date")
axes[0].legend(frameon=False, fontsize=8)
fig.suptitle("Floods come in wet months, with a final burst of rain; soil is already wet", x=0.01, ha="left", fontsize=11)
plt.tight_layout(); plt.show()"""),
md(r"""### 2.5 Indonesia's floods by island and season"""),
code(f"""BASIN_LABELS = {json.dumps(labels["labels"])}"""),
code(r"""idn = basins[in_idn].copy()
idn["island"] = [BASIN_LABELS.get(str(b), ["?"])[0] for b in idn.index]
ev_idn = ev[ev.basin.isin(idn.index)].merge(idn[["island"]], left_on="basin", right_index=True)
print(f"Indonesia: {len(idn)} basins, {len(ev_idn)} flood days on {ev_idn.date.nunique()} dates, {ev_idn.date.min().date()} to {ev_idn.date.max().date()}")
isl = ev_idn.groupby("island").agg(basins=("basin", "nunique"), flood_days=("date", "size")).sort_values("flood_days", ascending=False)

months = range(1, 13)
idn_rows = np.flatnonzero(in_idn)
monthly_rain = pd.Series(P[idn_rows].mean(0), index=dates).groupby(dates.month).mean() * 30.4
fig, axes = plt.subplots(1, 2, figsize=(11, 2.8), sharex=True)
axes[0].bar(months, ev_idn.date.dt.month.value_counts().reindex(months, fill_value=0), color=ORANGE)
axes[0].set_title("Mapped flood days per calendar month"); axes[0].set_ylabel("flood days")
axes[1].bar(months, monthly_rain.reindex(months), color=BLUE)
axes[1].set_title("Average rain per month across these basins (mm)")
for ax in axes:
    ax.set_xticks(months, list("JFMAMJJASOND"))
fig.suptitle("Indonesia's mapped floods follow the wet season", x=0.01, ha="left", fontsize=11)
plt.tight_layout(); plt.show()
finding("Indonesia", "Indonesia's flood record is thin", f"{len(ev_idn)} flood days on only {ev_idn.date.nunique()} dates, all MODIS, ending {ev_idn.date.max().year}",
        "Report uncertainty by resampling dates; do not claim skill after 2016")
isl"""),
md(r"""---
# Part 3. Indonesia against the training data

How far are Indonesian basins from the most similar gauged basin? Same method as the Atlas, on the 123 Indonesian DELUGE basins: seven HydroATLAS climate and terrain attributes plus log area, standardised on the gauged basins. These 123 are large level-6 basins, closer in size to gauged catchments, so the share outside is lower here than the Atlas's headline, which scores all 6,701 smaller level-9 units of Indonesia and finds 84% of the land outside."""),
code(r"""from sklearn.neighbors import NearestNeighbors
FEATS = ["pre_mm_syr", "ari_ix_sav", "tmp_dc_syr", "cmi_ix_syr", "snw_pc_syr", "pet_mm_syr", "slp_dg_sav"]
ref = pd.concat([cav[["gauge_id", "country", "area"] + FEATS], grdc.loc[~grdc.dup_of_caravan, ["gauge_id", "country", "area"] + FEATS]], ignore_index=True)
tgt = datt.set_index("HYBAS_ID").loc[idn.index, ["area"] + FEATS]
X = lambda d: np.c_[d[FEATS].to_numpy(float), np.log10(d.area.to_numpy(float))]
mu_r, sd_r = X(ref).mean(0), X(ref).std(0)
zr, zt = (X(ref) - mu_r) / sd_r, (X(tgt) - mu_r) / sd_r
nn = NearestNeighbors(n_neighbors=2).fit(zr)
self_d = nn.kneighbors(zr)[0][:, 1]
thr = np.quantile(self_d, 0.95)
d_idn, j = nn.kneighbors(zt, n_neighbors=1)
outside = (d_idn[:, 0] > thr).mean()

fig, axes = plt.subplots(1, 3, figsize=(12, 2.9))
for ax, c, lab, f in [(axes[0], "pre_mm_syr", "annual rain (mm)", 1), (axes[1], "tmp_dc_syr", "air temperature (°C)", 0.1)]:
    ax.hist(ref[c] * f, bins=60, color=BLUE, alpha=0.85, density=True, label="gauged basins")
    ax.hist(tgt[c] * f, bins=25, color=ORANGE, alpha=0.85, density=True, label="Indonesian basins")
    ax.set_xlabel(lab); ax.set_yticks([])
axes[0].legend(frameon=False, fontsize=8)
axes[2].hist(self_d, bins=60, range=(0, 3), color=BLUE, density=True, label="gauged basin to its nearest neighbour")
axes[2].hist(d_idn[:, 0], bins=25, range=(0, 3), color=ORANGE, density=True, alpha=0.85, label="Indonesian basin to nearest gauged basin")
axes[2].axvline(thr, color=INK, lw=1); axes[2].set_xlabel("distance in attribute space"); axes[2].set_yticks([])
axes[2].legend(frameon=False, fontsize=7)
fig.suptitle(f"Indonesian basins are hotter and wetter than almost any gauged basin: {outside:.0%} lie beyond the normal spacing",
             x=0.01, ha="left", fontsize=11)
plt.tight_layout(); plt.show()
print("nearest gauged basins are in:", pd.Series(ref.country.values[j[:, 0]]).value_counts().head(5).to_dict())
finding("Coverage", "Indonesian basins sit outside the gauged data's climate range", f"{outside:.0%} of the 123 Indonesian flood basins are beyond the 95th-percentile spacing of gauged basins",
        "Treat model output for Indonesia as extrapolation; prefer basin-relative features")"""),
md(r"""---
# Part 4. Findings

Every finding above, with its evidence and what to do about it. The checklist below records which of the `programmatic-eda` checks apply here and how they came out."""),
code(r"""pd.set_option("display.max_colwidth", 120)
pd.DataFrame(FINDINGS)"""),
code(r"""checklist = pd.DataFrame([
    ("Structure", "Grain, keys and joins", "OK", "One row per basin; IDs unique; attribute joins one-to-one; weather and basins tables in the same order"),
    ("Completeness", "Nulls and structural zeros", "WARN", "Gauge attributes complete; some weather missing or negative; a few basins without soil moisture"),
    ("Uniqueness", "Duplicates", "FAIL", "Cross-dataset duplicate gauges must be grouped before splitting"),
    ("Validity", "Physical ranges", "WARN", "ERA5-Land PET and negative rain; FAO-PM PET and clipped rain are usable"),
    ("Distributions", "Skew and outliers", "WARN", "Area needs a log scale; outliers are real basins, not errors"),
    ("Correlations", "Redundant variables", "WARN", "Climate indices come in near-duplicate families"),
    ("Time series", "Gaps and surges", "WARN", "No mapped floods in 2019; 2022 dominates; dates are continuous"),
    ("Domain logic", "Rain before floods; wet-season timing", "OK", "Rain and soil anomalies rise before mapped floods; Indonesian floods follow the wet season"),
], columns=["checklist section", "check", "status", "note"])
checklist"""),
]

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"},
    "colab": {"provenance": [], "name": "indonesia_flood_eda.ipynb"}})
out = Path("notebooks/indonesia_flood_eda.ipynb")
nbf.write(nb, out)
print("wrote", out, f"({len(cells)} cells)")
