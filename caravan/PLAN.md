# Project Plan and Record

**Project:** open-data machine learning for Indonesian river floods (SDG 13.1 / 11.5 / 6.5 / 17.18)
**Status:** built and tested. Last updated 2026-11-22. This file records what was built, every verified number, and the commands that rebuild each product.
**Competition deadline:** 2026-11-28 (confirmed by the user on 2026-11-15)
**Competition deliverables:** the Flood What-If notebook, slides or a video, and links to the live site and the repository, all in Bahasa Indonesia

**What was delivered:**
- **Indonesia Blind Spot Atlas** (`product_a/`): how far each of Indonesia's 6,701 level-9 units sits from the open gauge data.
- **Indonesia Flood What-If notebook**, in English and in Bahasa Indonesia (`notebooks/indonesia_flood_whatif.ipynb` and `indonesia_flood_whatif_id.ipynb`): trains a model on satellite-mapped floods outside Indonesia and tests it on Indonesia.
- **Live site** (`site/`, https://indonesia-flood-whatif.pages.dev): the same model on live weather for 230 units.

**What the tests show:**
- The model ranks Indonesian flood days well above chance: ROC AUC within units is 0.787 on satellite-mapped floods, and 0.781 and 0.765 on news-reported floods.
- Part of that is the season. A score that knows only the date reaches 0.66 to 0.76, and ranked within the same calendar month the model scores 0.67 to 0.73.
- In Indonesia the trained model does no better than its three input signals added up (0.784, 0.780 and 0.765). Worldwide it does (0.815 against 0.747).
- It is at its best when rain is widespread and lasts for days, and weak for local storms inside a large unit.

**The original plan was not carried out.** This file began on 2026-11-13 as the plan for a different study: train an LSTM on Caravan and measure what new gauge coverage adds. Only its data download and audit were done. That plan is kept at the end, under "Original Plan (2026-11-13): Not Carried Out".

---

## Judge-Style Review and Fixes (2026-11-22)

**What it was:** the repository was read the way a competition judge would read it, and the notebook's own cells were re-run with extra checks. The table lists each finding and what was done about it.

| Finding | What was done | Section |
|---|---|---|
| In Indonesia the trained model ties its three input signals added up (0.784, 0.780 and 0.765 against 0.787, 0.781 and 0.765) | Reported plainly: the sum is now a row in every results table. A model trained on Indonesian news floods was also tried; it gained 0.012 and 0.005 and was not adopted | Product B; Second Test Set; Local Test |
| No seasonal baseline | A "calendar only" score and a "same calendar month" column were added to both tests | Product B; Second Test Set |
| The demo misses well-known local floods (Jakarta, February 2007: Typical) | The notebook's new Section 7 lists 21 well-known floods with the model's level and the local rain. The site shows local rain next to the level | Local Test; Live Site |
| The units are not DAS | The notebook now defines them and gives their sizes. In Bahasa Indonesia they are called "unit hidrologi". The unit score was tested against a 28 km grid | Product B; Bahasa Indonesia Version; Local Test |
| Satellite labels: the unit that holds Jakarta has two flood dates and none of the city's big floods; 43 units share one date | The notebook now says what a date is (the day the Dartmouth Flood Observatory says an event began) and that one event can cover several provinces | Product B |
| News labels are noisy and, in city units, on most days | The notebook now gives Groundsource's own accuracy check (60% right in place and date, 82% usable) and the 72% of days flagged in the unit that holds Jakarta | Second Test Set |
| Section 5 mixed two estimands: means weighted flood days, intervals weighted dates | Intervals and paired differences now weight flood days, like the means | Product B |
| The 7-day and 30-day windows were chosen with the test region in view | Disclosed in the notebook, with the check that used training basins only (0.003) | Product B |
| The top-1% comparison named only soil moisture | Corrected: the model, 30-day rain and the sum each catch 6.0%; soil moisture 2.4% | Product B |
| Atlas: the 84% depends on the cut-off, and the control weakens it | A sensitivity table and a plain reading of the control were added to the page | Indonesia Grounding |
| Atlas and What-If pull apart: Indonesia is far from the training data, yet a model trained outside the tropics does as well | The Atlas page now says distance in attributes is not shown to mean worse predictions | Indonesia Grounding |
| Forecasts up to 9 days ahead were never tested | Still untested. The site's notes say so | Live Site |
| This file was still the draft of a study that was not run | Restructured; the original plan moved to the end | Original Plan |
| Atlas page and site in English; repository private; no slides | Atlas page translated. The rest is tracked in `HANDOFF.md` | Indonesia Grounding; Live Site |

**Checked and found sound** (with one-off review scripts that are not kept in the repository):
- The Section 5 intervals barely change when flood dates within 30 days of each other are treated as one episode (25 episodes instead of 38 dates).
- The news scores are not inflated by the growth in reporting. Ranked within the same year, the model scores 0.761 and 0.763 on the news record and 0.772 on the satellite record.
- Flood dates line up with the weather. The satellite score is highest on the mapped day (0.787) and lower one day before (0.771) and one day after (0.781).
- No flood date falls outside the weather record.
- Basins that touch Indonesia are left out of training.

---

## Indonesia Grounding (proposed 2026-11-13)

Indonesia has **0 basins** in Caravan and in GRDC-Caravan. Measured with `scripts/product_a_data.py`; published as product A, the **Indonesia Blind Spot Atlas** (`product_a/`):
- **Flood basins:** DELUGE (Zenodo 23733318, CC BY 4.0) has **122 Indonesian flood-affected basins** (HydroBASINS L6/L9):
  - 415 basin-events on 38 dates, 2002-12 to 2016-06
  - every event mapped by MODIS; no basin linked to a gauge
  - rough longitude bands: Sumatra 48, Java/W Kalimantan 36, E Kalimantan/Bali/NTB 23, Maluku/Papua 9, Sulawesi/NTT 6
- **Method:**
  - Indonesian basins: all 6,701 BasinATLAS level-9 units.
  - Reference set: Caravan + non-duplicate GRDC-Caravan (19,981 basins).
  - Features: 7 HydroATLAS attributes that match the reference datasets' method on 123 shared basins, plus log area. Elevation and forest were dropped because their values disagreed.
  - Score: nearest-neighbour distance, with the cut-off at the reference set's 95th-percentile spacing.
- **Headline:** **84% of land outside the open gauge data**, with a range of 68–84% across nearest-neighbour, IsolationForest and LOF. That covers **193 million people** (51–71% of the population).
  - An earlier 9-attribute pass gave 91–93%. It was superseded once elevation and forest proved inconsistent.
- **Control:** the same test on other countries' level-9 basins.
  - With their own gauges in the data: US 13%, Brazil 29%, Canada 36%, Norway 60% of land outside.
  - With their gauges removed: US 67%, Brazil 76%, Chile 80%, Norway 83%, Canada 88%.
  - Indonesia (84%) sits with the worst of the removed cases.
- **Satellite flood records** (DELUGE outside Indonesia, same distance and cut-off): 40% of land outside. Median distance is 0.44, against 0.82 to the gauges.
- **Climate drives the gap.** Indonesia's median basin is wetter than 99.7% and warmer than 99.1% of reference basins. Its slope and size are typical.

**How far the headline can be trusted** (added 2026-11-22):
- **It depends on the cut-off.** The median Indonesian unit sits at 1.7 times the cut-off, so moving the cut-off moves the share a lot. From the per-unit distances in `data/product_a/basins.geojson`:

  | Cut-off | Land outside | People outside |
  |---|---|---|
  | 1× (the reference set's 95th-percentile spacing) | 84% | 71% (193 million) |
  | 1.25× | 69% | 51% (138 million) |
  | 1.5× | 54% | 35% (96 million) |
  | 2× | 29% | 13% (34 million) |
  | 3× | 9% | 2% (5.4 million) |

- **It is the top of the range.** The three methods give 68–84% of land and 51–71% of people. The headline uses the highest.
- **How to read the control.** With their own gauges removed, five countries land at 67–88% (US, Brazil, Chile, Norway, Canada) and the other five at 17–57%. Norway and Chile are 60% and 54% outside even with their own gauges in. So the measure mostly says "this country contributes no gauges", which for Indonesia is a fact, and it is strict for mountainous or unusual climates.
- **Distance is not shown to mean worse predictions.** Six of the eight attributes are climate variables that move together, so climate weighs heavily in the distance. In the What-If test a model trained only outside the tropics ranked Indonesian flood days as well as the full model (−0.000, −0.014 to +0.012). The study that would have measured what distance costs was not run (see "Original Plan").
- **What does not depend on a cut-off:** Indonesia has 0 basins among the 19,981 reference basins, and its climate is at the edge of theirs.

**Page** (`product_a/index.html` and the standalone `indonesia-blind-spot-atlas.html`; rebuilt 2026-11-22):
- All text is in Bahasa Indonesia. The level-9 units are called "unit hidrologi", not DAS; a gauge is a "pos duga air".
- The sensitivity table, the three-method range, the reading of the control and the point about distance are on the page. The table is computed in the page from the embedded unit data.
- Checked in headless Chrome: no console errors, the layer switch and table view work, and the page's 1× row matches `summary.json`.
- Not checked: phone width and the light theme.

| Role | Data | Openness | Status |
|---|---|---|---|
| Basin units + attributes | HydroATLAS BasinATLAS v1.0 (Figshare 10.6084/m9.figshare.9890531); only levels 6 and 9 fetched via range reads (~720 MB of 4.28 GB) | Open, CC BY 4.0 (confirmed on hydrosheds.org and Figshare) | **Done:** `data/tables/indonesia_basins_lev06.parquet` (231 units, all 123 DELUGE flood basins) and `..._lev09.parquet` (6,701 units), 1.9M km² |
| Forcings | ERA5-Land (in DELUGE, 1999–2026); CHIRPS / IMERG satellite rain, because reanalysis handles tropical convection poorly | Open (terms to confirm) | DELUGE meteorology not fetched yet |
| Event truth, open | DELUGE basin flood maps | CC BY 4.0 | Indexed; 4.5 GB inundation file not fetched |
| Discharge truth | GRDC Indonesian stations; PUPR SIH3 via BBWS/BWS or PPID; a few regional public tables (e.g. Central Java open data) | On request; research use; no redistribution | Station count unknown: download the GRDC catalogue, then request |
| Satellite hydrology proxies | SWOT river discharge (2023+); altimetry water levels (Hydroweb) | Open | Not checked |
| Flood reports | BNPB DIBI (events by kabupaten and date) | Public portal; licence unclear | Not checked |
| Baselines | GloFAS reanalysis; Google Runoff Reanalysis / Flood Forecasting API | Open; CC BY 4.0 non-commercial (per Google page) | Indonesia coverage unverified |
| Exposure (SDG link) | WorldPop | Open (terms to confirm) | — |

**Questions in the Indonesia variant** (as posed on 2026-11-13, with where each stands):
1. How well does a model trained only on open data do on Indonesian flood events (open route) or gauges (request route)? Open route: answered by Product B and the two tests below. Request route: not tried.
2. Does emphasising tropical analogs (Brazil, Liberia, Caribbean) help? No: a model trained in the tropics only scores the same as the full model (Product B, comparison models).
3. How many Indonesian gauges must be shared to close the gap? (Realized value of coverage.) Not tested.

**Main constraint:** Indonesian discharge data isn't openly licensed. The open-only route rests on 38 MODIS flood dates, which are sparse and biased towards cloud-free, large lowland floods.

---

## Product B: Indonesia Flood What-If (built 2026-11-13)

**What it is:**
- **Notebook:** `notebooks/indonesia_flood_whatif.ipynb`, ready for Colab (49 cells).
- **Notebook in Bahasa Indonesia:** `notebooks/indonesia_flood_whatif_id.ipynb`, the version for the judges (48 cells). Same code; see "Bahasa Indonesia Version" below.
- **Page:** https://claude.ai/artifact/MHF9zPQXWVEpAJ4LJs2iMm (private until shared).

**Model:**
- **Algorithm:** HistGradientBoosting with monotonic constraints.
- **Training data:** 43,545 DELUGE flood days outside Indonesia. Basins that touch Indonesia are excluded.
- **Negatives:** 10 days per flood from the same basin, at least 10 days from any flood. Using the same basin stops the model learning where satellites looked.
- **Inputs:** rain over 7 and 30 days, topsoil moisture (raw and basin-relative), and 6 HydroATLAS attributes.
- **Why 7 days:** the lag composite shows rain peaking 3–4 days before a mapped flood, on top of a wet month. The composite includes Indonesia, the test region, and the notebook now says so. The short-window experiment below compared windows on training basins only and moved the score by 0.003.

**Units:**
- DELUGE's units are HydroBASINS level-6 sub-basins, each joined with everything upstream of it. A unit is therefore either the whole catchment above a point on a river (units on one river nest, and their outlines overlap) or a lump of small coastal catchments that share no river.
- The 123 Indonesian units run from 44 to 85,670 km², with a median of 6,254 km². 44 are made of several separate pieces and 23 stretch over more than 300 km.
- They are not Indonesia's official DAS or wilayah sungai. The notebook defines them in Section 2.
- Rain and soil moisture are averages over the whole unit. The "Local Test" section below measures what that costs.

**Test:** 416 mapped flood days on 38 dates in 123 Indonesian units, 2002–2016, ranked within each unit's own days.
- **What a flood date is:** Indonesia's dates come from the Global Flood Database, where the date is the day the Dartmouth Flood Observatory says an event began (`research_notes/judge_review_sources.md`, section B). One event can cover several provinces, so many units share a date: 43 of them on 18 January 2016. The three busiest dates hold 101 of the 416 flood days.
- **What is missing:** the unit that holds Jakarta has two flood dates (20 February 2012 and 18 January 2016). Neither is one of the city's big floods.

| Method | Mean rank (95% CI) | Same calendar month | Flood days in unit's top 20% | Top 5% | Top 1% |
|---|---|---|---|---|---|
| Model | **0.787** (0.739–0.831) | 0.669 | 54.3% | 19.2% | 6.0% |
| 7-day rain only | 0.759 (0.712–0.807) | 0.667 | 50.5% | 15.6% | 4.8% |
| 30-day rain only | 0.767 (0.717–0.815) | 0.620 | 51.4% | 16.8% | 6.0% |
| Soil moisture only | 0.764 (0.712–0.814) | 0.661 | 52.9% | 12.3% | 2.4% |
| Sum of the three signals, no training | 0.784 (0.736–0.830) | 0.674 | 55.5% | 19.5% | 6.0% |
| Calendar only | 0.757 (0.702–0.809) | 0.585 | 49.8% | 19.7% | 2.9% |

- **Sum of the three signals:** `rain_7d_rel + rain_30d_rel + soil_rel`, with no training.
- **Calendar only:** each day gets the 30-day rain that is usual for that date in the other years. It knows the season and nothing about the weather of the day.
- **Same calendar month:** a flood day is ranked only against the unit's non-flood days of the same calendar month. This takes the season out.
- **Model against each simpler score** (paired bootstrap over the 38 flood dates, flood days weighted equally):
  - 7-day rain: **+0.028** (+0.006 to +0.052), clearly better.
  - 30-day rain: +0.020 (−0.004 to +0.041), **not clearly better**.
  - Soil moisture: +0.022 (−0.011 to +0.061), **not clearly better**.
  - Sum of the three signals: +0.002 (−0.004 to +0.010), **not clearly better**.
  - Calendar only: +0.030 (−0.020 to +0.081), **not clearly better**.
- **What this says:**
  - On this test the model is not clearly better than the calendar. Much of the 0.787 comes from floods falling in the wet season.
  - The three signals added up do as well as the trained model.
  - With 38 dates the test cannot settle more. The news record below has 140 times more flood days.
- **Changed on 2026-11-22:** earlier versions of this file gave a CI of 0.731–0.823 and differences of +0.035, +0.020 and +0.007. Those weighted the 38 dates equally, while the means weighted flood days. Intervals and differences now weight flood days too.
- **Comparison models**, each against the main model and all within noise:
  - outside the tropics only: −0.000 (−0.014 to +0.012)
  - tropics only: −0.001 (−0.006 to +0.005)
  - without Southeast Asia: −0.000 (−0.007 to +0.007)
  - without 2022: −0.002 (−0.007 to +0.002)
  - The basin-relative signal transfers across climates. The missing piece in Indonesia is flood size, which needs gauges.
  - These come from the notebook itself (`RUN_ABLATIONS = True`) and are saved in `whatif_meta.json`.
- **Training curve:** scikit-learn's early stopping scored a random 10% of the training rows after every round. Held-out log loss went from 0.3047 to 0.2452 after 100 rounds and 0.2430 after 300. It was still falling, so early stopping never triggered.
- **Cross-validation on unseen basins:** 5 folds split by basin, using the worldwide training rows.
  - ROC AUC **0.815 ± 0.004**, against 0.702 for 7-day rain alone and 0.747 for the three signals added up. Worldwide, training does add to the sum. (The 2026-11-15 run on Windows prints ± 0.004 where the earlier Linux run printed ± 0.003; the mean and the main model's predictions are identical.)
  - Average precision 0.39 against a 0.091 flood share; log loss 0.241.
- **Standard metrics on Indonesia:**
  - The mean rank *is* the within-unit ROC AUC; the notebook asserts this against scikit-learn.
  - Pooled ROC AUC: model 0.779, sum of the three signals 0.757. Pooled ranking also compares units with each other, which the model can do with its unit attributes and the sum cannot. The What-If levels compare a unit only with its own days, so this lead does not reach them.
  - Pooled average precision: model 0.0023 against a 0.062% base rate; soil moisture alone 0.0025; the sum 0.0023. This metric rests on a handful of top-ranked flood days, so it does not separate them (one flood day near the top is worth about 0.0002).
  - In each unit's top 1% of days: the model, 30-day rain and the sum each catch 6.0% of flood days; soil moisture alone 2.4%.
- **Alert levels on Indonesia** (false alarms include floods no satellite mapped):

  | Level | Flags unit's top | Flood days caught | Missed | False alarms | Precision | Lift | Flagged days per unit-year |
  |---|---|---|---|---|---|---|---|
  | Very high | 1% | 25 | 391 | 6,680 | 0.37% | 6.0× | 3.6 |
  | High | 5% | 80 | 336 | 33,288 | 0.24% | 3.9× | 18.1 |
  | Elevated | 20% | 226 | 190 | 133,081 | 0.17% | 2.7× | 72.2 |

- **Typical is not an all-clear:** 46% of the mapped flood days fall below Elevated, on days the What-If calls Typical. The notebook now prints this.
- **Precision ceiling:** a perfect model that flags the same share of each unit's days would reach only 6.2% (Very high), 1.2% (High) and 0.31% (Elevated), because the satellite record holds 416 flood days among 671,421 unit-days. The notebook shows this as the last column of the table.

**Verified:**
- **Clean run:** the notebook runs top to bottom in a fresh Colab-like environment (Python 3.12, pandas 2.2.2, numpy 2.0.2, scikit-learn 1.6.1) from an empty data folder.
  - Pinned to 2 cores: **4.3 minutes total** without the comparison models, 2.7 of them downloading 533 MB. The cross-validation adds about 22 s; the comparison models add about 35 s. These timings are from before 2026-11-22; the new cells add little computation.
  - Peak memory: **3.2 GB**, against Colab's roughly 12.7 GB.
  - Page check: the page's percentile matches the notebook's `predict()` for the two Jakarta examples (40.0% vs 40.1%, 99.8% vs 99.8%).
- **Reproducible:** a re-run produces a byte-identical model.
- **Browser matches:** the page's scorer matches scikit-learn to within 3e-7 on 1,000 inputs.
- **2026-11-22:** the model and its predictions are unchanged; only the evaluation and the text changed. Both executed copies were regenerated from empty data folders with the comparison models on: no errors, and 533 MB downloaded in 184 and 186 seconds. The numbers above are in the English executed copy.
- **Not yet:** not run inside Colab itself.

---

## Second Test Set: News-Reported Floods (built 2026-11-15)

**What it is:** Section 6 of the What-If notebook. It scores the unchanged model against Groundsource (Mayo et al., Google, 2026; Zenodo 18647054; CC BY 4.0), a record of 2,646,302 flood events found in news articles, 2000–2026.

**Extract:** `data/product_b/groundsource_idn.json` (39 kB), written by `scripts/groundsource_extract.py`.
- `build_notebook.py` embeds it in the notebook. The GitHub repo is private, so Colab could not fetch a separate file from it.
- An event belongs to every test unit that contains its polygon's point-on-surface. Units nest, so one event can count for a unit and for the larger units downstream of it. 326,163 events have that point in Indonesia (Natural Earth 50 m outline).
- The script reports **288,395** events in the 123 test units. That is a count of event–unit pairs, not of distinct events. A check on 2026-11-22, on the events whose point lies in Indonesia, found 282,001 pairs from 264,575 distinct events. The notebook's text now says "pairs of event and basin".
- The extract keeps one bit per unit and day: was at least one event under way? That gives 58,413 flood unit-days from 2001-01-23 to 2026-02-03, in 122 of the 123 units.
- No event in the source is longer than 7 days, so the 7-day cap changes nothing.
- News reports grow from 19 flood unit-days in 2002 to 8,969 in 2025.
- Only 53 of the 416 satellite flood days (13%) have a news flood in the same unit within 3 days, so the two records are close to independent.

**How good the labels are** (now stated in the notebook; sources in `research_notes/judge_review_sources.md`, section B):
- The reports were read by a language model. Its authors found 60% of events correct in both place and date, and 82% correct enough to be useful.
- Most events are local floods in towns. A unit counts as flooded when any place inside it is reported, so in the unit that holds Jakarta 72% of days from 2017 on are flood days.

**Ranking skill** (within-unit ROC AUC; every day scored, none left out; intervals resample calendar months; the last column is the model minus that method):

| Record | Period | Flood days | Method | ROC AUC (95% CI) | Same calendar month | Model minus this method |
|---|---|---|---|---|---|---|
| News | 2002–2016 | 8,320 | Model | 0.781 (0.744–0.812) | 0.731 | |
| | | | 7-day rain only | 0.763 (0.731–0.792) | 0.706 | +0.017 (+0.004 to +0.029) |
| | | | 30-day rain only | 0.761 (0.722–0.795) | 0.699 | +0.020 (+0.012 to +0.029) |
| | | | Soil moisture only | 0.745 (0.721–0.766) | 0.678 | +0.036 (+0.020 to +0.049) |
| | | | Sum of the three signals | 0.780 (0.744–0.812) | 0.730 | +0.001 (−0.002 to +0.003) |
| | | | Calendar only | 0.656 (0.605–0.700) | 0.467 | +0.125 (+0.091 to +0.163) |
| News | 2017–2026 | 50,091 | Model | 0.765 (0.741–0.786) | 0.708 | |
| | | | 7-day rain only | 0.747 (0.728–0.765) | 0.688 | +0.018 (+0.009 to +0.027) |
| | | | 30-day rain only | 0.744 (0.718–0.768) | 0.675 | +0.021 (+0.014 to +0.028) |
| | | | Soil moisture only | 0.728 (0.710–0.745) | 0.660 | +0.037 (+0.027 to +0.046) |
| | | | Sum of the three signals | 0.765 (0.742–0.787) | 0.709 | −0.001 (−0.003 to +0.001) |
| | | | Calendar only | 0.663 (0.620–0.704) | 0.479 | +0.101 (+0.072 to +0.134) |

For the satellite record's rows (416 flood days, 2002–2016, model 0.787), see the Product B table above.

- **The skill carries over** to a record the model never saw.
- **The weather of the day counts for more than the season here.** The calendar alone reaches 0.656 and 0.663, and the model is clearly ahead of it (+0.125 and +0.101). Ranked within the same calendar month the model still scores 0.731 and 0.708.
- **The model is clearly better than every single signal**, in both periods. The satellite record was too small to show that for 30-day rain and soil moisture.
- **The model is not better than the three signals added up.** The sum scores 0.780 and 0.765; the differences (+0.001 and −0.001) are within noise. In Indonesia the What-If levels could be worked out from three numbers. The trained model is kept because it is what the tests ran on and because it is ahead worldwide (0.815 against 0.747).

**Alert levels** (flag each unit's top share of all days in the period; the satellite rows keep every day, so they differ slightly from the Product B table):

| Record | Level | Flagged days | Flood days among them | Precision | Lift | Precision of a perfect model |
|---|---|---|---|---|---|---|
| Satellite, 2002–2016 | Very high | 6,699 | 24 | 0.36% | 5.8× | 6.2% |
| | High | 33,379 | 77 | 0.23% | 3.7× | 1.2% |
| | Elevated | 133,598 | 225 | 0.17% | 2.7× | 0.31% |
| News, 2002–2016 | Very high | 6,699 | 527 | 7.9% | 6.4× | 46% |
| | High | 33,379 | 1,868 | 5.6% | 4.5× | 20% |
| | Elevated | 133,598 | 4,560 | 3.4% | 2.8× | 6.2% |
| News, 2017–2026 | Very high | 4,042 | 1,577 | 39% | 3.2× | 88% |
| | High | 20,254 | 6,580 | 32% | 2.6× | 71% |
| | Elevated | 81,045 | 20,170 | 25% | 2.0× | 45% |

- Precision follows how full the flood record is, not the model: the model and the alert rule are the same in all three blocks.
- Lift falls as the record fills up. From 2017 on, ten units have a news flood on more than a third of all days (the busiest on 72%).
- The share of news flood days that Very high catches is 6.3% in 2002–2016 and 3.1% from 2017 on. When a unit has a flood on most days, its top 1% of days cannot hold many of them.

**Correction to the earlier handoff figures.** The handoff reported Very high precision of 11.5% (2002–2016) and 56% (2017–2026) on the news record. Both reproduce exactly (11.5% and 55.7%) under that session's method, which differs from the table above in two ways:
- It flagged a day when it ranked in the top 1% of the unit's *non-flood* days. When floods are common this flags more than 1% of days (1.95% of all days in 2017–2026).
- For 2002–2016 it counted only the 96 units that have a news flood in that period.

Flagging each unit's top 1% of all days, in all 123 units, gives 7.9% and 39%. The AUCs (0.781 and 0.765) and the 13% overlap are unchanged. The handoff's event counts (335,966 in Indonesia, 288,178 in the test units) differ slightly from the counts above; that session's code was not kept, so the cause is unknown.

**Verified:**
- Clean run on 2026-11-16 (Windows, Python 3.12.10, pandas 2.2.2, numpy 2.0.2, scikit-learn 1.6.1, 16 cores) from an empty data folder with the comparison models on: 3.6 minutes, 2.8 of them downloading 533 MB. Section 6 took under 4 seconds. (The run of 2026-11-15 took 3.8 minutes.)
- The `whatif_meta.json` that run wrote matched the committed one: every value equal except 63 of the 23,493 record quantiles, which differed in the last floating-point digit (largest relative difference 3e-16). An earlier note here said "identical, value for value"; that comparison allowed a tolerance of 1e-12.
- The retrained model gave identical predictions to the committed `whatif_model.joblib` (largest difference 0.0 on 20,000 random inputs). The file's bytes differ on this Windows machine; the cause was not traced, and the committed model file was left as it is.
- 2026-11-22: the model scores on the news record are the same as on 2026-11-16 (0.781 and 0.765). The sum, calendar and same-month figures are new.

---

## Local Test on a 28 km Grid (run 2026-11-22)

**Questions:**
- Does scoring the place a flood was reported in, instead of its whole unit, rank floods better?
- Does a model trained on Indonesia's own news floods beat the three signals added up?

**Why:** news-reported floods are local, and the notebook's units are large (median 6,254 km², up to 85,670 km²). On 2 February 2007 the 7-day rain of the unit that holds Jakarta was at its 76th percentile, while the Jakarta cell's was at its 99th.

**Data:**
- **News floods as points** (`scripts/cell_events.py`): 326,163 Groundsource events whose point-on-surface lies in Indonesia, 2000-04-17 to 2026-02-03. The median polygon is 4.4 km²; 85.0% are no larger than 100 km² and 95.7% no larger than one cell (770 km²).
- **Local rain** (`scripts/cell_history.py`): daily ERA5 rain on the 0.25° grid (about 28 km) for 3,082 cells, 1999-01-01 to 2026-11-15, read from Open-Meteo's public archive on AWS with no account. The read took about 16 minutes. The cells are the 2,963 that are at least 10% Indonesian land, plus any other cell that holds a news flood; 2,457 cells hold one.
- **Check against the API:** daily sums equal the Open-Meteo API's `precipitation_sum` (UTC days) on the Jakarta cell for 30 January to 3 February 2007 and for 7 to 11 May 2026.
- **Cells and units:** DELUGE's units include everything upstream, so they nest. A cell is given to the smallest unit that holds its centre. 1,411 cells lie in one of the 123 tested units, and 1,257 of them have a news flood.
- **Flood cell-days in those cells:** 14,676 in 2002–2016 and 118,244 in 2017–2026.

**Protocol, fixed before the first run** (from the docstring of `scripts/cell_experiment.py`, which runs the notebook's own cells so the model, the unit scores and the dates are the notebook's):
1. **Label:** a cell-day is a flood day if a Groundsource event whose point-on-surface lies in the cell is under way (events capped at 7 days, as in the notebook). **Measure:** ROC AUC within each cell, 2002–2016 and 2017 on; 95% intervals resample calendar months.
2. **Scale:** the local score replaces the unit score on the live site only if it is higher by more than 0.02 in both periods, on the same cell-days, with an interval that excludes zero.
3. **Learning:** a model trained on Indonesian news floods (islands held out in turn) replaces the no-training sum only if it is higher by more than 0.01 in both periods and in every held-out island group.

**Scale: unit score against local rain** (within-cell ROC AUC; every score is ranked on the same cell-days; differences are from the unit's model score):

| Score given to the cell's days | 2002–2016 | Minus the unit's model | 2017–2026 | Minus the unit's model |
|---|---|---|---|---|
| Unit: the notebook's model | 0.795 (0.752–0.830) | | 0.757 (0.732–0.780) | |
| Unit: the three signals added up | 0.795 (0.752–0.828) | −0.001 (−0.004 to +0.002) | 0.758 (0.734–0.779) | +0.000 (−0.001 to +0.002) |
| Cell: calendar only | 0.660 | −0.135 (−0.178 to −0.097) | 0.654 | −0.103 (−0.136 to −0.071) |
| Cell: rain over 7 and 30 days | 0.789 (0.749–0.821) | −0.007 (−0.013 to +0.001) | 0.753 (0.731–0.774) | −0.005 (−0.008 to −0.001) |
| Cell: rain over 7 and 30 days, with the unit's soil moisture | 0.794 (0.756–0.826) | −0.001 (−0.007 to +0.006) | 0.757 (0.734–0.778) | −0.001 (−0.004 to +0.003) |
| Cell: rain over 1, 3, 7 and 30 days | 0.789 | −0.007 (−0.018 to +0.006) | 0.749 | −0.008 (−0.015 to −0.000) |
| Cell: rain over 1, 3, 7 and 30 days, with the unit's soil moisture | 0.791 | −0.004 (−0.015 to +0.008) | 0.751 | −0.006 (−0.013 to +0.001) |
| Cell rain over 7 and 30 days plus the unit's three signals | 0.798 (0.756–0.832) | +0.003 (−0.001 to +0.007) | 0.761 (0.737–0.783) | +0.004 (+0.002 to +0.006) |
| The notebook's model fed local rain | 0.794 (0.753–0.826) | −0.001 (−0.006 to +0.004) | 0.755 (0.732–0.777) | −0.002 (−0.005 to +0.001) |

- **Local rain alone is not better.** It scores 0.007 and 0.005 below the unit's model. Averaging over a unit loses some local storms, but it also smooths the errors ERA5 makes in placing tropical rain.
- **Shorter windows do not help at this scale either.** Adding rain over 1 and 3 days lowers the score a little.
- **Local rain added to the unit's signals helps a little:** +0.003 and +0.004.
- **Within the same calendar month:** the unit's model scores 0.753 and 0.696, and cell rain over 7 and 30 days 0.745 and 0.692.
- **All 2,457 cells with a news flood,** including those in the 108 units the notebook could not test: cell rain over 7 and 30 days scores 0.793 (0.756–0.823) on 20,228 flood cell-days in 2002–2016 and 0.757 (0.736–0.775) on 169,221 from 2017 on.

**By kind of unit** (2017 on; in brackets the difference from the unit's model and its 95% interval):

| Cells whose unit is | Cells | Flood cell-days | Unit's model | Cell rain 7 + 30 days, unit soil | Cell rain plus the unit's three signals |
|---|---|---|---|---|---|
| in one piece | 739 | 61,688 | 0.766 | 0.761 (−0.004, −0.008 to −0.001) | 0.767 (+0.002, −0.001 to +0.004) |
| made of 2 to 10 pieces | 205 | 24,207 | 0.756 | 0.759 (+0.003, −0.002 to +0.008) | 0.761 (+0.005, +0.002 to +0.008) |
| made of more than 10 pieces | 313 | 32,349 | 0.743 | 0.746 (+0.004, −0.002 to +0.011) | 0.750 (+0.007, +0.004 to +0.011) |
| under 5,000 km² | 160 | 14,811 | 0.755 | 0.759 (+0.004, +0.000 to +0.008) | 0.759 (+0.004, +0.001 to +0.007) |
| 5,000 to 20,000 km² | 583 | 52,648 | 0.764 | 0.763 (−0.001, −0.005 to +0.003) | 0.767 (+0.003, +0.001 to +0.006) |
| over 20,000 km² | 514 | 50,785 | 0.751 | 0.750 (−0.001, −0.006 to +0.004) | 0.755 (+0.004, +0.001 to +0.007) |
| the unit that holds Jakarta | 33 | 11,118 | 0.733 | 0.745 (+0.012, +0.001 to +0.023) | 0.744 (+0.011, +0.005 to +0.017) |

- The gain from adding local rain is largest where the unit is a lump of many pieces, and largest of all in the unit that holds Jakarta. It stays small everywhere.

**Learning from Indonesian news floods.** A gradient-boosted model with the notebook's settings was trained on 118,244 flood cell-days from 2017 on and 423,155 other days of the same cells. Its inputs are cell rain over 1, 3, 7 and 30 days (raw and relative to the cell's record), the unit's three signals, and the unit's attributes. For 2017 on, each island group was scored by a model trained on the others. For 2002–2016, one model trained on 2017 on scored the earlier years.

| Score | 2002–2016 | Minus the unit's sum | 2017–2026 | Minus the unit's sum |
|---|---|---|---|---|
| Unit: the three signals added up | 0.795 (0.752–0.828) | | 0.758 (0.734–0.779) | |
| Unit: the notebook's model | 0.795 (0.752–0.830) | +0.001 (−0.002 to +0.004) | 0.757 (0.732–0.780) | −0.000 (−0.002 to +0.001) |
| Cell rain over 7 and 30 days plus the unit's three signals | 0.798 (0.756–0.832) | +0.004 (+0.001 to +0.007) | 0.761 (0.737–0.783) | +0.003 (+0.002 to +0.005) |
| Model trained on news floods | 0.806 (0.767–0.838) | +0.012 (+0.007 to +0.017) | 0.763 (0.738–0.785) | +0.005 (+0.002 to +0.007) |

Held-out island groups, 2017 on:

| Island group held out | Cells | Unit's model | Unit's sum | Cell rain plus the unit's signals | Trained on news floods |
|---|---|---|---|---|---|
| Bali & Nusa Tenggara | 9 | 0.662 | 0.667 | 0.677 | 0.695 |
| Java | 177 | 0.769 | 0.770 | 0.774 | 0.775 |
| Kalimantan | 388 | 0.739 | 0.738 | 0.742 | 0.741 |
| Maluku | 5 | 0.722 | 0.718 | 0.720 | 0.735 |
| Papua | 30 | 0.714 | 0.709 | 0.733 | 0.743 |
| Sulawesi | 214 | 0.730 | 0.730 | 0.738 | 0.739 |
| Sumatra | 434 | 0.766 | 0.766 | 0.766 | 0.768 |

- The trained model is ahead of the unit's sum on every island, by 0.002 (Sumatra) to 0.034 (Papua).
- Overall it is ahead by 0.012 in 2002–2016 and by 0.005 from 2017 on.

**Well-known floods** (the notebook's Section 7; list and sources in `data/product_b/known_floods.json`). For each flood: the smallest tested unit that holds the place, where the model put that unit (best of the three days either side of the date, as a share of the unit's 1999–2026 days), and how unusual the 7-day rain was on the 28 km cell at the place (its highest value in those same days, as the share of the cell's 1999–2025 days with less rain, from `scripts/build_cells.py`). The live site scores the one date picked, so for 2 February 2007 it shows 41% for the unit and 98% for the cell, not the 64.2 and 99.3 below.

| Flood | Date | Unit area, km² | Model: above % of the unit's days | Level | Local 7-day rain: above % of days |
|---|---|---|---|---|---|
| Jakarta, Feb 2002 | 2002-02-02 | 26,201 | 99.0 | High | 100.0 |
| Jakarta, Feb 2007 | 2007-02-02 | 26,201 | 64.2 | Typical | 99.3 |
| Jakarta, Jan 2013 | 2013-01-17 | 26,201 | 93.4 | Elevated | 98.1 |
| Jakarta, Feb 2015 | 2015-02-09 | 26,201 | 93.2 | Elevated | 99.4 |
| Jakarta, New Year 2020 | 2020-01-01 | 26,201 | 92.4 | Elevated | 99.8 |
| Jakarta, Feb 2021 | 2021-02-20 | 26,201 | 86.1 | Elevated | 98.3 |
| Jember (Panti), Jan 2006 | 2006-01-01 | 24,341 | 99.6 | Very high | 99.2 |
| Aceh Tamiang, Dec 2006 | 2006-12-23 | 4,819 | 97.5 | High | 99.5 |
| Bengawan Solo, Dec 2007 | 2007-12-26 | 15,844 | 99.4 | Very high | 98.6 |
| Manado, Jan 2014 | 2014-01-15 | 85,670 | 92.0 | Elevated | 97.1 |
| Bandung Selatan (Citarum), Mar 2016 | 2016-03-12 | 6,735 | 96.8 | High | 91.4 |
| Garut flash flood, Sep 2016 | 2016-09-20 | 30,325 | 47.4 | Typical | 78.4 |
| Pacitan (Cyclone Cempaka), Nov 2017 | 2017-11-28 | 24,341 | 100.0 | Very high | 99.9 |
| Konawe Utara, Jun 2019 | 2019-06-09 | 85,670 | 99.8 | Very high | 100.0 |
| Samarinda, Jun 2019 | 2019-06-09 | 76,353 | 80.9 | Elevated | 98.9 |
| Masamba flash flood, Jul 2020 | 2020-07-13 | 29,671 | 92.4 | Elevated | 72.3 |
| South Kalimantan, Jan 2021 | 2021-01-14 | 19,954 | 99.5 | Very high | 99.6 |
| Semarang, Feb 2021 | 2021-02-06 | 30,325 | 96.3 | High | 82.0 |
| Demak, Feb 2024 | 2024-02-08 | 30,325 | 95.0 | Elevated | 95.5 |
| Tapanuli (Cyclone Senyar), Nov 2025 | 2025-11-25 | 8,671 | 99.9 | Very high | 100.0 |
| Aceh Tamiang (Cyclone Senyar), Nov 2025 | 2025-11-26 | 4,819 | 100.0 | Very high | 100.0 |

- **Count:** 21 of the 24 listed floods lie in a tested unit. The model put 7 at Very high, 4 at High, 8 at Elevated and 2 at Typical.
- **Records:** 1 of the 21 is in the satellite record (Bengawan Solo, 2007). All 21 are in the news record.
- **Where local rain sees more:** most clearly the six Jakarta floods and Samarinda. The sharpest case is Jakarta in February 2007: Typical for the unit, above 99.3% of days on the cell.
- **Where it sees less:** Masamba, Semarang and Bandung Selatan. That is why local rain does not win on average.
- **Missed by both:** the Garut flash flood of 2016.

**Decisions:**
- **Local score: not adopted** (rule 2). It is lower than the unit's score, not higher by more than 0.02.
- **Model trained on news floods: not adopted** (rule 3). It is ahead on every island and by 0.012 in 2002–2016, but by only 0.005 from 2017 on, and the rule asked for more than 0.01 in both periods.
- **The What-If levels keep the unit's model score.**
- **The site shows local rain as context.** `scripts/build_cells.py` writes `site/data/cells.json`: quantiles of 7-day rain over 1999–2025 for every cell. The site can then say how unusual the rain at the chosen point is, next to the unit's level.

**What this leaves:** more training basins, modelled discharge, shorter rain windows, a finer grid and training on Indonesia's own floods have each moved the score by about 0.01 or less. The rain input is the part not yet tested. ERA5 is known to miss heavy tropical rain. CHIRPS v3, IMERG and GSMaP are the candidates; how to get each is in `research_notes/judge_review_sources.md`, section E.

---

## Bahasa Indonesia Version of the Notebook (built 2026-11-16)

**Files:** `notebooks/indonesia_flood_whatif_id.ipynb` and its executed copy `indonesia_flood_whatif_id_executed.ipynb`. The English notebook stays; each links to the other in its introduction.

**How it is built:** `scripts/build_notebook.py ... --id` takes the Indonesian cells from `scripts/notebook_id.py`.
- **Translated:** all markdown, code comments, printed messages, chart labels, table headings, and the names of methods and levels.
- **Left in English:** identifiers, file names, the product name "Indonesia Flood What-If", and the terms ROC AUC, log loss and lift.
- **One cell fewer (48, not 49, since 2026-11-22):** the Indonesian notebook saves the model but does not write `whatif_meta.json`. That file's method and level names are the English ones that `build_site.py` and `build_product_b.py` read, so only the English notebook writes it.

**Checks the build makes** (it refuses to write the notebook otherwise):
- Every English cell is unchanged since its Indonesian cell was written (a hash per cell). After editing the English text, update the Indonesian cell and paste the new hash from the error message.
- Every Indonesian code cell is the same program as the English one once comments are dropped and string literals blanked, with the same expressions in the same order inside each f-string.
- Each English string literal has one Indonesian form everywhere, and no two share one. Many of them are dictionary keys and column names used across cells.

**Terms** (use the same ones on the site and slides):

| English | Indonesian |
|---|---|
| river basin (a HydroBASINS unit) | unit hidrologi, short: unit |
| cell (the 0.25° grid cell of the local test) | sel |
| flood day / mapped flood day | hari banjir / hari banjir terpetakan |
| news-reported flood | banjir yang diberitakan |
| record | catatan |
| alert level | tingkat kerawanan |
| Very high / High / Elevated / Typical | Sangat tinggi / Tinggi / Agak tinggi / Biasa |
| hit rate / false alarm / base rate | tingkat deteksi / alarm palsu / proporsi dasar |
| precision / precision of a perfect model | presisi / presisi model sempurna |
| held-out / cross-validation / fold | disisihkan / validasi silang / lipatan |
| confidence interval (95% CI) | selang kepercayaan (SK 95%) |
| rain over 7 days only / soil moisture only | hanya hujan 7 hari / hanya kelembapan tanah |
| sum of the three signals / calendar only | jumlah tiga sinyal / hanya kalender |
| same calendar month | bulan kalender yang sama |

- **Not "DAS" (changed 2026-11-22).** A DAS is a unit defined in law and set by the ministry, and the notebook's units are not that: they are HydroBASINS level-6 sub-basins joined with everything upstream, and some are lumps of separate coastal catchments. "Wilayah sungai" is a legal unit too. The notebook defines "unit hidrologi" once, in Section 2, and says it is neither. Sources: `research_notes/judge_review_sources.md`, section C.
- The level names are not the official flood statuses (Waspada, Siaga, Awas), because the output is not a warning.
- Numbers in the Indonesian prose use Indonesian punctuation (0,787 and 43.978). Code output keeps Python's (0.787 and 43,978); the introduction says so.

**Verified on 2026-11-16:**
- Both notebooks ran from empty folders with the comparison models on, with no errors: Indonesian 3.4 minutes, English 3.6 minutes.
- All 344 numbers in the text and table outputs of the 24 shared code cells are the same in both runs, and each has 6 figures. Run times and the download report were left out of the comparison.
- The model the Indonesian notebook saves gives the same predictions as the committed one (largest difference 0.0 on 20,000 random inputs).
- The numbers in all 17 Indonesian markdown cells match the English ones.
- The six Indonesian figures were looked at; three labels that ran past the plot were shortened.
- **Not checked:** no Indonesian speaker has read the text, and neither notebook has run inside Colab itself.

**Changed on 2026-11-22:**
- Both notebooks were rebuilt with the new cells (49 and 48). The build's checks passed: every Indonesian code cell is the same program as the English one, and each string has one translation.
- The counts in the 2026-11-16 list above (344 numbers, 24 shared code cells, 17 markdown cells) describe the earlier notebooks. They have not been recounted.
- Both executed copies were regenerated from empty data folders, with no errors. Every decimal number in the outputs of the shared code cells is the same in both languages (309 numbers in 10 cells, compared cell by cell).
- Not checked: the numbers typed into the new markdown cells were not compared one by one with the outputs, and no Indonesian speaker has read the new text.

---

## GEOGLOWS Discharge Experiment (run 2026-11-15)

**Question:** does modelled river discharge add skill to the What-If model?

**Data:** GEOGLOWS v2 retrospective daily discharge, a public Zarr store on AWS (CC BY 4.0; river network from TDX-Hydro, CC BY-SA 4.0). It covers 6,838,900 river reaches from 1940-01-01 to 2026-11-09. It routes ERA5 runoff, so it is not independent of the model's rain and soil inputs: within a basin, its rank correlation with the model's score has a median of 0.84.

**Method** (`scripts/geoglows_discharge.py`, then `scripts/geoglows_experiment.py`, which runs the notebook's own cells so the model and both test sets are the notebook's):
- **Reaches:** up to 4 per basin, chosen among the reaches inside the polygon that drain no more than the basin's own area.
- **Features:** each reach's discharge as a percentile of its own 1999–2026 record, and as a share of its 99th percentile; both averaged over the basin's reaches.
- **Coverage:** 121 of the 123 test basins have such a reach. One of them has constant discharge, so it ranks at chance.
- **Training subset:** 973 random basins outside Indonesia that have discharge (4,061 flood days). Fetching all 10,991 would need roughly 100 GB of download.

**Results on Indonesia** (within-basin ROC AUC; in brackets the difference from the reference model and its 95% interval):

| Score | Satellite 2002–2016 | News 2002–2016 | News 2017–2026 |
|---|---|---|---|
| Notebook model (reference for the next two rows) | 0.787 | 0.781 | 0.765 |
| Discharge alone | 0.759 (−0.028, −0.053 to −0.002) | 0.763 (−0.018, −0.032 to −0.004) | 0.735 (−0.030, −0.042 to −0.018) |
| 0.75 × model + 0.25 × discharge, as percentiles | 0.789 (+0.002, −0.004 to +0.009) | 0.783 (+0.002, −0.001 to +0.005) | 0.764 (−0.000, −0.003 to +0.002) |
| Retrained on the 973 basins without discharge (reference for the next row) | 0.788 | 0.782 | 0.765 |
| Retrained on the 973 basins with discharge | 0.786 (−0.003, −0.015 to +0.010) | 0.780 (−0.002, −0.009 to +0.006) | 0.758 (−0.007, −0.013 to −0.001) |

Re-run on 2026-11-22: every score and the news columns came out the same. The satellite differences are the ones above; they now weight flood days, as Section 5 does. With the 38 dates weighted equally they were −0.020 (−0.046 to +0.006), +0.003 (−0.002 to +0.009) and −0.001 (−0.013 to +0.011).

- **Worldwide, discharge helps a little.** In 5-fold cross-validation on unseen basins, ROC AUC rises from 0.795 to 0.806, by +0.008 to +0.015 in every fold.
- **In Indonesia it does not help** on any of the three tests, alone, blended or as trained features.
- **Reach choice matters but does not change the answer.** A first try with each basin's main river (the reach with the largest drained area inside the polygon) scored lower alone: 0.739, 0.750 and 0.720.
- **Side result:** the model retrained on 973 basins matches the full model in Indonesia, so the number of training basins is not what limits it.

**Decision:** discharge is not added to the model, the notebook or the live site.

**Note of 2026-11-22:** the satellite differences in this table were computed with the notebook's earlier `paired`, which weighted the 38 dates equally. The notebook's `paired` now weights flood days. The script was pointed at the renamed interval helper (`block_ci`) but has not been re-run, so a re-run will print slightly different satellite differences. The news columns are not affected.

---

## Short-Window Rain and Longer Training Experiment (run 2026-11-16)

**Question:** does the model improve with rain over shorter windows, or with more boosting rounds?

**Script:** `scripts/short_rain_experiment.py`. It runs the notebook's cells, so the data, training rows and tests are the notebook's. About 2.5 minutes.
- **New features**, each raw and relative to the basin's 99th percentile: rain on the day itself, rain over 3 days, and the wettest single day of the last 7.
- **Rounds:** up to 1,000 instead of 300, with scikit-learn's early stopping.

**Protocol, fixed before the first run:**
- Variants were compared by 5-fold cross-validation on unseen basins worldwide. Indonesia played no part in the choice.
- Only a variant that beat the notebook's model in every fold went on to the Indonesian tests.
- Adopt only if within-basin ROC AUC on the news record rises by more than 0.01 in both periods.

**Cross-validation on unseen basins** (ROC AUC, mean of 5 folds; the notebook's model scores 0.8150):

| Features | Up to 300 rounds | Up to 1,000 rounds |
|---|---|---|
| Notebook's 12 features | 0.8150 | 0.8161 |
| + 1-day and 3-day rain | 0.8169 | 0.8175 |
| + wettest day of the last 7 | 0.8152 | 0.8156 |
| + all three | 0.8169 | **0.8180** |

- The best variant gains +0.003, by +0.0003 to +0.0044 per fold. It was the only one sent to the Indonesian tests.
- More rounds alone gained +0.001 and tied the notebook's model in one fold, so it did not qualify.

**Indonesian tests of the best variant** (all three features, 389 rounds; differences from the notebook's model with 95% intervals):

| Test | Notebook's model | Best variant |
|---|---|---|
| Satellite, 2002–2016 | 0.787 | 0.781 (by flood date: −0.000, −0.010 to +0.010) |
| News, 2002–2016 | 0.781 | 0.782 (+0.001, −0.001 to +0.004) |
| News, 2017–2026 | 0.765 | 0.766 (+0.001, +0.000 to +0.003) |

**Decision:** the model is not changed. The gain on the news record is +0.001, a tenth of the threshold.

**What this leaves:** more training basins, modelled discharge, shorter rain windows and longer training have now all been tried, and none moves the Indonesian scores. The untested options are the flood labels (training on Groundsource news floods as well as satellite maps) and the rainfall source (ERA5-Land is coarse for tropical storms).

**Notes of 2026-11-22:**
- Training on news floods has since been tried, on a 28 km grid (see "Local Test"): +0.012 and +0.005, not adopted. The rainfall source is the option still untested.
- The satellite difference in the table above (−0.000, −0.010 to +0.010) was computed with the earlier, date-weighted `paired`. The script was re-run on 2026-11-22 with the notebook as it is now: weighting flood days, that difference is −0.006 (−0.014 to +0.003). Every other figure reproduces exactly (cross-validation 0.8150 to 0.8180, the same candidate, 389 rounds, news +0.001 in both periods), so the decision stands.

---

## Live Site: Indonesia Flood What-If (built 2026-11-14)

**What it is:** a static site in `site/` for Cloudflare Pages.
- **Inputs:** search a place or click the map, and pick any date from 1950 to 9 days ahead.
- **Weather:** live from Open-Meteo, called from the visitor's browser with no key and no server. ERA5 is used for dates at least 6 days back; the ECMWF IFS model for recent and future dates. Each 30-day window uses a single source.
- **Sampling:** rain and soil are averaged over up to 9 points on ERA5's 0.25° grid inside the catchment.

**Basins:** 230 of Indonesia's 231 level-6 catchments.
- 123 were tested on DELUGE floods; 107 have no mapped floods.
- One tiny island basin has no land cell nearby and is left out.

**Reference records:** each basin's 1999–2021 record comes from Open-Meteo's public archive on AWS (no account). That is the same data the API serves, so records and live inputs share a source. Earth Engine was not used: the account has no Earth Engine registration.

**Verified:**
- **Live inputs vs DELUGE inputs** (12 basins, 2013; 9 points): r = 0.99 for 7-day rain, 30-day rain and soil.
- **The site's method vs the DELUGE pipeline the model was tested on** (all 123 tested basins, 2002–2016): **same level 92.1%**, median percentile gap 2.1 points.
- **The 416 mapped flood days:** average percentile 0.788 vs 0.791, and 20% vs 20% in the top 5%.
- **ECMWF IFS inputs** (6 basins, 2018): same level 78%.
- **Sea cells:** 66 sample points fell on cells with no ERA5-Land soil value and were dropped or replaced, so no basin requests a point that returns null.
- **JavaScript logic:** inputs, scores and percentiles match Python and scikit-learn on 18 real responses (`tests/whatif.test.mjs`).
- **Browser:** end-to-end prediction works in headless Chromium.

**Changes of 2026-11-22** (built and checked on 2026-11-22; not deployed, so the public site still shows the version of 2026-11-14). Checked in headless Chrome against the live Open-Meteo API, with no console messages:
- Jakarta, 2 February 2007: the unit is Biasa at 41%, and the local line reads 121 mm over 7 days, above 98% of the cell's days, with the note that the unit is large (26,200 km²).
- South Kalimantan, 14 January 2021: Sangat tinggi at 99.7%; local rain 160 mm, above 99.5%.
- Today's date, which uses the IFS source, and a 390 px wide screen: both work.
- `node tests/whatif.test.mjs` passes under Node 24 (8 checks, including the new local-rain one).
- Not exercised in the browser: the search box, the sliders and the light theme.

What changed:
- **Language:** all text in Bahasa Indonesia, with the notebook's terms. The level and method names in the data files stay English, because the scripts read them as keys.
- **News test:** the notes mention the second test (0.781 and 0.765 on news-reported floods). The old note that results after 2016 are unverified goes.
- **"Biasa" is not an all-clear:** 46% of the mapped flood days fell on days the site calls Typical, and the page says so.
- **Local rain line:** next to the unit's level, the 7-day rain on the 0.25° cell at the chosen point and how unusual it is for that cell. The reference is `site/data/cells.json`, written by `scripts/build_cells.py`: 21 quantiles of 7-day rain over 1999–2025 for each of 3,082 cells (316 kB). The level itself stays the unit's, as the Local Test decided.
- **Nested units:** where units overlap, the smallest unit that holds the point is used.
- **Test summary:** `scripts/site_summary.py` copies the notebook's results and the local test's key numbers into `site/data/basins.json` without touching the basin records.
- **Atlas:** the Atlas page is copied to `site/atlas/`, so the companion link works for a reader who cannot open the private artifact.

**Changes of 2026-11-25** (built and checked in headless Chrome against the live Open-Meteo API; not deployed):
- **Redesign:** cleaner layout with a hero, a control card, shortcuts to the 21 well-known floods (one click sets the place and date), a gauge with the percentage, the selected unit coloured by its result on the map, rain bars with a hover readout, a "Main-main dengan skenario" box with a reset button, method notes as cards, and a team section. Animation uses Motion 14.10.1 from jsDelivr, loaded so that the page works the same if the CDN is unreachable; nothing moves under `prefers-reduced-motion`.
- **What each percentage means:** `scripts/level_bands.py` re-runs the notebook's code up to its alert-level table and counts how often floods fell in each band of a unit's days, in the satellite test and both news periods (`data/product_b/level_bands.json`; the run reproduces the stored Elevated reach). `site_summary.py` copies it into `basins.json`, with the places of the well-known floods. Times as often as an average day of the same unit (satellite, news 2002–2016, news 2017–2026):

  | Band | Level | Lift | Share of satellite flood days |
  |---|---|---|---|
  | below 70% | Typical ("zona tenang") | 0.38, 0.45, 0.65 | 26% |
  | 70–80% | Typical | 1.92, 1.34, 1.39 | 19% |
  | 80–95% | Elevated | 2.34, 2.16, 1.81 | 35% |
  | 95–99% | High | 3.31, 4.03, 2.50 | 13% |
  | 99% and up | Very high | 6.01, 6.33, 3.15 | 6% |

  Below 70% floods were rarer than on an average day in all three tests, so the site splits Typical at 70% for its meaning line and scale. The tested level cut-offs (80, 95, 99%) are unchanged.
- **Checks:** Jakarta 2 February 2007 still gives Biasa 41% with local rain 121 mm above 98%; South Kalimantan 14 January 2021 99.7%; Tapanuli 25 November 2025 99.9% (values just under 100% no longer round up to "100,0%"). Search, sliders and reset, flood shortcuts, link parameters, the Atlas link, dark mode, reduced motion and a 390 px screen all work, with no horizontal scroll and no console error except the missing `favicon.ico`. `node tests/whatif.test.mjs` passes 9 checks (the new one ties the bands to the tested levels).

**Still open:**
- **Deployment:** needs the user's Cloudflare login, or a dashboard upload of the zip.
- **Forecast lead:** dates up to 9 days ahead use IFS forecasts, and no forecast has been scored against floods. The only check is the input comparison above (same level 78% of the time, 6 basins, 2018).
- **Map tiles:** OpenStreetMap's own servers allow only light use.

---

## EDA Notebook (built 2026-11-13)

**What it is:** `notebooks/indonesia_flood_eda.ipynb`, ready for Colab, with an executed copy in `..._executed.ipynb`. It follows the 40-item `programmatic-eda` checklist and covers:
- **Part 1:** Caravan + GRDC-Caravan attributes. Caravan's are read from only the first 67 MB of its 29 GB archive.
- **Part 2:** DELUGE floods and weather.
- **Part 3:** Indonesia against both.
- **Part 4:** a findings table (12 findings) and checklist sign-off.

**Verified:** fresh Colab-like environment, 2 cores, empty folder: **3.6 minutes** (3.1 of them downloading about 540 MB), **3.3 GB** peak memory, no errors.

**Notes:**
- 61% of Indonesia's 123 large level-6 flood basins lie outside the gauge data's range, against 84% of land for the Atlas's 6,701 level-9 units. The notebook explains the difference.
- The tropical share of deduplicated gauged basins is 6.4%. The Atlas now says "about 6%" (it said 7% when duplicates were counted).

---

## How to Run

On Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`, and set `PYTHONUTF8=1` first so files are read as UTF-8.

```bash
cd caravan
./scripts/fetch_caravan.sh data/parts                       # Caravan, resumable, ~4 h
URL=https://zenodo.org/api/records/15349031/files/GRDC_Caravan_extension_csv.zip/content \
  SIZE=8842746230 P=4 ./scripts/fetch_caravan.sh data/grdc_parts   # GRDC-Caravan
python3 scripts/zip_fetch.py <zip-url> '<glob>' <out_dir>   # read single members of a remote zip
./scripts/extract_prefix.sh                                 # safe mid-download
python3 scripts/build_tables.py                             # data/tables/*.csv (one row per basin)
./scripts/run_skills.sh                                     # outputs/skills/*.txt
cat data/parts/0* | md5sum                                  # expect ede5b507bd7e7ab9558d8ab1cedf65b1
# Indonesia (project venv: uv venv .venv && uv pip install pandas pyarrow shapely pyogrio scikit-learn rasterio)
python3 scripts/zip_fetch.py https://ndownloader.figshare.com/files/20087237 \
  'BasinATLAS_v10_shp/BasinATLAS_v10_lev0[69].*' data/hydroatlas    # BasinATLAS L6+L9 only
.venv/bin/python scripts/indonesia_basins.py                # clip to Indonesia, join DELUGE floods
.venv/bin/python scripts/product_a_data.py                  # scores, calibration, population -> data/product_a/
python3 scripts/build_product_a.py                          # product_a/index.html (+ offline .html)
# Flood What-If (product B)
.venv/bin/python scripts/build_notebook.py data/product_b/idn_labels.json   # notebooks/indonesia_flood_whatif.ipynb (embeds data/product_b/groundsource_idn.json and known_floods.json)
.venv/bin/python scripts/build_notebook.py data/product_b/idn_labels.json --id   # notebooks/indonesia_flood_whatif_id.ipynb (text in scripts/notebook_id.py, checked against the English)
# Second test set (Groundsource news floods); <whatif data> is the folder the notebook downloaded DELUGE into
python3 scripts/fetch_ranges.py https://zenodo.org/api/records/18647054/files/groundsource_2026.parquet/content \
  data/groundsource/groundsource_2026.parquet cd1b5de6508f7aad8e1d1d0dd4cecea6      # 667 MB, parallel range requests
.venv/bin/python scripts/groundsource_extract.py data/groundsource/groundsource_2026.parquet <whatif data> data/product_b/groundsource_idn.json
# GEOGLOWS discharge experiment (about 11 GB of download and 15 minutes for 1,000 training basins)
python3 scripts/fetch_ranges.py https://geoglows-v2.s3.us-west-2.amazonaws.com/tables/v2-model-table.parquet data/geoglows/v2-model-table.parquet
python3 scripts/fetch_ranges.py https://geoglows-v2.s3.us-west-2.amazonaws.com/tables/package-metadata-table.parquet data/geoglows/package-metadata-table.parquet
.venv/bin/python scripts/geoglows_discharge.py <whatif data> data/geoglows data/geoglows/discharge_1000.npz 1000 4
WHATIF_DATA=<whatif data> .venv/bin/python scripts/geoglows_experiment.py data/geoglows/discharge_1000.npz
WHATIF_DATA=<whatif data> .venv/bin/python scripts/short_rain_experiment.py   # short-window rain and longer training (about 3 minutes)
# Local test on a 28 km grid, in the order the scripts run (needs: uv pip install omfiles s3fs)
.venv/bin/python scripts/cell_events.py data/groundsource/groundsource_2026.parquet <whatif data> data/cells/idn_events.parquet   # news floods in Indonesia as points
.venv/bin/python scripts/cell_history.py                    # daily ERA5 rain for every 0.25-degree cell, Open-Meteo's public AWS archive -> data/cells/rain.npy (about 16 minutes; reads the country outline from data/whatif)
.venv/bin/python scripts/build_cells.py                     # site/data/cells.json (7-day rain quantiles per cell) and local rain percentiles in data/product_b/known_floods.json; run before build_notebook.py
WHATIF_DATA=<whatif data> .venv/bin/python scripts/cell_experiment.py --train   # after build_notebook.py: unit score vs local rain vs a model trained on news floods -> data/product_b/cell_test.json (about 5 minutes)
WHATIF_DATA=data/product_b jupyter nbconvert --execute --to notebook notebooks/indonesia_flood_whatif.ipynb   # or run in Colab
python3 scripts/export_whatif_model.py data/product_b data/product_b   # same scikit-learn version as training
python3 scripts/build_product_b.py                          # product_b/index.html (+ offline .html)
.venv/bin/python scripts/build_eda_notebook.py data/product_b/idn_labels.json   # notebooks/indonesia_flood_eda.ipynb
# Live site (Cloudflare Pages, static): site/ is the deploy folder; dist/indonesia-flood-whatif-site.zip for upload
.venv/bin/python scripts/build_site.py                      # base site data: model, catchment outlines, sample points
.venv/bin/python scripts/openmeteo_history.py               # point histories 1999-2021, Open-Meteo's public AWS archive (no account)
.venv/bin/python scripts/fix_sea_points.py                  # replace sample points on sea cells (no soil value)
.venv/bin/python scripts/extend_history.py                  # history for every remaining point
<colab-like venv>/bin/python scripts/basin_history.py <acceptance test2_ifs.csv>   # records, check vs DELUGE, write site/data
python3 scripts/site_summary.py                             # after the English notebook wrote whatif_meta.json and cell_experiment.py ran: refresh the test summary in site/data/basins.json
node tests/whatif.test.mjs                                  # site logic vs Python on real Open-Meteo responses
```

---

## Original Plan (2026-11-13): Not Carried Out

Everything below this heading is the plan this file started with, kept as it was written. It describes a different study: train a reference LSTM on Caravan, treat GRDC-Caravan's new basins as the out-of-coverage world, and measure how much skill new gauge coverage adds and whether coverage metrics predict that gain.

**What was done:** the two downloads and their integrity checks (step 1), and the data-quality audit of both datasets (step 4, except the gap-versus-flood check). The Indonesia work above grew out of it.

**What was not done:** steps 2, 3 and 5 to 9. No deduplicated basin groups were built, no reference model was trained, and no expansion experiment was run. So the plan's central question, whether distance from the training data predicts lower skill, is untested. The Atlas measures that distance for Indonesia; nothing here shows what it costs.

**How to read the rest:** statuses, milestones and dates in these sections are as of 2026-11-13. The audit findings in "Sanity Check of Option 3" still hold.

### Business Question

> Open streamflow data covers a narrow, mostly North American slice of the world's climates. As a result, global ML flood models are least tested exactly where warnings are most needed. **When open coverage expands into regions the training data doesn't represent, how much prediction skill does it actually add there? And can coverage metrics predict that gain in advance?**

### Why a Coverage Framing, and Where It Sits

**The gap is measurable in the data.** Base Caravan has 0 basins in Africa or Asia, and 75% of its basins are North American (details below).

**The descriptive version is already done.** Nearing et al., *What Fraction of the World's Watersheds are Ungauged?* (2026, submitted; code and non-proprietary results on Zenodo 24168448, Apache 2.0) covers:
- coverage and out-of-distribution (OOD) scores for 964,084 HydroBASINS level-12 watersheds;
- a headline figure: **91.5% of global watershed land area is effectively ungauged** when using only open compilations (Caravan + EStreams);
- a `SkillPredictor` meta-model that projects skill worldwide;
- gauge-siting gains predicted by that meta-model.

**So don't redo "what fraction is ungauged".**

**The open niche.** In their v2.1.0 code, gauge-value and siting gains come from the `SkillPredictor`. Adding the 5,356 GRDC-Caravan gauges updates only coverage features and meta-model inference. We found no step that retrains the streamflow model on data from the added gauges. (This is judged from module docstrings; the manuscript isn't public.) GRDC-Caravan is a real, open expansion, so the *realized* gain can be measured, and the predicted gain checked against it.

### Sanity Check of Option 3 (verified 2026-11-13)

| Claim in the earlier report | What the data says | Consequence |
|---|---|---|
| Caravan, CC BY 4.0 | The record licence is CC BY 4.0 (Zenodo 15530022, v1.6, 2025-05-27). By source: LamaH is **CC BY-SA 4.0**, CAMELS-GB is **OGL v3**, and the other five sources are CC BY 4.0 | Fine for non-commercial use. Data derived from LamaH must stay share-alike |
| 6,830 catchments | 6,830 was the v1.0 (paper) count. v1.4 added 9,130 basins outside the original 100–2,000 km² window, and v1.6 moved to CAMELS-AUS v2 (222 → 561). v1.6 has **16,299**: hysets 12,162, camelsbr 870, lamah 859, camels 671, camelsgb 671, camelsaus 561, camelscl 505 | Cite v1.6 counts. 75% of basins are North American |
| A published baseline exists | **No Caravan-native held-out-basin baseline number was found.** Nearing et al. 2024's training gauge set is unverified (a secondary source says 5,680 gauges) | Our own reference model (step 5) becomes the baseline |
| Nearing et al. 2024: 5-day-lead reliability in ungauged basins | Base Caravan holds only **ERA5-Land reanalysis** (39 vars, 1951–2023) and **no forecast forcings** | Work in the *simulation* setting. Forecast lead time (Caravan MultiMet, CC BY 4.0) is out of scope |
| Global relevance for SDGs | Base Caravan has **0 basins in Africa or Asia**. GRDC-Caravan v0.6 (Zenodo 15349031, CC BY 4.0; "data remain property of the owner", per-country terms in `LicensesCaravan.xlsx`) adds 5,356 basins in 25 countries:<br>• Africa: **494** (South Africa 434, Namibia 51, Liberia 9)<br>• Asia: Israel 8<br>• **1,674 duplicate Caravan basins** (<2 km, area ±10%), leaving **3,682 new**<br>• of those, **1,612 (43.8%) lie outside Caravan's climate coverage** | The expansion is real, but it reaches southern Africa, the Nordics, Iberia, the Caribbean, Argentina and New Zealand. It doesn't reach West/East Africa or South/Southeast Asia, so claims must name those regions |
| Open problem: rare floods | Still open. Streamflow gaps may cluster on flood days (assumption #5) | Score flood events only on days with valid data, and report gap rates |

Data-quality and coverage findings (outputs in `outputs/skills/` and `data/tables/`):
- **Duplicates (most important):**
  - 641 of 671 CAMELS-US gauge IDs also appear in HYSETS, with a median area ratio of 0.995. The changelog doesn't mention this, and 455 of these pairs fall inside the original 100–2,000 km² window, so the v1.4 additions don't explain it.
  - Across Caravan sources, 526 groups of near-duplicate basins exist (same location to 0.01°, area within 5%). Within sources, 30 gauges share exact coordinates.
  - 1,674 GRDC-Caravan basins duplicate Caravan ones.
  - Any held-out set must exclude all of these.
- **Coverage preview** (`data/tables/grdc_coverage.csv`):
  - Metric: for each GRDC basin, the distance to its nearest Caravan basin in 8 standardised attributes (FAO-PM aridity and PET, `p_mean`, `frac_snow`, seasonality, high-precipitation frequency, low-precipitation duration, log area). A basin counts as *outside* when that distance exceeds Caravan's own 95th-percentile nearest-neighbour distance (0.58).
  - Share outside: Namibia 100%, Jamaica and Puerto Rico 100%, Estonia 96%, Norway 86%, Spain 75%, South Africa 56%, US and Canada 22–25%.
  - Step 3 replaces this preview with the paper's IsolationForest + One-Class SVM + LOF ensemble on HydroATLAS attributes.
- **Implausible PET:** ERA5-Land PET averages above 10 mm/day in 8,248 basins. Use the FAO-PM variants instead.
- **GRDC-Caravan audit** (all 5,356 basins; `outputs/skills_grdc/`):
  - Downloaded and verified (md5 matches); every series has attributes and vice versa; no negative flows.
  - Records run longer than Caravan's: median 50 years valid, files of 26,801 days.
  - 11% of days have zero flow on average, so many rivers are intermittent.
  - Rule failures:
    - 612 basins with >20% gaps within their record span
    - 253 basins with under 10 years of valid flow (Canada 112)
    - 41 groups of gauges sharing exact coordinates
    - 4 basins with impossible mean flow (`GRDC_3666505` Brazil 388 mm/day, `GRDC_6228820` Spain 42 mm/day; probably area errors). Exclude them
  - **248 basins with runoff above precipitation** (Norway 76, Canada 38, New Zealand 27, Iceland, the Alps). This is ERA5-Land undercatch in mountains and high latitudes, and it **confounds the coverage question** (assumption #13).
  - Licences per country (`LicensesCaravan.xlsx`):
    - Brazil: CC BY-ND
    - Czech Republic: CC BY-NC-ND
    - Belgium: non-commercial
    - South Africa, Namibia and Liberia: "free to use" by personal communication only
    - Use for non-commercial research, but don't redistribute derived data from these countries.
- **Full Caravan audit** (all 16,299 basins; scorecard 6.2/10, CONDITIONAL, in `outputs/quality_scorecard.md`; summary in `outputs/eda_findings_summary.md`):
  - Clean: gauge IDs unique; no attribute nulls; 0 orphans in either direction; no negative flows; every file the expected length (26,662 days; CAMELS-AUS v2 27,027).
  - **4,543 basins (28%) have under 10 years of valid flow**, 4,425 of them HYSETS, whose median record ends in **2004**.
  - 1,905 basins have >20% gaps within their record span.
  - **794 have runoff above precipitation** (HYSETS 522, CAMELS-GB 102, CAMELS-CL 68).
  - **8 have impossible mean flow** (runoff 9–353× precipitation, e.g. `hysets_02176720` at 1,142 mm/day). Exclude them.
  - 1,219 have >50% zero-flow days (intermittent or ice-affected).
  - Basins left with ≥10 valid years, runoff ratio ≤ 1 and plausible flow: **11,189 of 16,299**, before deduplication.
- **Redundant attributes:** seven attribute pairs have Spearman |ρ| ≥ 0.8.

### Sub-Questions and Sequencing

| # | Sub-question | Dependencies | Est. hours | Status |
|---|---|---|---|---|
| 1 | Are both downloads complete and intact? Caravan md5 `ede5b507bd7e7ab9558d8ab1cedf65b1`, GRDC-Caravan md5 `2689c2bff8807f53c3de127827a3cd16` | Downloads (~4 h unattended) | 1h | **Done** (both md5 match; extracted) |
| 2 | Deduplicate and group: CAMELS-US vs HYSETS (641), GRDC vs Caravan (1,674), near-duplicate and nested basins → `group_id`; each group stays in one fold | 1 | 3h | Pending |
| 3 | Coverage metrics per basin: kNN distance (preview done), plus the OOD ensemble (IsolationForest, OCSVM, LOF) on HydroATLAS attributes, following the paper's `1_anomaly_scores.py` | 2 | 3h | Pending |
| 4 | Record profile and data-quality audit on all basins (`build_tables.py`, `run_skills.sh`). Also: do gaps cluster on flood days (#5)? | 1 | 3h | **Audit done** (both datasets); gap-vs-flood check pending |
| 5 | Reference model: LSTM with static attributes on deduplicated Caravan (ERA5-Land, simulation), k-fold by basin group → skill inside coverage | 2 | 6h | Pending |
| 6 | Skill-vs-coverage curve: run the reference model on the 3,682 new GRDC basins as ungauged. Plot NSE, KGE and flood hit/false-alarm rates (1-, 2- and 5-year levels) against coverage distance and region | 3, 5 | 4h | Pending |
| 7 | Realized value of coverage: freeze an out-of-coverage test set (e.g. half of Namibia + South Africa, half of the Nordics). Add N ∈ {50, 200, 800, all} other GRDC basins, chosen randomly, by maximum OOD (the paper's representativeness bucket), by k-center diversity, or region-balanced. Retrain; 3 seeds | 6 | 14h + GPU | Pending |
| 8 | Predicted vs realized: fit a coverage-based skill predictor (random forest on coverage + attributes, like the paper's `SkillPredictor`) on Caravan CV, then test it against the realized skill and gains from steps 6–7 | 6, 7 | 4h | Pending |
| 9 | Write-up: which expansions pay off, and how far skill predictors can be trusted outside coverage | 8 | 4h | Pending |

**Total estimated effort:** 42 hours
**Buffer (15%):** 6 hours
**Revised estimate:** 48 hours (about 6 working days), plus unattended download and GPU time

### Data Plan

| Data needed | Source | Availability | Confirmed by |
|---|---|---|---|
| Caravan v1.6 CSV (attributes, licences, ERA5-Land forcings, streamflow) | Zenodo 15530022, 28.95 GB | Downloaded, md5 verified, extracted to `data/raw` (91 GB) | 2026-11-13 |
| GRDC-Caravan v0.6 CSV (expansion pool and out-of-coverage test) | Zenodo 15349031, 8.84 GB zip, CC BY 4.0 + per-country terms | Downloaded, md5 verified, extracted to `data/grdc` (31 GB) | 2026-11-13 |
| Nearing et al. 2026 code + non-proprietary results | Zenodo 24168448, Apache 2.0, 10 MB | Read; re-download into the project when used | 2026-11-13 |
| Catchment shapefiles (nesting, maps) | Caravan (`data/raw/Caravan-csv/shapefiles/`) and GRDC (`shapefiles/grdc/`) | Present | 2026-11-13 |
| Python: scikit-learn (OOD ensemble, random forest), PyTorch/NeuralHydrology (LSTM) | uv venv | Not installed; GPU is an RTX 5080 (16 GB) | 2026-11-13 |

### Approach Summary

1. **Setting:** simulation, driven by ERA5-Land forcings with no forecasts.
2. **Coverage:** a basin's distance from the training basins in attribute space. River-network coverage can be added later.
3. **Train and test:** train on deduplicated Caravan. Treat GRDC-Caravan's 3,682 new basins as the out-of-coverage world, and measure how skill decays with coverage distance.
4. **Expansion experiment:** add real GRDC data using different selection strategies, and measure the realized gain on fixed held-out out-of-coverage basins.
5. **Check the predictions:** test whether coverage-based skill predictors anticipate those gains.

The ML content is domain-shift evaluation, data acquisition (coreset/active-learning-style selection), and skill meta-modelling.

### Skill Map (data-analytics-skills → this project)

| Skill | Verdict | How it's used here |
|---|---|---|
| programmatic-eda | **Use** | All 5 scripts on `attributes.csv` (grain: one basin) |
| data-quality-audit | **Use** | Duplicate, referential-integrity (both directions) and range checks with physical rules. `freshness_check` and `null_counter` are skipped: this is an archive, and `null_profiler` already covers nulls |
| analysis-planning | **Use** | This file |
| analysis-qa-checklist | **Use** | `qa_runner` on derived tables; checklist before sharing results |
| analysis-assumptions-log | **Adapt** | `assumptions.json`. The tracker script needs `skill_main.py` because it never calls `main()` |
| segmentation-analysis | **Adapt** | Profiles attributes by source and region. The script has no k-means despite SKILL.md; it needs `skill_main.py` |
| time-series-analysis | **Adapt, partially** | `ts_analyzer` only as a per-basin sanity check, via `skill_main.py`. **Do not follow** its ARIMA + 20% temporal holdout + MAPE recipe: that measures gauged skill, and MAPE breaks on zero flows (#6, #8). The script also doesn't implement the ADF test, decomposition or ARIMA that SKILL.md promises, and its global z-score "anomalies" are just seasonal snowmelt peaks |
| data-catalog-entry, methodology-explainer, peer-review-template, visualization-builder | **Later** | For write-up. `catalog_extractor` and `chart_builder` are demo-only; matplotlib isn't installed |
| query-validation, sql-to-business-logic, semantic-model-builder, schema-mapper, metric-reconciliation, ab-test, business-metrics, cohort, funnel, root-cause, impact-quantification, dashboard-spec, exec-summary, insight-synthesis, narrative, stakeholder-gathering, translator, context-packager, retrospective | **Skip** | Built for SQL and business analytics; no fit for this question |

**Repo defect to know about:** 12 of the 38 scripts never call `main()`. Run directly, they ignore every flag and print demo data with exit code 0 (verified with a nonsense flag):
- assumptions_tracker
- catalog_extractor
- reconcile_metrics
- schema_compare
- sql_explainer
- ab_test_analyzer
- saas_metrics
- funnel_analyzer
- drilldown_analyzer
- segmentation_runner
- ts_analyzer
- chart_builder

Run them through `scripts/skill_main.py`. Also, `value_range_validator` swallows comparison errors as "0 violations", so string-range rules can pass silently.

### Risks and Dependencies

| Risk / Dependency | Probability | Timeline impact | Mitigation |
|---|---|---|---|
| Overlap with Nearing et al. 2026 (submitted, Google/ECMWF) | High | Reduces novelty if we drift into global mapping | Position this work as an independent *realized-gain* test of their *predicted* gains; cite them and reuse their open code; leave global mapping and exposure to them |
| Out-of-coverage test sets are small and regional (Africa = 494, mostly South Africa) | High | Weaker claims | Report per region with confidence intervals. Say "southern Africa", not "Africa" |
| ~48 retraining runs (4 strategies × 4 N × 3 seeds) | Medium | +2–3 days | RTX 5080; smaller LSTM, shorter training period, early stopping; drop a strategy if needed |
| Duplicate and nested basins leak into held-out sets | High if ignored | Invalidates results | Step 2 before any modelling (#3, #9) |
| GRDC per-country licence terms | Low for non-commercial use | None | Read `LicensesCaravan.xlsx` before redistributing anything derived |
| Zenodo throttles to ~0.4 MB/s per connection | Medium | +1 day | Resumable `fetch_caravan.sh`; verify md5 before extracting |

### Milestones

| Milestone | Target date | Status |
|---|---|---|
| Requirements confirmed | 2026-11-14 | **Proposed, needs your decision:** coverage framing above, simulation setting, GRDC-Caravan as both expansion pool and out-of-coverage test |
| Data access confirmed | 2026-11-13 | **Done:** both datasets verified, extracted and audited |
| Coverage + skill-decay results (steps 2–6) | 2026-11-21 | |
| Expansion experiment + predicted vs realized (steps 7–8) | 2026-12-02 | |
| Final delivery | 2026-12-04 | |

### Out of Scope

- Global "fraction ungauged" mapping across HydroBASINS (done by Nearing et al. 2026)
- Population flood exposure (their exposure layer is proprietary Fathom data)
- Operational lead-time forecasting (MultiMet) and inundation mapping
- Redistributing derived data without honouring the LamaH share-alike, OGL and GRDC per-country terms

*Scope changes require requestor sign-off and a revised delivery date.*
