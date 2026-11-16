# Session handoff (for Claude Code on another machine)

Read this first, then `caravan/PLAN.md`, which has every verified number and the rebuild commands.

## Project
Competition entry: open-data ML for Indonesian river floods (SDG 6.5, 11.5, 13.1, 17.18). Use open data only, with no data requests.
- **Atlas** (`caravan/product_a/`): 84% of Indonesia's land lies outside open flood-AI gauge coverage.
- **Flood What-If** (`caravan/product_b/`, `caravan/notebooks/indonesia_flood_whatif.ipynb`):
  - Model: HistGradientBoosting with monotonic constraints, trained on DELUGE flood days outside Indonesia. Non-flood examples are drawn from the same basin.
  - Test 1: within-basin ROC AUC 0.787 on 416 satellite-mapped Indonesian flood days.
  - Test 2: 0.781 (2002–2016) and 0.765 (2017–2026) on 58,411 news-reported flood days (Groundsource).
  - The version for the judges is `caravan/notebooks/indonesia_flood_whatif_id.ipynb` (Bahasa Indonesia, same code).
- **Live site:** https://indonesia-flood-whatif.pages.dev (`caravan/site/`, Open-Meteo weather, 230 basins). Deploy with `npx wrangler@3.114.17` (Node 18).
- **Branches:** `live-site` was merged into `main` (PR #3, commit c6146d8). The work of 2026-11-15 and 2026-11-16 below is on the branch `indonesian-notebook`, pushed on 2026-11-16. Check whether it has been merged into `main` before starting; if not, work on that branch.

## Competition requirements (settled with the user, 2026-11-15)
- **Deadline:** 28 November 2026.
- **Language:** Bahasa Indonesia for everything the judges read (notebook text, site, slides).
- **Deliverables:** the notebook, slides or a video, and links to the live demo and this repository.
- No rules page or brief was supplied; these three answers are all there is.

## Done on 2026-11-15
1. **Groundsource second test set.** Section 6 of the notebook, fed by `caravan/data/product_b/groundsource_idn.json` (39 kB, attribution inside), which `scripts/build_notebook.py` embeds. Built by `scripts/groundsource_extract.py`.
2. **Precision ceiling.** A "precision of a perfect model" column in the notebook's alert-level tables.
3. **GEOGLOWS discharge experiment.** `scripts/geoglows_discharge.py` and `scripts/geoglows_experiment.py`. Result: a small gain worldwide (cross-validated ROC AUC 0.795 to 0.806) and none in Indonesia, so discharge was not added.
4. `indonesia_flood_whatif_executed.ipynb` is a fresh clean run with the new section. The model is unchanged: its predictions are identical to the committed model's, and `whatif_meta.json` matches the committed one except for 63 record quantiles that differ in the last floating-point digit.

## Done on 2026-11-16
- **Notebook in Bahasa Indonesia:** `caravan/notebooks/indonesia_flood_whatif_id.ipynb` and its executed copy. The English notebook is kept.
- The Indonesian text is in `caravan/scripts/notebook_id.py`; build with `scripts/build_notebook.py data/product_b/idn_labels.json --id`. The build refuses to run if the Indonesian code differs from the English or if an English cell changed after it was translated, so **edit both files together**.
- The terms used (DAS, tingkat kerawanan, Sangat tinggi / Tinggi / Agak tinggi / Biasa, and the rest) are listed in `caravan/PLAN.md` under "Bahasa Indonesia Version of the Notebook". Use the same ones on the site and the slides.
- The English notebook now has 42 cells: its last cell was split so the Indonesian version can save the model without writing `whatif_meta.json`.
- Checked: both notebooks ran clean from empty folders, and every number in their outputs is the same. No Indonesian speaker has read the translation yet.
- **Model improvement experiment** (`caravan/scripts/short_rain_experiment.py`): 1-day rain, 3-day rain, the wettest day of the last 7, and up to 1,000 boosting rounds. Best variant: +0.003 ROC AUC in worldwide cross-validation, +0.001 on the Indonesian news test. **The model is not changed.** Untested ideas that remain: training on Groundsource news floods, and a finer rainfall source than ERA5-Land. Details in `caravan/PLAN.md`.

**Changed from the previous handoff:** it gave Very high precision on the news record as 11.5% and 56%. Those reproduce, but they come from a looser flagging rule. Flagging each basin's top 1% of all days gives 7.9% and 39%. `PLAN.md` explains the difference.

## Pending
1. **Translate the rest into Bahasa Indonesia:** the site, and the EDA notebook if the judges will read it. The What-If notebook is done. The level names ("Very high", "High", "Elevated", "Typical") and method names are keys in `whatif_meta.json`, which the site and the product page read, so translate the display text and leave those keys alone. Ask an Indonesian speaker to read the notebook text.
2. **Slides or a video:** nothing exists yet.
3. **Site:** it does not mention the news test yet. Redeploying needs Node and the user's Cloudflare login.
4. **Repository visibility:** the GitHub repo is private. The judges need a link they can open.
5. Not run inside Colab itself yet; all runs were in a Colab-like local environment.

## This machine (Windows 11, `E:\Claude\GitHub\rotten-capybara`)
- Python 3.12.10 from winget; the virtual environment is `caravan\.venv` (pandas 2.2.2, numpy 2.0.2, scikit-learn 1.6.1, plus pyarrow, shapely, numcodecs, nbformat, nbconvert). Run it as `caravan\.venv\Scripts\python.exe` with `PYTHONUTF8=1`.
- `git` is not on PATH; use `C:\Program Files\Git\cmd\git.exe`. The git identity is set for this repository only (GitHub account Julminus, with its GitHub no-reply address); pushes go through the GitHub CLI login.
- Node.js is not installed.
- Downloaded data, all git-ignored under `caravan/data/`: `whatif/` (the notebook's DELUGE files, 681 MB), `groundsource/` (667 MB), `geoglows/` (tables and fetched discharge).

## Notes
- Earth Engine is not used (no subscription). The key file was deleted; never commit keys.
- Raw data is not in git; the notebooks download it.
