"""News-reported floods in Indonesia as points, for the local (0.25-degree cell) test.

Groundsource (Mayo et al., Google, 2026; https://zenodo.org/records/18647054; CC BY 4.0) gives each event a polygon,
a start date and an end date. This keeps the events whose point-on-surface lies in Indonesia (Natural Earth 1:50m)
and writes that point, the dates and the polygon's area.

Usage (from caravan/):
  python scripts/cell_events.py data/groundsource/groundsource_2026.parquet data/whatif data/cells/idn_events.parquet
"""
import json
import os
import sys

import pandas as pd
import pyarrow.parquet as pq
import shapely

BBOX = (94.0, -12.0, 142.0, 7.0)  # Indonesia, generous; only used to skip far-away events early
src, data_dir, out = sys.argv[1:4]
ne = json.load(open(os.path.join(data_dir, "ne_50m_admin_0_countries.geojson"), encoding="utf-8"))
idn = next(shapely.geometry.shape(f["geometry"]) for f in ne["features"] if f["properties"]["ADM0_A3"] == "IDN")
shapely.prepare(idn)

rows = []
for batch in pq.ParquetFile(src).iter_batches(batch_size=200_000, columns=["geometry", "start_date", "end_date", "area_km2"]):
    df = batch.to_pandas()
    g = shapely.from_wkb(df.geometry.values)
    b = shapely.bounds(g)
    near = (b[:, 2] >= BBOX[0]) & (b[:, 0] <= BBOX[2]) & (b[:, 3] >= BBOX[1]) & (b[:, 1] <= BBOX[3])
    df, pts = df[near].reset_index(drop=True), shapely.point_on_surface(g[near])
    ins = shapely.contains(idn, pts)
    rows.append(pd.DataFrame({"lat": shapely.get_y(pts)[ins], "lon": shapely.get_x(pts)[ins], "start": pd.to_datetime(df.start_date.values[ins]),
                              "end": pd.to_datetime(df.end_date.values[ins]), "area_km2": df.area_km2.values[ins]}))
ev = pd.concat(rows, ignore_index=True)
os.makedirs(os.path.dirname(out), exist_ok=True)
ev.to_parquet(out, index=False)
q = ev.area_km2.quantile([.5, .9, .99])
print(f"{len(ev):,} events with their point in Indonesia, {ev.start.min().date()} to {ev.end.max().date()}; "
      f"polygon area km2: median {q[.5]:.1f}, 90th percentile {q[.9]:.0f}, 99th {q[.99]:.0f}; "
      f"{(ev.area_km2 <= 770).mean():.1%} no larger than one 0.25-degree cell")
