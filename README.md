# rotten-capybara

Open-data machine learning for Indonesian river floods (SDG 6.5, 11.5, 13.1, 17.18).

| Product | What it shows | Files |
|---|---|---|
| **Indonesia Blind Spot Atlas** | How far each of Indonesia's 6,701 level-9 units sits from the open gauge data flood AI is trained on. 84% of land lies outside it at the standard cut-off, and 54% at 1.5 times that cut-off. The page is in Bahasa Indonesia | `caravan/product_a/` |
| **Indonesia Flood What-If** | A model trained on 43,545 satellite-mapped floods worldwide: set rain and soil wetness for a unit, see how flood-prone that is | `caravan/product_b/` |
| **Indonesia Flood What-If, live** | Search a place or click the map, pick a date from 1950 to nine days ahead; live weather from Open-Meteo, 230 units. Public: https://indonesia-flood-whatif.pages.dev. The version of 2026-11-22 is in Bahasa Indonesia and also shows the local 7-day rain next to the level; it appears at that address once deployed (`HANDOFF.md` has its state) | `caravan/site/` |
| **Flood What-If notebook** | Downloads the data, trains the model, and tests it on Indonesia against satellite-mapped floods and again against news-reported floods. Every test compares the model with scores that need no training: each input signal, the three signals added up, and the calendar alone. One section checks the model against well-known floods. Ends ready for input (49 cells; Colab, about 4 minutes) | `caravan/notebooks/indonesia_flood_whatif.ipynb` |
| **Flood What-If notebook, Bahasa Indonesia** | The same notebook in Indonesian: text, comments, messages, chart labels and table headings are translated, the code is identical (the build checks this) | `caravan/notebooks/indonesia_flood_whatif_id.ipynb` |
| **EDA notebook** | Exploratory data analysis of all three datasets (Colab, about 4 minutes) | `caravan/notebooks/indonesia_flood_eda.ipynb` |

To run the notebook in Google Colab, upload `caravan/notebooks/indonesia_flood_whatif_id.ipynb` (File → Upload notebook) and choose Runtime → Run all. While this repository is public, [this link](https://colab.research.google.com/github/runsdev/rotten-capybara/blob/main/caravan/notebooks/indonesia_flood_whatif_id.ipynb) opens it directly.

The `*_executed.ipynb` copies have every output filled in. The `.html` files in `product_a/` and `product_b/` open in a browser; `indonesia-*.html` are the standalone versions.

A "unit" is a HydroBASINS level-6 sub-basin joined with everything upstream of it (level 9 in the Atlas). It is not one of Indonesia's official river basins (DAS).

## What the tests show

- The model ranks Indonesian flood days well above chance: ROC AUC within units is 0.787 on satellite-mapped floods, and 0.781 and 0.765 on news-reported floods.
- Part of that is the season. A score that knows only the date reaches 0.66 to 0.76, and ranked within the same calendar month the model scores 0.67 to 0.73.
- In Indonesia the trained model does no better than its three input signals added up (0.784, 0.780 and 0.765). Worldwide it does (0.815 against 0.747).
- It is at its best when rain is widespread and lasts for days, and weak for local storms inside a large unit.
- A test on a 28 km grid: scoring the cell a flood was reported in, instead of its whole unit, does not rank floods better (0.789 and 0.753 against 0.795 and 0.757), and a model trained on Indonesia's own news floods gains 0.012 and 0.005.

The details, with intervals, are in `caravan/PLAN.md`.

## Repository layout

- `caravan/PLAN.md`: what was built, every verified number, and the commands that rebuild each product
- `caravan/FAQ.md`: short answers, in Bahasa Indonesia, to the questions a reader is most likely to ask
- `slides/`: the presentation in Bahasa Indonesia (`indonesia-flood-whatif.pptx`, with a PDF preview) and the script that builds it
- `HANDOFF.md`: current status and what is still open
- `caravan/scripts/`: download, audit, scoring and page-build scripts. The local test is `cell_events.py`, `cell_history.py`, `cell_experiment.py` and `build_cells.py`; `site_summary.py` copies the test results into the site's data
- `caravan/outputs/`: data-quality audit outputs (scorecard, findings, skill script runs)
- `caravan/data/product_a/`, `caravan/data/product_b/`: the small derived data the pages and notebooks are built from, including `known_floods.json` (well-known floods with their sources) and `cell_test.json` (the local test's key numbers)
- `reports/`, `research_notes/`: the background research behind the choice of problem. `research_notes/judge_review_sources.md` has the sources for flood dates, the datasets, the river-basin terms and rainfall data
- `data-analytics-skills/`: the analytics skills library used for the audits (git submodule)

Clone with `git clone --recurse-submodules` to get the skills library.

## Data

Raw data is not stored here. The notebooks and scripts download it:

| Dataset | Licence |
|---|---|
| Caravan v1.6 | CC BY 4.0 (LamaH part CC BY-SA 4.0, CAMELS-GB part OGL v3) |
| GRDC-Caravan v0.6 | CC BY 4.0, with per-country terms listed in the dataset |
| DELUGE | CC BY 4.0; its source flood maps remain under their providers' terms |
| Groundsource (Mayo et al., Google, 2026; [Zenodo 18647054](https://zenodo.org/records/18647054)) | CC BY 4.0. A changed extract is stored in `caravan/data/product_b/groundsource_idn.json` and embedded in the What-If notebook: one bit per test unit and day, set when a news-reported flood was under way. The local test uses each event's point and dates; that table is not stored here |
| GEOGLOWS v2 river discharge (used only in the discharge experiment; nothing is redistributed) | CC BY 4.0; its river network (TDX-Hydro) is CC BY-SA 4.0 |
| HydroATLAS BasinATLAS v1.0 | CC BY 4.0 |
| WorldPop 2020 | CC BY 4.0 |
| Open-Meteo (live weather and its public archive of ERA5, ERA5-Land, ECMWF IFS) | CC BY 4.0; free API for non-commercial use. The local test reads ERA5 hourly precipitation from the public archive. Two things derived from it are stored: quantiles of 7-day rain per 0.25° cell in `caravan/site/data/cells.json`, and the local rain figures in `caravan/data/product_b/known_floods.json` |
| Natural Earth | Public domain |

Derived data from the GRDC-Caravan sources for Brazil, the Czech Republic, Belgium, South Africa, Namibia and Liberia should not be redistributed.
