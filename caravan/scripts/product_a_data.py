"""Data layer for product A: how well do open gauge datasets represent Indonesia's river basins?

Reference ("training") set: Caravan v1.6 + non-duplicate GRDC-Caravan v0.6 basins. Second reference:
DELUGE satellite-flood basins outside Indonesia. Indonesian units: BasinATLAS level 9 (indonesia_basins.py).
Features: 7 HydroATLAS climate/terrain attributes + log area. Elevation and forest are excluded because
BasinATLAS upstream values disagree with the Caravan/DELUGE aggregation (median ratio 0.65; ~11 pp).
Scores: 1-NN distance, IsolationForest, LOF; "outside" = beyond the reference set's own 5% tail.
Calibration: each reference country scored against the reference set with that country removed.

Run: .venv/bin/python scripts/product_a_data.py  -> data/product_a/{basins.geojson,summary.json}
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio
import rasterio
import rasterio.features
import shapely
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors

FEATS = ["pre_mm_syr", "ari_ix_sav", "tmp_dc_syr", "cmi_ix_syr", "snw_pc_syr", "pet_mm_syr", "slp_dg_sav"]
LABEL = {"pre_mm_syr": "annual rainfall", "ari_ix_sav": "wetness (aridity index)", "tmp_dc_syr": "air temperature",
         "cmi_ix_syr": "climate moisture index", "snw_pc_syr": "snow cover", "pet_mm_syr": "potential evaporation",
         "slp_dg_sav": "terrain slope", "area": "basin size"}
ISLANDS = [("Papua", "Papua"), ("Maluku", "Maluku"), ("Kalimantan", "Kalimantan"), ("Sulawesi", "Sulawesi"),
           ("Gorontalo", "Sulawesi"), ("Nusa Tenggara", "Bali & Nusa Tenggara"), ("Bali", "Bali & Nusa Tenggara"),
           ("Jawa", "Java"), ("Jakarta", "Java"), ("Banten", "Java"), ("Yogyakarta", "Java")]  # rest -> Sumatra
G = "data/grdc/GRDC_Caravan_extension_csv/attributes/grdc/"
OUT = Path("data/product_a")
UK = {"England", "Scotland", "Wales", "Northern Ireland", "Great Britain"}


def X(d):
    return np.c_[d[FEATS].to_numpy(float), np.log10(d.area.to_numpy(float))]


def idn_polygon():
    f = json.load(open("data/ref/ne_50m_admin_0_countries.geojson"))["features"]
    return next(shapely.geometry.shape(x["geometry"]) for x in f if x["properties"]["ADM0_A3"] == "IDN")


# ---------- reference sets ----------
c = pd.read_csv("data/tables/attributes_full.csv")[["gauge_id", "country", "area"] + FEATS]
g = (pd.read_csv(G + "attributes_other_grdc.csv")[["gauge_id", "country", "area"]]
     .merge(pd.read_csv(G + "attributes_hydroatlas_grdc.csv")[["gauge_id"] + FEATS], on="gauge_id")
     .merge(pd.read_csv("data/tables/grdc_coverage.csv")[["gauge_id", "dup_of"]], on="gauge_id"))
ref = pd.concat([c, g[g.dup_of.isna()].drop(columns="dup_of")], ignore_index=True)
ref["country"] = ref.country.replace(dict.fromkeys(UK, "United Kingdom"))

idn_poly = idn_polygon()
shapely.prepare(idn_poly)
dbas = pd.read_parquet("data/deluge/A_Spatial/basins.geoparquet", columns=["geometry"]).reset_index()
in_idn = shapely.contains(idn_poly, shapely.point_on_surface(shapely.from_wkb(dbas.geometry.values)))
sat = pd.read_csv("data/deluge/A_Spatial/attributes.csv")[["HYBAS_ID", "area"] + FEATS]
sat = sat[~sat.HYBAS_ID.isin(dbas.HYBAS_ID[in_idn])].dropna()

# ---------- Indonesian units ----------
u = pd.read_parquet("data/tables/indonesia_basins_lev09.parquet")
u = u[u.area > 0].reset_index(drop=True)
geom = shapely.from_wkb(u.geometry.values)

mu, sd = X(ref).mean(0), X(ref).std(0)
zr, zu, zs = (X(ref) - mu) / sd, (X(u) - mu) / sd, (X(sat) - mu) / sd


def knn_outside(zref, zq, q=0.95):
    nn = NearestNeighbors(n_neighbors=2).fit(zref)
    thr = np.quantile(nn.kneighbors(zref)[0][:, 1], q)  # self excluded
    d, j = nn.kneighbors(zq, n_neighbors=1)
    return d[:, 0], j[:, 0], d[:, 0] > thr, thr


u["dist"], j, u["out_knn"], thr = knn_outside(zr, zu)
iso = IsolationForest(n_estimators=500, random_state=0).fit(zr)
u["out_iso"] = iso.score_samples(zu) < np.quantile(iso.score_samples(zr), 0.05)
lof = LocalOutlierFactor(n_neighbors=20, novelty=True).fit(zr)
u["out_lof"] = lof.score_samples(zu) < np.quantile(lof.negative_outlier_factor_, 0.05)
u["dist_sat"] = NearestNeighbors(n_neighbors=1).fit(zs).kneighbors(zu)[0][:, 0]
thr_sat = thr  # same cut-off as for gauges, so the two layers compare like with like
u["out_sat"] = u.dist_sat > thr_sat
u["analog_id"], u["analog_country"] = ref.gauge_id.values[j], ref.country.values[j]

# why different: the 2 features where the unit sits most extreme within the reference distribution
# (mid-rank percentiles so ties count half; snow is left out because it is 0 across Indonesia)
WHY = [f for f in FEATS if f != "snw_pc_syr"] + ["area"]


def midrank(col):
    r, v = np.sort(ref[col].to_numpy(float)), u[col].to_numpy(float)
    return (np.searchsorted(r, v, "left") + np.searchsorted(r, v, "right")) / 2 / len(r)


pct = np.stack([midrank(f) for f in WHY], 1)
order = np.argsort(-abs(pct - 0.5), axis=1)[:, :2]
u["why"] = [[WHY[k] for k in row] for row in order]
u["why_pct"] = [[round(float(pct[i, k]) * 100, 1) for k in row] for i, row in enumerate(order)]

# ---------- island group, parent L6 floods, population ----------
pv = [x for x in json.load(open("data/ref/ne_10m_admin_1_states_provinces.geojson"))["features"]
      if x["properties"]["adm0_a3"] == "IDN"]
pgeom = [shapely.geometry.shape(x["geometry"]) for x in pv]
pname = [x["properties"]["name"] for x in pv]
tree = shapely.STRtree(pgeom)
near = tree.nearest(shapely.point_on_surface(geom))
u["province"] = [pname[k] for k in near]
u["island"] = [next((grp for key, grp in ISLANDS if key in p), "Sumatra") for p in u.province]

_, t6 = pyogrio.read_arrow("data/hydroatlas/BasinATLAS_v10_shp/BasinATLAS_v10_lev06.shp",
                           bbox=idn_poly.bounds, columns=["HYBAS_ID", "PFAF_ID"])
l6 = t6.to_pandas()[["HYBAS_ID", "PFAF_ID"]]
u["parent6"] = (u.PFAF_ID.astype(int) // 1000).map(dict(zip(l6.PFAF_ID.astype(int), l6.HYBAS_ID)))
ev = pd.read_parquet("data/deluge/A_Spatial/basins.geoparquet", columns=["n_flood_events", "flood_event_dates"])
u = u.join(ev.rename(columns={"n_flood_events": "p6_events", "flood_event_dates": "p6_dates"}), on="parent6")
u["p6_events"] = u.p6_events.fillna(0).astype(int)

with rasterio.open("data/ref/idn_ppp_2020_1km_Aggregated_UNadj.tif") as r:
    pop = r.read(1, masked=True).filled(0).astype(float)
    pop[pop < 0] = 0
    lab = rasterio.features.rasterize(((gm, i + 1) for i, gm in enumerate(geom)), out_shape=pop.shape,
                                      transform=r.transform, fill=0, dtype="int32")
u["pop"] = np.bincount(lab.ravel(), weights=pop.ravel(), minlength=len(u) + 1)[1:]

# ---------- calibration: the same test on other countries' level-9 units, own gauges in vs removed ----------
NE = {f["properties"]["ADM0_A3"]: shapely.geometry.shape(f["geometry"])
      for f in json.load(open("data/ref/ne_50m_admin_0_countries.geojson"))["features"]}
CAL = {"USA": "United States of America", "CAN": "Canada", "BRA": "Brazil", "AUS": "Australia", "GBR": "United Kingdom",
       "CHL": "Chile", "AUT": "Austria", "DEU": "Germany", "ZAF": "South Africa", "NOR": "Norway"}


def country_units(a3):
    """Level-9 BasinATLAS units inside a country, with upstream attributes under Caravan names."""
    poly = NE[a3]
    shapely.prepare(poly)
    _, t = pyogrio.read_arrow("data/hydroatlas/BasinATLAS_v10_shp/BasinATLAS_v10_lev09.shp", bbox=poly.bounds,
                              columns=["SUB_AREA", "UP_AREA"] + [f.replace("_s", "_u", 1) for f in FEATS])
    d = t.to_pandas()
    gm = shapely.from_wkb(d.pop(next(k for k in d.columns if "geom" in k.lower())).values)
    d = d[shapely.contains(poly, shapely.point_on_surface(gm))]
    d = d.rename(columns=lambda k: k.replace("_u", "_s", 1) if k[:3] != "UP_" else "area")
    return d[d.area > 0]


def land_outside(d, refmask):
    dist = NearestNeighbors(n_neighbors=1).fit(zr[refmask]).kneighbors((X(d) - mu) / sd)[0][:, 0]
    return round(100 * float((d.SUB_AREA * (dist > thr)).sum() / d.SUB_AREA.sum()), 1), round(float(np.median(dist)), 3)


calib = []
for a3, name in CAL.items():
    d, own = country_units(a3), (ref.country == name).to_numpy()
    (a_in, m_in), (a_out, m_out) = land_outside(d, np.ones(len(ref), bool)), land_outside(d, ~own)
    calib.append({"country": name, "units": len(d), "gauges": int(own.sum()), "area_in": a_in, "area_removed": a_out,
                  "median_in": m_in, "median_removed": m_out})
calib.sort(key=lambda x: -x["area_removed"])

# ---------- summary ----------
w_area, w_pop = u.SUB_AREA / u.SUB_AREA.sum(), u["pop"] / u["pop"].sum()
share = lambda col, w: round(100 * float((w * u[col]).sum()), 1)
summary = {
    "reference": {"gauge_basins": len(ref), "sat_basins": len(sat), "knn_threshold": round(float(thr), 3),
                  "tropical_share_gauges": round(100 * float((abs(pd.concat([pd.read_csv('data/tables/attributes.csv').gauge_lat,
                      pd.read_csv('data/tables_grdc/attributes.csv').set_index('gauge_id').loc[g.loc[g.dup_of.isna(), 'gauge_id'], 'gauge_lat']])) < 23.44).mean()), 1)},
    "indonesia": {"units": len(u), "area_km2": round(float(u.SUB_AREA.sum())), "pop": round(float(u["pop"].sum())),
                  "pop_raster_total": round(float(pop.sum()))},
    "outside": {m: {"units": round(100 * float(u[m].mean()), 1), "area": share(m, w_area), "pop": share(m, w_pop)}
                for m in ["out_knn", "out_iso", "out_lof", "out_sat"]},
    "pop_outside_knn_millions": round(float(u.loc[u.out_knn, "pop"].sum()) / 1e6, 1),
    "sat_threshold": round(float(thr_sat), 3),
    "median_dist": {"gauge": round(float(u.dist.median()), 3), "sat": round(float(u.dist_sat.median()), 3)},
    "by_island": u.groupby("island").apply(lambda d: {
        "units": len(d), "pop_m": round(d["pop"].sum() / 1e6, 1), "area_k": round(d.SUB_AREA.sum() / 1e3),
        "pct_pop_outside": round(100 * d.loc[d.out_knn, "pop"].sum() / max(d["pop"].sum(), 1), 1),
        "pct_pop_outside_sat": round(100 * d.loc[d.out_sat, "pop"].sum() / max(d["pop"].sum(), 1), 1)},
        include_groups=False).to_dict(),
    "top_pop_outside": u[u.out_knn].nlargest(10, "pop")[["HYBAS_ID", "island", "province", "pop", "dist", "analog_country"]]
        .assign(ratio=lambda d: (d.dist / thr).round(2), pop=lambda d: d["pop"].round()).drop(columns="dist")
        .to_dict("records"),
    "analog_countries": u.analog_country.value_counts().head(6).to_dict(),
    "calibration": calib,
    "units_with_floods": int((u.p6_events > 0).sum()),
    "compare": {f: {"ref_median": float(ref[f].median()), "idn_median": float(u[f].median()),
                    "pct_ref_below": round(100 * float((ref[f] < u[f].median()).mean()), 1)} for f in FEATS + ["area"]},
    "labels": LABEL,
}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str))

# ---------- web geometry: shared-edge simplification, rounded ----------
simp = shapely.set_precision(shapely.coverage_simplify(geom, 0.01), 0.001, mode="pointwise")  # display only
feats = []
for i, s in enumerate(simp):
    if shapely.is_empty(s):
        continue
    r = u.iloc[i]
    feats.append({"type": "Feature", "geometry": json.loads(shapely.to_geojson(s)), "properties": {
        "id": int(r.HYBAS_ID), "isl": r.island, "prov": r.province, "a": round(float(r.SUB_AREA)), "ua": round(float(r.area)),
        "pop": round(float(r["pop"])), "d": round(float(r.dist), 2), "ds": round(float(r.dist_sat), 2),
        "o": [int(r.out_knn), int(r.out_iso), int(r.out_lof)], "os": int(r.out_sat),
        "an": r.analog_id, "ac": r.analog_country, "why": r.why, "wp": r.why_pct,
        "ev": int(r.p6_events), "dt": r.p6_dates if isinstance(r.p6_dates, str) else "",
        "f": {k: round(float(r[k])) for k in FEATS}}})
(OUT / "basins.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))

# flood overlay: the level-6 basins with MODIS-mapped floods (DELUGE), and neighbouring land for context
fl = pd.read_parquet("data/tables/indonesia_basins_lev06.parquet")
fl = fl[fl.n_flood_events > 0]
fg = shapely.set_precision(shapely.simplify(shapely.from_wkb(fl.geometry.values), 0.01), 0.001, mode="pointwise")
(OUT / "floods.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
    {"type": "Feature", "geometry": json.loads(shapely.to_geojson(s)),
     "properties": {"n": int(r.n_flood_events), "dt": r.flood_event_dates}} for s, r in zip(fg, fl.itertuples())]},
    separators=(",", ":")))
box = shapely.box(92, -13, 143, 9)
nb = [x for x in json.load(open("data/ref/ne_50m_admin_0_countries.geojson"))["features"]
      if x["properties"]["ADM0_A3"] != "IDN" and shapely.intersects(shapely.geometry.shape(x["geometry"]), box)]
(OUT / "neighbours.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {"n": x["properties"]["NAME"]}, "geometry": json.loads(shapely.to_geojson(
        shapely.set_precision(shapely.simplify(shapely.intersection(shapely.geometry.shape(x["geometry"]), box), 0.02),
                              0.01, mode="pointwise")))} for x in nb]}, separators=(",", ":")))
print(json.dumps({k: summary[k] for k in ["reference", "indonesia", "outside", "pop_outside_knn_millions", "by_island", "analog_countries", "units_with_floods"]}, indent=1))
print("calibration (land outside: own gauges in -> removed):", [(x["country"], x["area_in"], x["area_removed"]) for x in calib])
print("median distance:", summary["median_dist"])
print(f"geojson {(OUT / 'basins.geojson').stat().st_size / 1e6:.1f} MB, {len(feats)} features")
