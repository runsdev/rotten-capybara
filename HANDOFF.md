# Project status and handoff

Read this first, then `caravan/PLAN.md`, which has every verified number and the rebuild commands.

## Project
Competition entry: open-data ML for Indonesian river floods (SDG 6.5, 11.5, 13.1, 17.18). Use open data only, with no data requests.
- **Atlas** (`caravan/product_a/`): 84% of Indonesia's land lies outside open flood-AI gauge coverage at the standard cut-off. The figure falls to 54% at 1.5 times the cut-off, and the page now says so.
- **Flood What-If** (`caravan/product_b/`, `caravan/notebooks/indonesia_flood_whatif.ipynb`):
  - Model: HistGradientBoosting with monotonic constraints, trained on DELUGE flood days outside Indonesia. Non-flood examples are drawn from the same unit.
  - Test 1: within-unit ROC AUC 0.787 (0.739–0.831) on 416 satellite-mapped Indonesian flood days.
  - Test 2: 0.781 (2002–2016) and 0.765 (2017–2026) on 58,411 news-reported flood days (Groundsource).
  - The version for the judges is `caravan/notebooks/indonesia_flood_whatif_id.ipynb` (Bahasa Indonesia, same code).
- **How to read those numbers** (all of this is now in the notebook):
  - Part of the skill is the season. The calendar alone scores 0.757 on test 1, and the model is not clearly better there (+0.030, −0.020 to +0.081). On test 2 it clearly is (+0.125 and +0.101).
  - In Indonesia the trained model ties its three input signals added up with no training (0.784, 0.780 and 0.765). Worldwide it is ahead (0.815 against 0.747).
  - 46% of the mapped flood days fall on days the tool calls Typical.
  - Strong for widespread rain over several days (South Kalimantan 2021, Cyclone Senyar 2025: Very high). Weak for local storms in a large unit (Jakarta, February 2007: Typical).
