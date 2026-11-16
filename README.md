# rotten-capybara

Open-data machine learning for Indonesian river floods (SDG 6.5, 11.5, 13.1, 17.18).

| Product | What it shows | Files |
|---|---|---|
| **Indonesia Blind Spot Atlas** | How far each of Indonesia's 6,701 river basins sits from the open gauge data flood AI is trained on: 84% of land lies outside it | `caravan/product_a/` |
| **Indonesia Flood What-If** | A model trained on 43,545 satellite-mapped floods worldwide: set rain and soil wetness for a basin, see how flood-prone that is | `caravan/product_b/` |
| **Indonesia Flood What-If, live** | Search a place or click the map, pick a date from 1950 to nine days ahead; live weather from Open-Meteo, 230 river basins. Public: https://indonesia-flood-whatif.pages.dev | `caravan/site/` |
| **Flood What-If notebook** | Downloads the data, trains the model (training curve, cross-validation on unseen basins), tests it on Indonesia against satellite-mapped floods (ROC, hits and misses per alert level) and again against news-reported floods, ends ready for input (Colab, about 4 minutes) | `caravan/notebooks/indonesia_flood_whatif.ipynb` |
| **Flood What-If notebook, Bahasa Indonesia** | The same notebook in Indonesian: text, comments, messages, chart labels and table headings are translated, the code is identical (the build checks this) | `caravan/notebooks/indonesia_flood_whatif_id.ipynb` |
| **EDA notebook** | Exploratory data analysis of all three datasets (Colab, about 4 minutes) | `caravan/notebooks/indonesia_flood_eda.ipynb` |

The `*_executed.ipynb` copies have every output filled in. The `.html` files in `product_a/` and `product_b/` open in a browser; `indonesia-*.html` are the standalone versions.

## Repository layout

- `caravan/PLAN.md`: the analysis plan, every verified number, and the commands that rebuild each product
- `caravan/scripts/`: download, audit, scoring and page-build scripts
- `caravan/outputs/`: data-quality audit outputs (scorecard, findings, skill script runs)
- `caravan/data/product_a/`, `caravan/data/product_b/`: the small derived data the pages are built from
- `reports/`, `research_notes/`: the background research behind the choice of problem
- `data-analytics-skills/`: the analytics skills library used for the audits (git submodule)

Clone with `git clone --recurse-submodules` to get the skills library.

## Data

Raw data is not stored here. The notebooks and scripts download it:

| Dataset | Licence |
|---|---|
| Caravan v1.6 | CC BY 4.0 (LamaH part CC BY-SA 4.0, CAMELS-GB part OGL v3) |
| GRDC-Caravan v0.6 | CC BY 4.0, with per-country terms listed in the dataset |
| DELUGE | CC BY 4.0; its source flood maps remain under their providers' terms |
| Groundsource (Mayo et al., Google, 2026; [Zenodo 18647054](https://zenodo.org/records/18647054)) | CC BY 4.0. A changed extract is stored in `caravan/data/product_b/groundsource_idn.json` and embedded in the What-If notebook: one bit per test basin and day, set when a news-reported flood was under way |
| GEOGLOWS v2 river discharge (used only in the discharge experiment; nothing is redistributed) | CC BY 4.0; its river network (TDX-Hydro) is CC BY-SA 4.0 |
| HydroATLAS BasinATLAS v1.0 | CC BY 4.0 |
| WorldPop 2020 | CC BY 4.0 |
| Open-Meteo (live weather and its public archive of ERA5, ERA5-Land, ECMWF IFS) | CC BY 4.0; free API for non-commercial use |
| Natural Earth | Public domain |

Derived data from the GRDC-Caravan sources for Brazil, the Czech Republic, Belgium, South Africa, Namibia and Liberia should not be redistributed.
