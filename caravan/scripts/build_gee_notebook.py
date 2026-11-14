"""Write notebooks/gee_basin_weather.ipynb: daily ERA5-Land rain and topsoil moisture for Indonesia's 231 level-6
catchments, averaged over each catchment in Google Earth Engine (the same kind of series DELUGE provides).
The user runs it once in Colab with their own Earth Engine project; it saves one CSV to download.
Usage: python3 scripts/build_gee_notebook.py   (reads data/product_b/l6_catchments.json)
"""
import json
from pathlib import Path

import nbformat as nbf

members = json.load(open("data/product_b/l6_catchments.json"))["members"]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md(r"""# Basin weather from Google Earth Engine

Daily **ERA5-Land** rain and topsoil moisture (0–7 cm), averaged over each of Indonesia's 231 river catchments (HydroBASINS level 6), from 1999 to the latest available day. The Flood What-If web app uses this to put live weather in context for every basin.

1. Set `PROJECT` below to your Earth Engine–enabled Google Cloud project ID.
2. *Runtime → Run all*. Sign in when asked.
3. Download `basin_weather_era5land.csv` from the file browser when it finishes (about 10–20 minutes; each year is one request).

Data: ERA5-Land daily aggregates (Copernicus Climate Change Service, via Earth Engine) and HydroATLAS level-6 basins (CC BY 4.0)."""),
code(r"""PROJECT = "your-cloud-project-id"   # <- change this
import ee, json, time, datetime
import pandas as pd
try:
    ee.Initialize(project=PROJECT)
except Exception:
    ee.Authenticate()
    ee.Initialize(project=PROJECT)
print("Earth Engine ready")"""),
code("# catchment -> the level-6 units it contains (itself plus everything upstream), from HydroATLAS BasinATLAS v1.0\n"
     f"MEMBERS = {json.dumps(members)}"),
code(r"""lev6 = ee.FeatureCollection("WWF/HydroATLAS/v1/Basins/level06")
all_ids = sorted({m for v in MEMBERS.values() for m in v})
found = lev6.filter(ee.Filter.inList("HYBAS_ID", all_ids)).aggregate_array("HYBAS_ID").getInfo()
missing = set(all_ids) - set(int(x) for x in found)
assert not missing, f"units not found in Earth Engine: {sorted(missing)[:10]}"

def catchment(target, member_ids):
    geom = lev6.filter(ee.Filter.inList("HYBAS_ID", member_ids)).geometry().dissolve(maxError=100)
    return ee.Feature(geom, {"hybas_id": int(target)})

catchments = ee.FeatureCollection([catchment(t, v) for t, v in MEMBERS.items()])
print(catchments.size().getInfo(), "catchments built")

era5 = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
first = era5.first()
print("bands:", first.bandNames().getInfo()[:8], "...")
print("precipitation units: metres per day (multiplied by 1000 below); soil moisture: m3/m3")
last = ee.Date(era5.aggregate_max("system:time_start")).format("YYYY-MM-dd").getInfo()
print("latest ERA5-Land day:", last)"""),
code(r"""BANDS = ["total_precipitation_sum", "volumetric_soil_water_layer_1"]

def year_table(year, start=None, end=None):
    start = start or f"{year}-01-01"
    end = end or f"{year + 1}-01-01"
    img = era5.filterDate(start, end).select(BANDS).toBands()
    fc = img.reduceRegions(collection=catchments, reducer=ee.Reducer.mean(), scale=11132, tileScale=4)
    rows = []
    for f in fc.getInfo()["features"]:
        p = f["properties"]; hid = p["hybas_id"]
        days = sorted({k.split("_")[0] for k in p if k[:8].isdigit()})
        for d in days:
            rows.append((hid, f"{d[:4]}-{d[4:6]}-{d[6:8]}", p.get(f"{d}_total_precipitation_sum"), p.get(f"{d}_volumetric_soil_water_layer_1")))
    return rows

rows = []
last_year = int(last[:4])
for year in range(1999, last_year + 1):
    t0 = time.time()
    for attempt in range(4):
        try:
            if attempt < 2:
                rows += year_table(year)
            else:   # fall back to half-years if a full year is too heavy
                rows += year_table(year, f"{year}-01-01", f"{year}-07-01") + year_table(year, f"{year}-07-01", f"{year + 1}-01-01")
            break
        except Exception as e:
            print(f"  {year}: retrying after {e}")
            time.sleep(10 * (attempt + 1))
    print(f"{year}: {len(rows):,} rows so far ({time.time() - t0:.0f}s)")

df = pd.DataFrame(rows, columns=["hybas_id", "date", "precip_m", "soil_m3m3"])
df["rain_mm"] = df.pop("precip_m") * 1000
df.to_csv("basin_weather_era5land.csv", index=False)
print(df.shape, "->", "basin_weather_era5land.csv")
print("missing values:", int(df.isna().sum().sum()))
df.head()"""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"},
                                                "language_info": {"name": "python"}, "colab": {"provenance": [], "name": "gee_basin_weather.ipynb"}})
nbf.write(nb, Path("notebooks/gee_basin_weather.ipynb"))
print("wrote notebooks/gee_basin_weather.ipynb")