- **Live site:** https://indonesia-flood-whatif.pages.dev (`caravan/site/`, Open-Meteo weather, 230 units). Deploy with `npx wrangler@3.114.17` (Node 18). The public site is still the English version of 2026-11-14; the Indonesian redesign of 2026-11-25 is local only.
- **Branches:** `indonesian-notebook` was merged into `main` (PR #4), and `judge-fixes` twice: the work of 2026-11-22 (PR #5) and of 2026-11-25 (PR #6). `main` has everything.

## Competition requirements (settled with the user, 2026-11-15)
- **Deadline:** 28 November 2026.
- **Language:** Bahasa Indonesia for everything the judges read (notebook text, site, slides).
- **Deliverables:** the notebook, slides or a video, and links to the live demo and this repository.
- No rules page or brief was supplied; these three answers are all there is.

## Done on 2026-11-25 (merged into `main` through PR #6; not deployed)
0. **Merge with `main`'s accessibility and copy pass** (commit `db5a20f`, 2026-11-24, which changed the same two site files). The redesign keeps all of it: WCAG AA colours for grey text, control borders and chart bars; loading and error states for the data files and for place search; Escape and click-away close the search list; `<label for>` on the sliders; 44 px touch targets; map animation off under reduced motion; no IBM Plex Mono (axis ticks use the system monospace); sentence-case kickers; year ranges written out ("2002 sampai 2016"); the rewritten notes and footer. New text on the site follows the same style. Re-checked in headless Chrome with no console messages.
1. **README in Bahasa Indonesia.** `README.md` was rewritten for the judges: the team (names, universities, NIM, e-mail, as the user gave them), a table that answers each of the 11 competition rules ("Pengembangan Solusi") with a link to its section, the ML solution, the SDGs, every dataset with source and licence, the four stages (data collection, preprocessing, model, evaluation), what each percentage means, how to run, libraries, what is submitted, originality and attribution, limits and layout. The originality sentence ("belum pernah diikutsertakan pada kompetisi lain") was written on the team's behalf: the user should confirm it is true.
2. **What each percentage means.** New `caravan/scripts/level_bands.py` and `caravan/data/product_b/level_bands.json`. Below 70% floods were 0.38 to 0.65 times as frequent as on an average day of the unit, in all three tests; at 99% and up, 3.2 to 6.3 times. The table is in `caravan/PLAN.md` (Live Site, "Changes of 2026-11-25") and in README section 5.
3. **Site redesign** (`caravan/site/`, with Motion for animation): cleaner and more interactive, with flood shortcuts, a gauge, the scale section, a team section (names and universities only; NIM and e-mail are only in the README). Checked in headless Chrome; **not deployed**. Details in `caravan/PLAN.md`.

## Done on 2026-11-22
1. **Judge-style review.** The repository was read as a judge would read it and the notebook's cells were re-run with extra checks. `caravan/PLAN.md`, "Judge-Style Review and Fixes", lists each finding and what was done.
2. **Notebook, both languages** (`scripts/build_notebook.py`, `scripts/notebook_id.py`; 49 cells in English, 48 in Indonesian):
   - Two no-training scores beside the model in every test: the three signals added up, and the calendar alone. A "same calendar month" column.
   - Section 5's intervals and paired differences now weight flood days, like its means. The old figures (+0.035, +0.020, +0.007; CI 0.731–0.823) weighted the 38 dates equally.
   - Says what a unit is and what a flood date is, how good the news labels are, and that the windows were chosen with the test region in view.
   - New Section 7: 21 well-known floods with the model's level and the local rain, and the result of the 28 km test.
   - In Bahasa Indonesia the units are "unit hidrologi", not DAS.
   - **Executed copies regenerated** from empty data folders with the comparison models on: no errors; the whole run took 4.3 minutes (Indonesian) and 2.4 minutes (English), most of it the 533 MB download. With the data already on disk and the process pinned to 2 cores, the Indonesian notebook takes 101 seconds. Every decimal number in the outputs of the shared code cells is the same in both languages (309 numbers in 10 cells, counted on the run before the last text edits; the code did not change after it).
   - `data/product_b/whatif_meta.json` was updated with the new results. The model is unchanged: the models both runs saved give the same predictions as the committed `whatif_model.joblib` (largest difference 0.0 on 20,000 random inputs), which was left as it is.
   - The numbers typed into the new markdown cells were compared with the outputs by hand.
3. **Local test on a 28 km grid** (`scripts/cell_events.py`, `cell_history.py`, `cell_experiment.py`, `build_cells.py`). Scoring the cell a flood was reported in does not beat scoring its unit (0.789 and 0.753 against 0.795 and 0.757). A model trained on Indonesian news floods gains 0.012 and 0.005. Neither met the bar fixed beforehand, so the What-If levels still use the unit's score.
4. **Atlas page** (`product_a/`): in Bahasa Indonesia, with a cut-off sensitivity table, a plain reading of the control, and the statement that distance is not shown to mean worse predictions.
5. **What-If page** (`product_b/`): rebuilt. Its companion link now points to `https://indonesia-flood-whatif.pages.dev/atlas/`, which works only after the site is deployed with `site/atlas/`.
6. **Site** (`caravan/site/`):
   - Built: `site/data/cells.json` (7-day rain quantiles for 3,082 cells), the refreshed test summary in `site/data/basins.json` (`scripts/site_summary.py`), and a copy of the Atlas page in `site/atlas/`.
   - Page: text in Bahasa Indonesia, the news test in the notes, a "Biasa is not all-clear" sentence, a local-rain line for the 28 km cell at the chosen point, the smallest unit where units overlap, a footer link to the Atlas. Checked in headless Chrome against the live Open-Meteo API: Jakarta on 2 February 2007 gives Biasa (41%) with local rain of 121 mm above 98% of the cell's days; South Kalimantan on 14 January 2021 gives Sangat tinggi (99.7%). **Not deployed.**
7. **Research notes:** `research_notes/judge_review_sources.md` has sourced dates for the well-known floods, what DELUGE's and Groundsource's dates and labels mean, the legal terms DAS and wilayah sungai, other flood services in Indonesia, and how to get better rainfall data.
8. **Documents:** this file, `README.md` and `caravan/PLAN.md` were rewritten. `PLAN.md` is no longer a draft; the original Caravan/LSTM plan, which was not carried out, is at its end. `caravan/FAQ.md` (Bahasa Indonesia) answers the questions a judge is most likely to ask, with the numbers.

9. **Sanity check at the end of the day** (one-off scripts, not kept):
   - Rebuilt from source with no change in the output: both notebooks (cell text), `site/data/basins.json`, `site/data/cells.json`, `known_floods.json`, and the pages in `product_a/`, `product_b/` and `site/atlas/`.
   - Re-ran `cell_experiment.py --train` (writes the same `cell_test.json`, byte for byte) and `geoglows_experiment.py` (scores reproduce; three satellite differences in `PLAN.md` were updated to the flood-day weighting). `short_rain_experiment.py` had been re-run earlier.
   - Every three-decimal figure in the notebook text, `FAQ.md`, `README.md`, the slides and the site was found in the notebook outputs or the result files. The two executed notebooks hold the same 309 numbers.
   - The site in headless Chrome, 24 checks: search box, past and future dates, the 1950 limit, "Hari ini", the three sliders, a point in the sea, phone width, the Atlas page and the link to it. The only error logged is a missing `favicon.ico`.
   - All 37 links in the notebook, FAQ, site, slides and flood list were requested. One was dead (the BMKG analysis PDF for Semarang 2021) and was replaced with BMKG's press release. Two more (press.un.org for Bukit Lawang 2003, kabar24.bisnis.com for Manado 2014) answer automated requests with a bot check, so they could not be confirmed here; open them once by hand. The repository link answers 404 until the repository is public.
   - The slide file is a valid archive: 18 slides, 18 notes, every part parses, no link inside it is broken. It still has not been opened in PowerPoint (not installed on this machine).
   - No personal name, e-mail address, key or local path in any changed or new file.
   - Fixed on the way: the notebook, `FAQ.md` and `PLAN.md` now say that the well-known-floods table takes the best of seven days for local rain too, and that the live site scores one date (so Jakarta on 2 February 2007 shows 41% and 98% there, 64% and 99% in the table).

Earlier work (2026-11-13 to 2026-11-16) is recorded in `caravan/PLAN.md`: the Atlas, the model and first test, the news test set, the GEOGLOWS discharge experiment, the Bahasa Indonesia notebook, and the short-window rain experiment. `PLAN.md` also explains why an older handoff gave Very high precision as 11.5% and 56%.

## Pending

**Only the owner can do these:**
1. **Make the GitHub repository public.** It was private on 2026-11-22, and the judges need a link they can open.
2. **Deploy the site.** Wrangler is not logged in on this machine. From `caravan/`: `npx wrangler@3.114.17 login` (opens a browser), then `npx wrangler@3.114.17 pages deploy site --project-name indonesia-flood-whatif`. The deploy must include `site/atlas/` and `site/data/cells.json`.
3. **Decide whether to add a statement on AI assistance.** No competition rule on this is known. Nothing about it was added to the README.
4. **Have an Indonesian speaker read** the notebook text, the Atlas page, the site and the new README. Nobody has yet.

**Still to build or check:**
6. **Slides: a first deck exists, not yet opened in PowerPoint.** `slides/indonesia-flood-whatif.pptx` (Bahasa Indonesia, 14 slides plus 4 backup, speaker notes on each; rebuild with `npm install && node build.js` in `slides/`). Its layout was checked on an HTML copy drawn from the same coordinates, and the PDF beside it is a print of that copy, so open the .pptx once and check the line breaks. Fill in `[Nama tim]` and `[Nama lomba]` on slide 1. The site screenshots on slide 12 come from the local copy of the site.
7. **A run inside real Colab.** All runs were in a Colab-like local environment.
8. **Two things still in English:** the EDA notebook, and the older What-If page in `caravan/product_b/` (the live site replaces it). Translate them only if the judges will read them. Neither was touched on 2026-11-22 beyond rebuilding the page with the new numbers.
9. **A better rain input.** This is the one idea not yet tested: ERA5 misses heavy tropical rain, and CHIRPS v3, IMERG and GSMaP are the candidates.

## This machine (Windows 11, `E:\Claude\GitHub\rotten-capybara`)
- Python 3.12.10 from winget; the virtual environment is `caravan\.venv` (pandas 2.2.2, numpy 2.0.2, scikit-learn 1.6.1, plus pyarrow, shapely, numcodecs, nbformat, nbconvert). `omfiles` and `s3fs` were added on 2026-11-22 for the local test. Run it as `caravan\.venv\Scripts\python.exe` with `PYTHONUTF8=1`.
- `git` is not on PATH; use `C:\Program Files\Git\cmd\git.exe`. The git identity is set for this repository only (GitHub account Julminus, with its GitHub no-reply address); pushes go through the GitHub CLI login.
- Node.js v24.20.0 is installed (winget). `node tests/whatif.test.mjs` passes, 8 checks, on 2026-11-22. `npx wrangler@3.114.17 whoami` says not authenticated.
- Downloaded data, all git-ignored under `caravan/data/`:
  - `whatif/`: the notebook's DELUGE files, 681 MB.
  - `groundsource/`: 667 MB.
  - `geoglows/`: tables and fetched discharge.
  - `cells/`: the cell rain for the local test (`rain.npy`, about 125 MB, plus the per-file pieces it was assembled from and the news events as points).
- When feeding Python to Git Bash through a heredoc, backslashes are eaten. Edit files that contain backslashes with an editor or a script file instead.

## Notes
- Earth Engine is not used (no subscription). The key file was deleted; never commit keys.
- Raw data is not in git; the notebooks download it.
