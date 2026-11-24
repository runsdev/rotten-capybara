"""Assemble product A pages from product_a/template.html and data/product_a/*.

product_a/index.html                         artifact page (Leaflet script from cdnjs; viewer adds the skeleton)
product_a/indonesia-blind-spot-atlas.html    standalone offline file (full skeleton, Leaflet inlined)
Run after product_a_data.py: python3 scripts/build_product_a.py
"""
import json
import urllib.request
from pathlib import Path

LEAFLET = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min"
D, OUT = Path("data/product_a"), Path("product_a")
get = lambda url: urllib.request.urlopen(url, timeout=60).read().decode()

css, js = get(LEAFLET + ".css"), get(LEAFLET + ".js")
data = "\n".join(
    f'<script type="application/json" id="d-{name}">{json.dumps(json.loads((D / f).read_text()), separators=(",", ":")).replace("</", "<\\/")}</script>'
    for name, f in [("summary", "summary.json"), ("basins", "basins.geojson"), ("floods", "floods.geojson"), ("neighbours", "neighbours.geojson")])
page = (OUT / "template.html").read_text().replace("<!--LEAFLET_CSS-->", f"<style>{css}</style>").replace("<!--DATA-->", data)

(OUT / "index.html").write_text(page.replace("<!--LEAFLET_JS-->", f'<script src="{LEAFLET}.js"></script>'))
reset = ":root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}"
standalone = ('<!doctype html><html lang="id"><head><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><link rel="icon" href="data:,">'
              f"<style>{reset}</style></head><body>"
              + page.replace("<!--LEAFLET_JS-->", f"<script>{js}</script>") + "</body></html>")
(OUT / "indonesia-blind-spot-atlas.html").write_text(standalone)
Path("site/atlas").mkdir(parents=True, exist_ok=True)           # the same file, served by the live site at /atlas/
Path("site/atlas/index.html").write_text(standalone)
for f in ("index.html", "indonesia-blind-spot-atlas.html"):
    print(f, f"{(OUT / f).stat().st_size / 1e6:.1f} MB")
