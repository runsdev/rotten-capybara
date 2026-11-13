"""Full set of Indonesian river basins from HydroATLAS BasinATLAS v1.0 (CC BY 4.0; Figshare, no data request).

Reads levels 6 and 9 inside Indonesia's bounding box, keeps units whose interior point lies in Indonesia
(Natural Earth 1:50m), and joins DELUGE flood-event counts (DELUGE uses the same L6/L9 HYBAS_IDs).
Caravan's HydroATLAS attributes describe whole catchments, so BasinATLAS upstream columns (*_u*) are
renamed to Caravan's names (*_s*) for comparability; local sub-basin columns are dropped.
Writes data/tables/indonesia_basins_lev{06,09}.parquet (geometry as WKB).
Run: .venv/bin/python scripts/indonesia_basins.py
"""
import json
import re

import pandas as pd
import pyogrio
import shapely

SHP = "data/hydroatlas/BasinATLAS_v10_shp/BasinATLAS_v10_lev{}.shp"
idn = next(shapely.geometry.shape(f["geometry"]) for f in
           json.load(open("data/ref/ne_50m_admin_0_countries.geojson"))["features"]
           if f["properties"]["ADM0_A3"] == "IDN")
shapely.prepare(idn)
ev = pd.read_parquet("data/deluge/A_Spatial/basins.geoparquet", columns=["n_flood_events", "flood_event_dates"])

for lev in ("06", "09"):
    _, tab = pyogrio.read_arrow(SHP.format(lev), bbox=idn.bounds)
    df = tab.to_pandas()
    geom_col = next(c for c in df.columns if "geom" in c.lower())
    geom = shapely.from_wkb(df.pop(geom_col).values)
    keep = shapely.contains(idn, shapely.point_on_surface(geom))
    df, geom = df[keep].reset_index(drop=True), geom[keep]

    # upstream attributes -> Caravan names (e.g. pre_mm_uyr -> pre_mm_syr); drop local sub-basin ones
    local = [c for c in df.columns if re.fullmatch(r"[a-z]{3}_[a-z]{2}_s[a-z0-9]{2}", c)]
    df = df.drop(columns=local).rename(columns=lambda c: re.sub(r"^([a-z]{3}_[a-z]{2}_)u", r"\1s", c))
    df = df.rename(columns={"UP_AREA": "area"}).join(ev, on="HYBAS_ID")
    df["n_flood_events"] = df.n_flood_events.fillna(0).astype(int)
    df["geometry"] = shapely.to_wkb(geom)
    df.to_parquet(f"data/tables/indonesia_basins_lev{lev}.parquet", index=False)
    print(f"level {lev}: {len(df):,} Indonesian units, {df.SUB_AREA.sum() / 1e3:,.0f}k km2, "
          f"{(df.n_flood_events > 0).sum()} with DELUGE floods ({df.n_flood_events.sum()} events), "
          f"{int(df.COAST.sum())} coastal units, {df.shape[1]} columns")
