"""Build the data files for the live Flood What-If site (site/), deployed to Cloudflare Pages.

v1 covers the 123 Indonesian level-6 catchments the model was tested on (DELUGE basins); the other 108 are
drawn as not yet available. Inputs: data/product_b/{whatif_meta.json, whatif_model.json, l6_catchments.json},
DELUGE basin outlines, BasinATLAS level-6 outlines.
Writes site/data/basins.json, site/data/basins.geojson, site/data/model.json.
Run with the project venv: .venv/bin/python scripts/build_site.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio
import shapely

from points import sample_points

OUT = Path("site/data")
OUT.mkdir(parents=True, exist_ok=True)
meta = json.load(open("data/product_b/whatif_meta.json"))
cat = json.load(open("data/product_b/l6_catchments.json"))
dl = pd.read_parquet("data/deluge/A_Spatial/basins.geoparquet", columns=["geometry"])


basins, features = [], []
for b in meta["basins"]:
    g = shapely.from_wkb(dl.loc[b["id"], "geometry"])
    basins.append({k: b[k] for k in ("id", "city", "island", "province", "q7", "q30", "s_lo", "s_hi", "stat", "record",
                                      "r7_med", "r30_med", "r7_max", "r30_max", "floods")} | {"points": sample_points(g)})
    s = shapely.set_precision(shapely.simplify(g, 0.01), 0.001, mode="pointwise")
    features.append({"type": "Feature", "properties": {"id": b["id"], "ok": 1}, "geometry": json.loads(shapely.to_geojson(s))})

# the other Indonesian catchments, shown greyed out until their weather history is computed (Earth Engine)
ready = {b["id"] for b in meta["basins"]}
_, t = pyogrio.read_arrow("data/hydroatlas/BasinATLAS_v10_shp/BasinATLAS_v10_lev06.shp", bbox=(90, -15, 150, 10), columns=["HYBAS_ID"])
l6 = t.to_pandas()
geom = dict(zip(l6.HYBAS_ID, shapely.from_wkb(l6[next(c for c in l6.columns if "geom" in c.lower())].values)))
for tid, mem in cat["members"].items():
    if int(tid) in ready:
        continue
    g = shapely.union_all([geom[m] for m in mem])
    s = shapely.set_precision(shapely.simplify(g, 0.01), 0.001, mode="pointwise")
    features.append({"type": "Feature", "properties": {"id": int(tid), "ok": 0}, "geometry": json.loads(shapely.to_geojson(s))})

site_meta = {"record_quantiles": meta["record_quantiles"], "levels": meta["levels"], "reach": meta["reach"],
             "results": meta["results"], "paired": meta.get("paired", {}), "n_train_floods": meta["n_train_floods"],
             "record_years": meta["dates"], "agreement": {"era5": 0.85, "ifs": 0.82}, "basins": basins}   # then: scripts/site_summary.py
json.dump(site_meta, open(OUT / "basins.json", "w"), separators=(",", ":"))
json.dump({"type": "FeatureCollection", "features": features}, open(OUT / "basins.geojson", "w"), separators=(",", ":"))
Path(OUT / "model.json").write_text(Path("data/product_b/whatif_model.json").read_text())
n_pts = [len(b["points"]) for b in basins]
print(f"{len(basins)} live basins (sample points {min(n_pts)}-{max(n_pts)}, median {int(np.median(n_pts))}), "
      f"{len(features) - len(basins)} greyed out")
for f in ("basins.json", "basins.geojson", "model.json"):
    print(f, f"{(OUT / f).stat().st_size / 1e3:.0f} kB")
