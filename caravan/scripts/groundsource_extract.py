"""Build the small Groundsource extract the Flood What-If notebook uses as a second test set.

Groundsource (Mayo et al., Google, 2026; https://zenodo.org/records/18647054; CC BY 4.0) lists 2.6 million flood
events found in news articles, each with a polygon, a start date and an end date. This script keeps the events whose
point-on-surface falls inside one of the Indonesian test basins of DELUGE, caps each event at MAX_DAYS days, and
writes one bit per basin and day: was at least one news-reported flood under way?

Usage:
  python scripts/fetch_ranges.py https://zenodo.org/api/records/18647054/files/groundsource_2026.parquet/content \
      data/groundsource/groundsource_2026.parquet cd1b5de6508f7aad8e1d1d0dd4cecea6
  python scripts/groundsource_extract.py data/groundsource/groundsource_2026.parquet <whatif data dir> \
      data/product_b/groundsource_idn.json
The <whatif data dir> is the folder the notebook downloads DELUGE into (A_Spatial/basins.geoparquet and
ne_50m_admin_0_countries.geojson).
"""
import base64
import json
import os
import sys
import zlib

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely

MAX_DAYS = 7                      # a news event counts for at most this many days from its start date
BBOX = (94.0, -12.0, 142.0, 7.0)  # Indonesia, generous; only used to skip far-away events early

src, data_dir, out = sys.argv[1:4]

# The same test basins as the notebook: DELUGE basins whose point-on-surface lies inside Indonesia.
basins = pd.read_parquet(os.path.join(data_dir, "A_Spatial/basins.geoparquet"), columns=["geometry"])
geom = shapely.from_wkb(basins.geometry.values)
ne = json.load(open(os.path.join(data_dir, "ne_50m_admin_0_countries.geojson"), encoding="utf-8"))
idn_poly = next(shapely.geometry.shape(f["geometry"]) for f in ne["features"] if f["properties"]["ADM0_A3"] == "IDN")
in_idn = shapely.contains(idn_poly, shapely.point_on_surface(geom))
ids, polys = basins.index.to_numpy()[in_idn], geom[in_idn]
tree = shapely.STRtree(polys)
print(f"{len(ids)} Indonesian test basins")

rows, n_total, n_idn = [], 0, 0
pf = pq.ParquetFile(src)
for batch in pf.iter_batches(batch_size=200_000, columns=["geometry", "start_date", "end_date", "area_km2"]):
    df = batch.to_pandas()
    n_total += len(df)
    g = shapely.from_wkb(df.geometry.values)
    b = shapely.bounds(g)
    near = (b[:, 2] >= BBOX[0]) & (b[:, 0] <= BBOX[2]) & (b[:, 3] >= BBOX[1]) & (b[:, 1] <= BBOX[3])
    df, pts = df[near].reset_index(drop=True), shapely.point_on_surface(g[near])
    n_idn += int(shapely.contains(idn_poly, pts).sum())
    ev, bi = tree.query(pts, predicate="within")
    rows.append(pd.DataFrame({"basin": ids[bi], "start": pd.to_datetime(df.start_date.values[ev]),
                              "end": pd.to_datetime(df.end_date.values[ev]), "area_km2": df.area_km2.values[ev]}))
ev = pd.concat(rows, ignore_index=True)
print(f"{n_total:,} events worldwide, {n_idn:,} with their point in Indonesia, {len(ev):,} event-basin pairs in the test basins "
      "(basins include everything upstream, so one event can lie in several)")

length = (ev.end - ev.start).dt.days + 1
assert (length >= 1).all(), "event ends before it starts"
print(f"event length in days: median {length.median():.0f}, 90th percentile {length.quantile(.9):.0f}, "
      f"max {length.max()}; {(length > MAX_DAYS).mean():.1%} capped at {MAX_DAYS}")
print(f"event area in km2: median {ev.area_km2.median():.1f}, 90th percentile {ev.area_km2.quantile(.9):.0f}")
ev["days"] = length.clip(upper=MAX_DAYS)

day0, day1 = ev.start.min(), (ev.start + pd.to_timedelta(ev.days - 1, unit="D")).max()
n_days = (day1 - day0).days + 1
flood = {int(b): np.zeros(n_days, bool) for b in ids}
s0 = (ev.start - day0).dt.days.to_numpy()
for b, s, d in zip(ev.basin.to_numpy(), s0, ev.days.to_numpy()):
    flood[int(b)][s:s + d] = True

per_basin = ev.groupby("basin").size().reindex(ids, fill_value=0)
doc = {
    "source": "Groundsource: A Dataset of Flood Events from News (Mayo et al., Google, 2026)",
    "doi": "10.5281/zenodo.18647054", "url": "https://zenodo.org/records/18647054", "licence": "CC BY 4.0",
    "changes": f"Events whose point-on-surface lies in an Indonesian DELUGE test basin, each capped at {MAX_DAYS} days "
               "from its start date, reduced to one bit per basin and day (1 = at least one event under way).",
    "first_day": str(day0.date()), "n_days": n_days, "max_days": MAX_DAYS,
    "events_indonesia": n_idn, "events_in_test_basins": int(len(ev)),
    "encoding": "base64(zlib(numpy.packbits(days)))",
    "basins": {str(int(b)): base64.b64encode(zlib.compress(np.packbits(flood[int(b)]).tobytes(), 9)).decode() for b in ids},
}
with open(out, "w", encoding="utf-8") as f:
    json.dump(doc, f, separators=(",", ":"))
total = sum(int(v.sum()) for v in flood.values())
print(f"{day0.date()} to {day1.date()}: {total:,} flood basin-days of {n_days * len(ids):,} ({total / n_days / len(ids):.1%}); "
      f"{(per_basin > 0).sum()} basins have events (median {per_basin.median():.0f}, max {per_basin.max():,})")
print(f"wrote {out} ({os.path.getsize(out) / 1e3:.0f} kB)")
