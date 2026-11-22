"""Assemble the Flood What-If page from product_b/template.html.

Inputs: data/product_b/whatif_meta.json (notebook output), data/product_b/whatif_model.json (export_whatif_model.py),
and the Indonesian level-6 basin outlines (data/tables/indonesia_basins_lev06.parquet) for the locator map.
Writes product_b/index.html (artifact page) and product_b/indonesia-flood-whatif.html (standalone file).
"""
import json
from pathlib import Path

import pandas as pd
import shapely

D, OUT = Path("data/product_b"), Path("product_b")
meta = json.load(open(D / "whatif_meta.json"))
model = json.load(open(D / "whatif_model.json"))
ids = {b["id"] for b in meta["basins"]}

L6 = Path("data/tables/indonesia_basins_lev06.parquet")


def svg_path(g):
    """Equirectangular projection into a 470 x 180 viewBox (lon 94.5-141.5, lat 6.5 to -11.5)."""
    g = shapely.simplify(g, 0.02)
    out = []
    for poly in getattr(g, "geoms", [g]):
        for ring in [poly.exterior] + list(poly.interiors):
            xy = [f"{(x - 94.5) * 10:.1f} {(6.5 - y) * 10:.1f}" for x, y in ring.coords]
            if len(xy) > 3:
                out.append("M" + "L".join(xy) + "Z")
    return "".join(out)


if L6.exists():
    l6 = pd.read_parquet(L6, columns=["HYBAS_ID", "geometry"])
    geo = {"bg": [], "fb": []}
    for hid, wkb in zip(l6.HYBAS_ID, l6.geometry):
        d = svg_path(shapely.from_wkb(wkb))
        if int(hid) in ids:
            geo["fb"].append([int(hid), d])
        else:
            geo["bg"].append(d)
else:   # the outlines never change: without the 130 GB data folder, reuse the locator map of the page already built
    old = (OUT / "index.html").read_text()
    geo = json.loads(old.split('<script type="application/json" id="d-geo">')[1].split("</script>")[0].replace("<\\/", "</"))
missing = ids - {i for i, _ in geo["fb"]}
print(f"locator: {len(geo['fb'])} flood basins, {len(geo['bg'])} other units; basins without an outline: {len(missing)}")

blob = lambda name, obj: f'<script type="application/json" id="d-{name}">{json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")}</script>'
page = (OUT / "template.html").read_text().replace(
    "<!--DATA-->", "\n".join([blob("meta", meta), blob("model", model), blob("geo", geo)]))
(OUT / "index.html").write_text(page)
reset = ":root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}"
(OUT / "indonesia-flood-whatif.html").write_text(
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
    f"<style>{reset}</style></head><body>{page}</body></html>")
for f in ("index.html", "indonesia-flood-whatif.html"):
    print(f, f"{(OUT / f).stat().st_size / 1e6:.1f} MB")
