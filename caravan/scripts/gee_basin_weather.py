"""Daily ERA5-Land rain and topsoil moisture averaged over Indonesia's 231 level-6 catchments, via Earth Engine.

Uses a service-account key (GEE_KEY env var, default ../earth-engine-key.json; git-ignored, never printed).
The key's Cloud project must be registered for Earth Engine. Resumable: each year is cached in data/gee/.
Run from caravan/: .venv/bin/python scripts/gee_basin_weather.py
Writes data/gee/basin_weather_era5land.parquet (hybas_id, date, rain_mm, soil_m3m3).
"""
import json
import os
import time
from pathlib import Path

import ee
import pandas as pd

KEY = os.environ.get("GEE_KEY", "../earth-engine-key.json")
OUT = Path("data/gee")
OUT.mkdir(parents=True, exist_ok=True)
info = json.load(open(KEY))
ee.Initialize(ee.ServiceAccountCredentials(info["client_email"], KEY), project=info["project_id"])

members = json.load(open("data/product_b/l6_catchments.json"))["members"]
lev6 = ee.FeatureCollection("WWF/HydroATLAS/v1/Basins/level06")
catchments = ee.FeatureCollection([
    ee.Feature(lev6.filter(ee.Filter.inList("HYBAS_ID", v)).geometry().dissolve(maxError=100), {"hybas_id": int(t)})
    for t, v in members.items()])
era5 = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
BANDS = ["total_precipitation_sum", "volumetric_soil_water_layer_1"]
print("bands available:", [b for b in era5.first().bandNames().getInfo() if b in BANDS])
last = ee.Date(era5.filterDate("2025-01-01", "2030-01-01").aggregate_max("system:time_start")).format("YYYY-MM-dd").getInfo()
print("latest ERA5-Land day:", last)


def table(start, end):
    img = era5.filterDate(start, end).select(BANDS).toBands()
    fc = img.reduceRegions(collection=catchments, reducer=ee.Reducer.mean(), scale=11132, tileScale=4).getInfo()
    rows = []
    for f in fc["features"]:
        p = f["properties"]
        for d in sorted({k.split("_")[0] for k in p if k[:8].isdigit()}):
            rows.append((p["hybas_id"], f"{d[:4]}-{d[4:6]}-{d[6:8]}", p.get(f"{d}_total_precipitation_sum"),
                         p.get(f"{d}_volumetric_soil_water_layer_1")))
    return rows


for year in range(1999, int(last[:4]) + 1):
    cache = OUT / f"year_{year}.parquet"
    if cache.exists():
        continue
    t0 = time.time()
    for attempt in range(4):
        try:
            rows = (table(f"{year}-01-01", f"{year + 1}-01-01") if attempt < 2 else
                    table(f"{year}-01-01", f"{year}-07-01") + table(f"{year}-07-01", f"{year + 1}-01-01"))
            break
        except Exception as e:
            print(f"  {year}: retry after {str(e)[:120]}")
            time.sleep(15 * (attempt + 1))
    else:
        raise SystemExit(f"{year} failed four times")
    pd.DataFrame(rows, columns=["hybas_id", "date", "precip_m", "soil_m3m3"]).to_parquet(cache, index=False)
    print(f"{year}: {len(rows):,} rows in {time.time() - t0:.0f}s")

df = pd.concat(pd.read_parquet(f) for f in sorted(OUT.glob("year_*.parquet")))
df["rain_mm"] = df.pop("precip_m") * 1000
df.to_parquet(OUT / "basin_weather_era5land.parquet", index=False)
print(df.shape, "missing values:", int(df.isna().sum().sum()), "->", OUT / "basin_weather_era5land.parquet")
