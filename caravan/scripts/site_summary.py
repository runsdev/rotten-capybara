"""Refresh the test summary the live site shows, without rebuilding its basin records.

Copies the notebook's results (data/product_b/whatif_meta.json), the local test's key numbers
(data/product_b/cell_test.json), the percentage bands (data/product_b/level_bands.json) and the places of the
well-known floods (data/product_b/known_floods.json) into the top level of site/data/basins.json. The basins themselves are left alone:
their records come from scripts/basin_history.py and do not change unless the model does.
Run from caravan/ after the English notebook wrote a new whatif_meta.json:  python scripts/site_summary.py
"""
import json

KEYS = ("results", "reach", "paired", "n_train_floods", "typical_share", "news", "known_floods")
meta = json.load(open("data/product_b/whatif_meta.json", encoding="utf-8"))
cell = json.load(open("data/product_b/cell_test.json", encoding="utf-8"))["scale"]
site = json.load(open("site/data/basins.json", encoding="utf-8"))
site |= {k: meta[k] for k in KEYS}
site["local_test"] = {p: {"unit": v["unit: the notebook's model"]["auc"], "cell": v["cell: rain 7 + 30 days"]["auc"],
                          "both": v["cell rain 7 + 30 days + unit's three signals"]["auc"]} for p, v in cell.items() if p != "reference"}
# what each percentage band means (scripts/level_bands.py), and where each well-known flood was, for the site's shortcuts
site["bands"] = json.load(open("data/product_b/level_bands.json", encoding="utf-8"))
place = {f["name"]: f for f in json.load(open("data/product_b/known_floods.json", encoding="utf-8"))["floods"]}
for k in site["known_floods"]:
    k |= {x: place[k["flood"]][x] for x in ("nama", "lat", "lon")}
json.dump(site, open("site/data/basins.json", "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
print("site/data/basins.json:", ", ".join(f"{k} ({len(site[k]) if hasattr(site[k], '__len__') else site[k]})" for k in KEYS + ("local_test", "bands")))
