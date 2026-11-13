# Cross-cutting and multi-SDG ML: benchmark ecosystems and open problems (SDG 9, 16, 17, indicator data gaps/nowcasting, SDG interlinkages)

Scope: multi-SDG benchmark suites and open data ecosystems, plus concrete open ML problems for SDG 9 (infrastructure), SDG 16 (conflict, information integrity), SDG 17 (data/indicator monitoring, policy coherence), indicator nowcasting/imputation and SDG interlinkages. Licence pages and APIs were checked on 13 Nov 2026. Licence flags used below: **OPEN** (CC BY, CC0, CDLA-Permissive, MIT, Apache), **SHARE-ALIKE** (CC BY-SA, ODbL), **NON-COMMERCIAL** (CC BY-NC), **GATED** (registration or application needed), **RESTRICTIVE** (ML use barred or tightly limited), **UNCLEAR** (no explicit licence found).

## Q1. Which curated multi-SDG benchmark suites and open data ecosystems exist, and what are their access/licence terms?

### Takeaway
No single benchmark spans SDGs 9, 16 and 17: SustainBench (15 tasks, 7 SDGs, CC-BY-SA 4.0 data) and GEO-Bench-2 (19 Earth-observation datasets, permissive licence) cover poverty, agriculture, health and land, so cross-cutting work has to assemble UCDP/VIEWS (CC BY 4.0) for SDG 16, Microsoft roads (ODbL) and buildings (CDLA-Permissive-2.0) for SDG 9, OSDG-CD (CC BY 4.0) for SDG text, and World Bank (CC BY 4.0 default) plus UN SDG API (no explicit licence found) indicator panels. ACLED is not an open benchmark source: its EULA (updated 1 Nov 2026) states users "shall not use Content, in whole or in part, to train, test, develop, or improve any machine learning model".

### Cited Findings

#### SustainBench (Stanford SustainLab). Licence flag: SHARE-ALIKE (data), OPEN (code)
- Paper: C. Yeh, C. Meng, S. Wang, A. Driscoll, E. Rozi, P. Liu, J. Lee, M. Burke, D. Lobell, S. Ermon, "SustainBench: Benchmarks for Monitoring the Sustainable Development Goals with Machine Learning", NeurIPS 2021 Datasets and Benchmarks Track (Round 2), https://openreview.net/forum?id=5HR3vCylqD — [SustainBench site](https://sustainlab-group.github.io/sustainbench/)
- The abstract describes "a collection of 15 benchmark tasks across 7 SDGs", covering economic development, agriculture, health, education, water and sanitation, climate action and life on land. "Datasets for 11 of the 15 tasks are released publicly for the first time." — [arXiv 2111.04724](https://arxiv.org/abs/2111.04724)
- The motivation is a data-gap argument: "Progress toward the United Nations Sustainable Development Goals (SDGs) has been hindered by a lack of data on key environmental and socioeconomic indicators, which historically have come from ground surveys with sparse temporal and spatial coverage." — [arXiv 2111.04724](https://arxiv.org/abs/2111.04724)
- Task pages on the website: SDG 1 (change in poverty over time); SDG 2 (crop type mapping for Ghana/South Sudan and for Kenya, crop yield prediction, field delineation, weakly supervised cropland segmentation); SDG 13 (brick kiln classification); SDG 15 (out-of-domain land cover classification, representation learning for land cover). The DHS-survey-based tasks (1A, 3A, 3B, 4A, 6A, 6B) are documented on a separate datasets page. — [SustainBench site](https://sustainlab-group.github.io/sustainbench/); [GitHub](https://github.com/sustainlab-group/sustainbench)
- Licences: code is MIT and the raw data is "released under a CC-BY-SA 4.0 license". Raw and processed data are downloaded from a Google Drive folder linked in the README. The README mentions no leaderboard. — [GitHub](https://github.com/sustainlab-group/sustainbench)

#### GEO-Bench, superseded by GEO-Bench-2 (Earth-observation foundation-model benchmarks). Licence flag: OPEN (code and benchmark); per-dataset licences not verified
- GEO-Bench ("GEO-Bench: Toward Foundation Models for Earth Monitoring", arXiv:2306.03831): code is Apache-2.0. Data downloads automatically from https://huggingface.co/datasets/recursix/geo-bench-1.0, and the repo ships baseline classification and segmentation results. The README says: "We recommend using GEO-Bench-2 instead of this benchmark." — [GitHub ServiceNow/geo-bench](https://github.com/ServiceNow/geo-bench)
- GEO-Bench-2 is the successor from the AI Alliance with IBM, ServiceNow and TUM. It adds multi-modal and multi-temporal tasks, band-ordering and normalisation control, and lat/lon for most datasets. — [GitHub ServiceNow/geo-bench](https://github.com/ServiceNow/geo-bench)
- GEO-Bench-2 (Simumba, Lehmann, Fraccaro et al.; v1 19 Nov 2025, v2 2 Feb 2026) has 19 datasets across classification, segmentation, regression, object detection and instance segmentation. Datasets that share resolution, bands or temporality are grouped into "capability" groups for ranking. Code, data and leaderboard are public under a permissive licence. Findings:
  - "no single model dominates across all tasks".
  - Models pretrained on natural images (ConvNext ImageNet, DINO V3) do best on high-resolution tasks.
  - EO-specific models (TerraMind, Prithvi, Clay) do better on multispectral tasks such as agriculture and disaster response.
  — [arXiv 2511.15658](https://arxiv.org/abs/2511.15658)
- The leaderboard is a Hugging Face Space (aialliance/GEO-Bench-2-Leaderboard) and the data is a Hugging Face collection (aialliance/geo-bench-2). Zero-shot evaluation of vision-language models sits in a separate GEO-Bench-VLM benchmark. — [GEO-Bench-2 site](https://the-ai-alliance.github.io/GEO-Bench-2/)

#### Microsoft open geospatial data (AI for Good Lab / Bing Maps), relevant to SDG 9 and 11
- The AI for Good Lab "Open Source" page says "Open Source empowers AI for Good Lab's research tools, data, and code…". Its catalogue loads dynamically, so it could not be enumerated. — [AI for Good Lab Open Source](https://microsoft.github.io/aiforgoodlab)
- **Global ML Building Footprints. Licence flag: OPEN.** The README states: "This data is licensed by Microsoft under the CDLA Permissive 2.0".
  - Size: the intro says about 1.4B buildings, but the page conflicts with itself (the FAQ cites 999M polygons; a 2023 update cites 1.2B).
  - Coverage: 225 regions and 30,340 tiles after the 13 Aug 2026 refresh. Imagery is Bing Maps 2014–2024 (Maxar, Airbus, IGN France) plus Vexcel 2021–2025.
  - Precision/recall by region on the evaluation set: Africa 94.4%/70.9%, Europe 94.3%/85.9%, South Asia 94.8%/76.7%, South America 95.4%/78.0%.
  - Stated limitations: "not perfect, particularly in dense urban areas". Areas with low detection probability (roughly, far from roads and population centres) were filtered out.
  - Hosting moved in July 2026; the data is also on Planetary Computer.
  — [GitHub microsoft/GlobalMLBuildingFootprints](https://github.com/microsoft/GlobalMLBuildingFootprints)
- **Road Detections. Licence flag: SHARE-ALIKE (ODbL).** Licence: "Open Data Commons Open Database License (ODbL)".
  - Size and model: 54.2M km of roads detected worldwide, from Bing Maps imagery (incl. Maxar, Airbus). The model is a UNet/ResNet CNN trained on about 20,000 labelled 1088×1088 images at 100 cm/pixel.
  - Quality: pixel precision 85.24% and recall 82.81%; APLS precision 87.53% and recall 79.33%; about 95% precision after the full conflation/QC pipeline.
  - The only road attribute besides geometry is "WidthMeters" (no surface type).
  - Data is split into 18 regional files plus a World file, at https://usaminedroads.z19.web.core.windows.net/drops/2025.04.28/.
  — [GitHub microsoft/RoadDetections](https://github.com/microsoft/RoadDetections)

#### UN Global SDG Indicators Database and SDG API (SDG 17 monitoring backbone). Licence flag: UNCLEAR
- The v5 REST API is live. `GET https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Goal/List` returned the goal list, and `Target/List?includechildren=true` returned 169 targets with their indicators and series (queried 13 Nov 2026). — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
- The older UNSD API page (last updated Jan 2018) lists https://unstats.un.org/SDGAPI/swagger/ with the warning "this is TEST API, the data is for testing purposes and might contain errors, still under development". On terms it only says "for terms of usage, please consult each respective API"; no SDG-specific licence is given. — [UNSD API page](https://unstats.un.org/unsd/api/)
- The general UN website Terms of Use allow users to "download and copy the information, documents and materials" only "for the User's personal, non-commercial use, without any right to resell or redistribute them or to compile or create derivative works therefrom". These terms are "subject to more specific restrictions that may apply to specific Material" and do not mention statistical databases. — [UN Terms of Use](https://www.un.org/en/about-us/terms-of-use)

#### VIEWS 2023/24 Prediction Challenge (SDG 16 conflict forecasting). Licence flag: OPEN target data (UCDP CC BY 4.0); challenge replication data licence UNCLEAR
- Hegre et al. (74 authors; arXiv 2407.11045, July 2024): "The 2023/24 VIEWS Prediction Challenge: Predicting the Number of Fatalities in Armed Conflict, with Uncertainty".
  - Task: probabilistic forecasts of state-based conflict fatalities at country-month (global) and PRIO-GRID-month (Africa and Middle East) levels.
  - Scoring: CRPS, with IGN and MIS as secondary metrics.
  - Participation: 24 contributions from 13 teams.
  (Full task details are under P1 in Q2.) — [arXiv 2407.11045 (HTML)](https://arxiv.org/html/2407.11045v1)
- The paper says the challenge data are at viewsforecasting.org/research/prediction-challenge-2023. That URL returned HTTP 404 on 13 Nov 2026. — [arXiv 2407.11045](https://arxiv.org/abs/2407.11045)
- Evaluation code (CRPS/IGN/MIS scoring, ensembles, benchmarks folder) is at prio-data/prediction_competition_2023. Per the README, "The replication data, including all participant submissions and benchmark models, is available on our Dropbox". No licence is shown for code or data, and pgm-level evaluation needs "at least 32Gb RAM". The challenge format is referenced at viewsforecasting.org/prediction-competition-2/. — [GitHub prio-data/prediction_competition_2023](https://github.com/prio-data/prediction_competition_2023)

#### UCDP (target data for conflict ML). Licence flag: OPEN
- "All datasets are free of charge and licensed under CC BY 4.0"; users may "use and redistribute them provided you cite the relevant publications". Latest releases: UCDP GED Global v26.1 (1989–2025) and the Candidate Events dataset v26.0.9 (Jan–Sep 2026), which is "published at a monthly release cycle". — [UCDP downloads](https://ucdp.uu.se/downloads/)

#### ACLED (conflict event data). Licence flag: RESTRICTIVE, not open
- The EULA page says "Last Updated: November 1, 2026" (effective 01 Nov 2026). Its terms bear directly on ML use:
  - Section 7.1: "Users shall not use Content, in whole or in part, to train, test, develop, or improve any machine learning model." Section 7.1 also bars use as training data, embeddings or knowledge-base input without ACLED's prior written consent. It was not confirmed whether that consent carve-out also covers the first sentence.
  - Section 3.1: the licence covers "non-commercial purposes" only.
  - Section 1.2: "Commercial entities may not access or use the Content and/or Platforms without first obtaining a corporate license", and governmental and multilateral bodies "require a public-sector license".
  - Section 3.3: users may not give others direct access to Licensed Content (Derivative Materials excepted).
  — [ACLED EULA](https://acleddata.com/eula)

#### OSDG Community Dataset (OSDG-CD) for SDG text labelling. Licence flag: OPEN
- Latest version 2024.04 (DOI 10.5281/zenodo.11441197), licensed "Creative Commons Attribution 4.0 International".
  - Labelling: volunteers accept or reject a suggested SDG label (usually taken from the source document). Each text gets up to 9 volunteers and at least 3, and is validated against only one SDG label.
  - Agreement score = |positives − negatives| / (positives + negatives).
  - Sources: more than 3,000 texts come from UN-related sources that already carry SDG labels. Texts average about 90 words.
  — [Zenodo record 11441197](https://zenodo.org/records/11441197)
- Own count of `osdg-community-data-v2024-04-01.csv` (30.2 MB, TAB-delimited despite the .csv name; columns doi, text_id, text, sdg, labels_negative, labels_positive, agreement), downloaded from that record on 13 Nov 2026:
  - **43,025 rows.**
  - **Labels cover SDGs 1–16 only; SDG 17 does not appear.** Class sizes range from 1,108 (SDG 12) and 1,141 (SDG 14) up to 5,451 (SDG 16).
  - Votes: 35,626 rows have more accepting than rejecting votes. 25,072 rows have agreement ≥ 0.6, and 15,738 have agreement = 1.
  — [Zenodo record 11441197](https://zenodo.org/records/11441197)
- The earlier v2021.09 had 32,120 excerpts, also under CC BY 4.0. — [Zenodo record 5550238](https://zenodo.org/records/5550238)
- OSDG 2.0 (Pukelis et al., arXiv 2022) is an open-source tool that identifies "SDG-relevant content in any text", supporting 15 languages. — [arXiv 2211.11252](https://arxiv.org/abs/2211.11252)

#### World Bank Data Catalog (WDI and similar country-year panels). Licence flag: OPEN by default; GATED for microdata
- "CC-BY 4.0, with the additional terms below, is the default license for all Datasets produced by the World Bank itself". The catalogue also uses:
  - ODbL "when required to do so by the original data provider";
  - a Microdata Research License for most microdata, with tiers for direct access, public use (registration required) and licensed (application required);
  - "License Specified Externally" and custom licences for third-party data.
  — [World Bank Data Catalog licences](https://datacatalog.worldbank.org/public-licenses)

#### HDX (Humanitarian Data Exchange). Licence flag: mixed, check per dataset
- HDX's CKAN `license_list` offers these licences: CC BY-IGO, CC BY, CC BY-SA, ODC-ODbL, ODC-BY, ODC-PDDL, Public Domain/CC0, "Multiple Licenses" and "Other" (queried 13 Nov 2026). — [HDX license_list API](https://data.humdata.org/api/3/action/license_list)

### Inferences
- The seven SustainBench SDGs map from the abstract's themes to SDGs 1, 2, 3, 4, 6, 13 and 15. On that reading SustainBench has no SDG 9, 16 or 17 task, so cross-cutting SDG 9/16/17 work has to assemble its own benchmarks from UCDP/VIEWS, Microsoft and OSM roads, OSDG-CD, the UN SDG API and World Bank panels.
- GEO-Bench-2 is the most current shared EO benchmark, but it is organised by capability (resolution, bands, temporality), not by SDG target. Mapping its datasets to SDG targets is open curation work.
- ACLED's Section 7.1 rules it out as an open benchmark source. The fetched text pairs a flat ban on training or testing ML models with a prior-written-consent requirement for training-data, embedding or knowledge-base use; whether consent can lift the flat ban was not confirmed. UCDP GED/Candidate (CC BY 4.0) is the open substitute and is already the VIEWS target.
- Under ODbL, a road database derived from Microsoft Road Detections or OSM generally has to stay ODbL-compatible. That constrains benchmark redistribution: share-alike, but not non-commercial.
- Because the UN SDG Global Database has no explicit open licence, a benchmark built on it is safest if it ships code that pulls from the API rather than redistributing a snapshot. Alternatively, use the CC BY 4.0 World Bank equivalents where they exist.
- Summary of suites and ecosystems (from the findings above):

| Resource | SDG focus | Task type | Licence flag |
|---|---|---|---|
| SustainBench | 1, 2, 3, 4, 6, 13, 15 (inferred) | 15 tasks, satellite and survey | SHARE-ALIKE (data) |
| GEO-Bench-2 | EO, cross-SDG | 19 datasets, 5 task types | OPEN (per-dataset licences not verified) |
| Microsoft Roads / Buildings | 9, 11 | Geospatial labels | ODbL / CDLA-Permissive-2.0 |
| VIEWS + UCDP | 16.1 | Probabilistic forecasting | UCDP OPEN; replication data UNCLEAR |
| ACLED | 16 | Event data | RESTRICTIVE (EULA §7.1 ML-use clause) |
| OSDG-CD | 1–16 (no 17) | Text classification | OPEN |
| UN SDG API | All (169 targets via API) | Indicator panels | UNCLEAR |
| World Bank Data Catalog | All | Indicator panels | OPEN default; microdata GATED |
| HDX | Humanitarian | Mixed | Per-dataset (includes "Other") |

### Gaps
- Per-dataset licences inside GEO-Bench v1 and GEO-Bench-2 were not verified, and the GEO-Bench-2 docs/dataset list was not fetched.
- I did not verify whether DHS Program terms add conditions to SustainBench's DHS-derived labels (the README only states CC-BY-SA 4.0 for raw data).
- The Microsoft AI for Good Lab catalogue (renewables, connectivity, disaster datasets, etc.) could not be listed because the page renders dynamically.
- Older Microsoft Maps blog posts and the OSM wiki, seen only in search snippets, described Microsoft building footprints as ODbL, while the current GitHub README says CDLA Permissive 2.0. The licence may differ by release.
- No dataset-specific licence or terms page was found for the UN Global SDG Indicators Database. The database landing page and data portal render via JavaScript and returned no text. The SDMX endpoint (data.un.org/WS) was seen only in search snippets.
- The VIEWS challenge data page returned 404 and the Dropbox replication data has no stated licence. The journal version (reported in a search snippet as Journal of Peace Research 2025, DOI 10.1177/00223433241300862) was not fetched.
- The HDX licence FAQ (https://data.humdata.org/faqs/licenses) returned HTTP 403, so the meaning of HDX "Other" and any restricted-access mechanisms were not verified.
- I did not find whether ACLED grants case-by-case written consent for academic ML research, or how the 1 Nov 2026 EULA differs from the July 2025 version (search snippets mention a July 2025 update).

## Q2. What are concrete open ML research problems (SDG target, ML formulation, dataset URL + licence, baselines, known open gaps)?

### Takeaway
Six problems are specified well enough to benchmark today: probabilistic conflict-fatality forecasting (P1, SDG 16.1.2), SDG indicator imputation and nowcasting (P2, SDG 17.18/17.19, e.g. 1.1.1), all-season rural road access mapping (P3, SDG 9.1.1), SDG text classification (P4, cross-cutting), evidence-based claim verification (P5, SDG 16.10) and directed SDG interlinkage discovery (P6, SDG 17.14). The gaps the sources themselves state are zero-inflation and conflict onset (P1), marginal ML gains over GDP-scaling nowcasts and trend coverage below 30% for Goals 5, 11, 13 and 16 (P2), no ground truth for road passability (P3), no SDG 17 labels and single-label validation (P4), a best joint verdict-plus-evidence score of 63% (P5), and fragile rankings from a single preprint (P6).

### Cited Findings

#### P1. Probabilistic forecasting of conflict fatalities, including onset (SDG 16)
- **SDG target.** 16.1, "Significantly reduce all forms of violence and related death rates everywhere". Indicator 16.1.2: "Conflict-related deaths per 100,000 population, by sex, age and cause". — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
- **ML formulation** — [arXiv 2407.11045 (HTML)](https://arxiv.org/html/2407.11045v1)
  - Target: "the number of fatalities in state-based armed conflict" (UCDP).
  - Units: country-months (global) and PRIO-GRID-months; grid forecasts are restricted "to Africa and the Middle East".
  - Horizon: a separate forecast for each of 1–12 months ahead.
  - Submission format: "between 15 and 1000 samples", or point predictions that are converted to Poisson distributions.
  - Windows: historical test years 2018–2023, using data up to October of the preceding year; a true-future window of July 2024–June 2025, using data through April 2024.
  - Ground truth: test years are scored against final UCDP-GED, and 2024 against UCDP-Candidate.
  - Metrics: CRPS (main ranking metric); ignorance/log score (IGN, not strictly proper because samples are binned); Mean Interval Score (MIS) on 90% intervals.
- **Dataset URL and licence**
  - UCDP GED and Candidate, CC BY 4.0, at https://ucdp.uu.se/downloads/. — [UCDP downloads](https://ucdp.uu.se/downloads/)
  - Challenge replication data (all submissions and benchmarks) via the Dropbox link in https://github.com/prio-data/prediction_competition_2023; no licence stated. — [GitHub](https://github.com/prio-data/prediction_competition_2023)
  - ACLED is not an open alternative. EULA §7.1 states users "shall not use Content, in whole or in part, to train, test, develop, or improve any machine learning model"; whether its prior-written-consent clause can lift this was not confirmed. — [ACLED EULA](https://acleddata.com/eula)
- **Baselines** — [arXiv 2407.11045 (HTML)](https://arxiv.org/html/2407.11045v1)
  - VIEWS benchmarks at country-month: `VIEWS_bm_exactly_zero`, `VIEWS_bm_last_historical`, `VIEWS_bm_ph_conflictology_country12`, `VIEWS_bm_conflictology_bootstrap240`. Grid level adds `VIEWS_bm_ph_conflictology_neighbors12`. The post-hoc ("ph") benchmarks were not used for scoring.
  - The 24 contributions from 13 teams spanned random forests, XGBoost, NGBoost, quantile forests, temporal fusion and other transformers, neural nets, hurdle and zero-inflated models, Bayesian Tweedie GLMMs, GAMs, Markov models, and shape-based or empirical-quantile methods.
- **Known open gaps, as stated in the source** — [arXiv 2407.11045 (HTML)](https://arxiv.org/html/2407.11045v1)
  - Zero-inflation: "87% of all the observations at the cm level are zeros".
  - Skewed, heavy-tailed outcomes.
  - Difficulty predicting "the outbreak of conflicts in previously peaceful locations".
  - Calibration: Poisson conversion of point forecasts "probably understates the uncertainty of the predictions".
  - CRPS values "cannot be compared across different test-set samples" without strong assumptions.

#### P2. SDG indicator imputation, nowcasting and downscaling (SDG 17 data gaps)
- **SDG target** — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
  - 17.18: "…increase significantly the availability of high-quality, timely and reliable data disaggregated by income, gender, age, race, ethnicity, migratory status […]". Indicator 17.18.1: "Statistical capacity indicators".
  - 17.19 calls for "measurements of progress on sustainable development that complement gross domestic product".
  - A typical nowcast target is 1.1.1, "Proportion of the population living below the international poverty line…".
- **Size of the data gap**
  - 2024 SDG Report: "68 per cent of indicators have good data coverage" (data for more than 50% of countries). "Good trend data are available for 51 per cent of the indicators" (at least two data points since 2015). "Approximately one third of indicators lack data for the past three years". "Subnational data availability was notably low, with average scores ranging from 3 to 34". "In 2023, only 65 per cent of countries had fully funded and implemented national statistical plans." — [UN SDG Report 2024, data chapter](https://unstats.un.org/sdgs/report/2024/unlocking/)
  - 2025 SDG Report: "almost 70 per cent have good coverage". Goal 7 has the highest trend-data coverage ("over 80 per cent"), while Goals 5, 11, 13 and 16 "continue to lag significantly, at below 30 per cent of trend data coverage". International support for data rose from $586M to $875M in real terms (2015–2022) and "will likely face similar declines" as ODA falls. — [UN SDG Report 2025, data chapter](https://unstats.un.org/sdgs/report/2025/funding-data-and-statistics)
  - Health surveys: "Reviewing 46 SDG-related health indicators from population surveys in 47 poorest countries during 2015–2020, Zhao et al. (2022) find that just 19 countries collected data on half or more of these indicators, while … nine countries collected no data on the SDGs." The paper advocates more systematic use of imputation. — [IZA Policy Paper 215](https://docs.iza.org/pp215.pdf) (search snippet, page not fetched; authorship not confirmed)
- **ML formulation and evaluation protocol from the literature**
  - Mahler, Castañeda Aguilar and Newhouse (World Bank Economic Review 36(4), 2022, pp. 835–856) evaluate methods "for nowcasting country-level poverty rates" by withholding measured poverty rates and scoring predictions, including statistical learning on large country-level datasets. — [RePEc](https://econpapers.repec.org/RePEc:oup:wbecrv:v:36:y:2022:i:4:p:835-856.)
  - Downscaling variant: SDSN used neural networks with satellite imagery to downscale national SDG Index scores to subnational level, "revealing that nearly 43% of the global population may be overlooked when only national averages are considered". — [SDSN](https://unsdsn.org/resources/localizing-the-sdg-index-with-machine-learning-and-satellite-imagery) (search snippet, page not fetched)
- **Dataset URL and licence**
  - UN SDG API v5, https://unstats.un.org/sdgs/UNSDGAPIV5/ (UNCLEAR licence; see Q1). — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
  - World Bank datasets: CC BY 4.0 by default for World Bank-produced data; microdata is GATED. — [World Bank Data Catalog licences](https://datacatalog.worldbank.org/public-licenses)
- **Baselines**
  - "A simple approach that scales the last observed welfare distribution by a fraction of real GDP per capita growth" performs nearly as well as statistical learning with over 1,000 variables, and beats all models that predict poverty rates directly, even when the latest survey is up to five years old. More complexity "yields only marginal improvements in accuracy". — [RePEc](https://econpapers.repec.org/RePEc:oup:wbecrv:v:36:y:2022:i:4:p:835-856.)
  - A 2025 probabilistic projection of SDG 4.1.1 (minimum proficiency) for 53 countries filled gaps by substituting neighbouring-year observations, then used multiple imputation: "After the substitutions, only three countries required imputation for this indicator as opposed to 50 originally missing." — [arXiv 2511.06107](https://arxiv.org/pdf/2511.06107) (search snippet, page not fetched)
- **Known open gaps, as stated in the sources**
  - Coverage is weakest for Goals 5, 11, 13 and 16 ([2025 report](https://unstats.un.org/sdgs/report/2025/funding-data-and-statistics)) and at subnational level ([2024 report](https://unstats.un.org/sdgs/report/2024/unlocking/)).
  - ML gains over simple growth-based nowcasts are marginal. — [RePEc](https://econpapers.repec.org/RePEc:oup:wbecrv:v:36:y:2022:i:4:p:835-856.)

#### P3. All-season rural road access mapping (SDG 9.1.1)
- **SDG target.** 9.1, "Develop quality, reliable, sustainable and resilient infrastructure… with a focus on affordable and equitable access for all". Indicator 9.1.1: "Proportion of the rural population who live within 2 km of an all-season road". — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
- **ML formulation, in three stages**
  - (a) Road extraction from imagery by CNN segmentation, with geometry generation scored by pixel precision/recall and APLS. — [microsoft/RoadDetections](https://github.com/microsoft/RoadDetections)
  - (b) All-season status inference: roads flagged all-season in GRIP, or tagged paved in OSM, count fully. Other roads get a passability probability, the product of climate and terrain factors (each 0.25–0.95) times a GDP-based maintenance factor, capped at 1.
  - (c) Population-weighted aggregation: population within 2 km of a road counts in proportion to that probability. Inputs include WorldPop (100 m), GHS-SMOD, GRUMP, ERA5 and SRTM.
  — [Iablonovski et al. 2024, Frontiers in Remote Sensing](https://www.frontiersin.org/journals/remote-sensing/articles/10.3389/frsen.2024.1375476/full)
- **Dataset URL and licence**
  - Microsoft Road Detections (ODbL), https://github.com/microsoft/RoadDetections. — [GitHub](https://github.com/microsoft/RoadDetections)
  - OpenStreetMap (ODbL, per the paper). — [Frontiers](https://www.frontiersin.org/journals/remote-sensing/articles/10.3389/frsen.2024.1375476/full)
  - SDSN global RAI outputs at https://sdgtransformationcenter.org/geospatial; code at https://github.com/sdsna/rai. The paper states no licence for the dataset (the article itself is CC BY 4.0). — [Frontiers](https://www.frontiersin.org/journals/remote-sensing/articles/10.3389/frsen.2024.1375476/full)
- **Baselines**
  - Microsoft road model: pixel precision/recall 85.24%/82.81%, APLS 87.53%/79.33%. — [GitHub](https://github.com/microsoft/RoadDetections)
  - SDSN global RAI (the first global implementation of the World Bank RAI): Pearson correlation with two earlier RAI datasets (CIESIN, Azavea) is "high (>80)" but not above 0.95, and correlation with HDI is 0.76. — [Frontiers](https://www.frontiersin.org/journals/remote-sensing/articles/10.3389/frsen.2024.1375476/full)
- **Known open gaps, as stated in the sources**
  - "No ground-truth is assessed at any point in this implementation."
  - OSM coverage is uneven, which "might skew the coverage towards urban centres".
  - Bing roads have no attributes.
  - GDP per capita is only a proxy for maintenance spending.
  - Waterways are ignored (fluvial transport was up to 13% of modal share in Brazil in 2012).
  - Some small island states are excluded.
  — [Frontiers](https://www.frontiersin.org/journals/remote-sensing/articles/10.3389/frsen.2024.1375476/full)
  - The Microsoft road attributes are limited to "WidthMeters", with no surface type. — [GitHub](https://github.com/microsoft/RoadDetections)
  - Related geographic disparity: Microsoft building-footprint recall is 70.9% in Africa versus 85.9% in Europe at similar precision. — [GitHub](https://github.com/microsoft/GlobalMLBuildingFootprints)

#### P4. SDG classification of text for monitoring (cross-cutting; OSDG-CD)
- **SDG target.** No single target; this is a monitoring tool spanning all goals (see Inferences for the mapping to 17.14 and 17.19).
- **ML formulation.** Map text to SDG labels. OSDG-CD supervision is weak and partial: each text is validated against only one suggested SDG, and volunteers record binary accept/reject votes rather than choosing among SDGs. — [Zenodo 11441197](https://zenodo.org/records/11441197)
- **Dataset URL and licence.** OSDG-CD v2024.04, CC BY 4.0, https://zenodo.org/records/11441197 (43,025 rows; SDGs 1–16 only, per own count). — [Zenodo 11441197](https://zenodo.org/records/11441197)
- **Baselines**
  - OSDG 2.0 open-source tool, 15 languages. — [arXiv 2211.11252](https://arxiv.org/abs/2211.11252)
  - `sadickam/sdg-classification-bert` (MIT): BERT fine-tuned on OSDG-CD v2023.10, reporting accuracy 0.90 and MCC 0.89; "Only the first 16 UN SDGs supported". — [Hugging Face model card](https://huggingface.co/sadickam/sdg-classification-bert)
  - Cadeddu et al. (arXiv, June 2025, submitted to IEEE Access) compare zero-shot, few-shot and fine-tuned LLMs on single-label, multi-class SDG classification. They find "smaller models, when optimized through prompt engineering, can perform on par with larger models". — [arXiv 2506.15208](https://arxiv.org/abs/2506.15208)
- **Known open gaps, as stated or measured**
  - No SDG 17 class (own count; model card says 16 SDGs).
  - Single-label validation.
  - More than 3,000 texts come from UN-related sources that already carry SDG labels, a possible bias.
  - Class imbalance from 1,108 (SDG 12) to 5,451 (SDG 16).
  - 7,399 rows (43,025 − 35,626) have at least as many rejecting as accepting votes, so the `sdg` column is not a clean label without filtering.
  — [Zenodo 11441197](https://zenodo.org/records/11441197); [model card](https://huggingface.co/sadickam/sdg-classification-bert)

#### P5. Real-world claim verification with retrieved evidence (SDG 16.10, information integrity)
- **SDG target.** 16.10, "Ensure public access to information and protect fundamental freedoms…". Indicators: 16.10.1 (violence against journalists, trade unionists and human rights advocates) and 16.10.2 ("countries that adopt and implement … guarantees for public access to information"). — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
- **ML formulation.** Participants "retrieve evidence and predict veracity for real-world claims checked by fact-checkers". Evidence comes "either via a search engine, or via a knowledge store provided by the organisers". A claim counts as verified "if and only if both the verdict is correct and retrieved evidence" meets a quality threshold (the AVeriTeC score). — [AVeriTeC shared task, arXiv 2410.23850](https://arxiv.org/abs/2410.23850)
- **Dataset URL and licence.** AVeriTeC, https://github.com/MichSchli/AVeriTeC, licensed "Creative Commons Attribution-NonCommercial 4.0 International" (NON-COMMERCIAL flag). Each claim carries a verdict, justification, claim date, speaker, source URLs and QA-pair evidence with archived URLs. — [GitHub](https://github.com/MichSchli/AVeriTeC). The paper describes 4,568 real-world claims from fact-checks by 50 organisations. — [arXiv 2305.13117](https://arxiv.org/abs/2305.13117v3) (search snippet, page not fetched)
- **Baselines**
  - Organiser pipeline: Google-search retrieval, question generation, BM25 ranking, reranking, verdict prediction, justification generation. — [GitHub](https://github.com/MichSchli/AVeriTeC)
  - 2024 AVeriTeC shared task: "21 submissions, 18 of which surpassed our baseline". The winner, TUDA_MAI, scored 63%. — [arXiv 2410.23850](https://arxiv.org/abs/2410.23850)
- **Known open gaps, as stated in the sources**
  - The baseline depends on a live Google Search API key and downloads large numbers of pages, which hurts reproducibility. — [GitHub](https://github.com/MichSchli/AVeriTeC)

#### P6. Directed SDG interlinkage discovery: synergies, trade-offs, accelerators (SDG 17.14)
- **SDG target.** 17.14, "Enhance policy coherence for sustainable development". Indicator 17.14.1: "Number of countries with mechanisms in place to enhance policy coherence of sustainable development". — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
- **Sole recent empirical source.** The only recent empirical source found is a preprint: Md Muhtasim Munif Fahim et al., "Beyond Sustainable Development Goal (SDG) Accelerators: Directed Evidence for Adaptive Sustainability Portfolios" (arXiv 2601.20875, v3, 14 Oct 2026). The arXiv page shows no peer-reviewed venue. — [arXiv 2601.20875](https://arxiv.org/abs/2601.20875)
- **ML formulation and current methods.** v3 uses "a balanced panel of 114 countries observed annually from 2000 to 2024". Methods:
  - Dumitrescu-Hurlin panel Granger non-causality tests on first-differenced series, with false-discovery control across 272 directed goal pairs;
  - panel local projections with Driscoll-Kraay standard errors for 31 theory-derived indicator linkages;
  - bootstrap and lag-order robustness checks;
  - corroboration in World Development Indicators across 183 countries.
  — [arXiv 2601.20875](https://arxiv.org/abs/2601.20875)
- **Version drift.** The v1 (Jan 2026) title was "Distributed Causality in the SDG Network: Evidence from Panel VAR and Conditional Independence Analysis". Per its search listing, v1 combined Panel VAR with PCMCI+ across 168 countries and eight SDGs, with Education (SDG 4) → Inequality (SDG 10) as the strongest direct link. — [arXiv 2601.20875v1](https://arxiv.org/html/2601.20875v1)
- **Earlier framework.** SDG-TTF (2023) "considers the possibility for causal relationships between SDG indicators, both within a given geographic entity (intra-entity relationships) and between the current entity and its neighbouring geographic entities (inter-entity relationships)", using "six different mechanisms for causal discovery". — [Springer chapter](https://link.springer.com/chapter/10.1007/978-3-031-37320-6_5) (search snippet, page not fetched)
- **Dataset URL and licence**
  - v3's code and data are covered by an "Open Research statement" in the paper, which was not visible on the abstract page. — [arXiv 2601.20875](https://arxiv.org/abs/2601.20875)
  - Open inputs: World Bank WDI (CC BY 4.0 default). — [World Bank Data Catalog licences](https://datacatalog.worldbank.org/public-licenses)
  - UN SDG API (UNCLEAR licence). — [UN SDG API v5](https://unstats.un.org/sdgs/UNSDGAPIV5/v1/sdg/Target/List?includechildren=true)
- **Results and baselines.** 84 directed linkages survive correction: 40 synergies and 44 trade-offs. "This dense structure does not support a universal accelerator." "Driver-receiver rankings are fragile across lag orders, centrality metrics, bootstrap resampling". The bootstrap screen distinguishes "only peace and strong institutions as a net receiver and poverty reduction as an effect-size-weighted driver". Two local-projection pathways to lower child mortality are supported. — [arXiv 2601.20875](https://arxiv.org/abs/2601.20875)
- **Known open gaps, as stated in the sources**
  - Rankings are fragile, and the authors recommend "adaptive portfolios built around supported, time-lagged linkages" rather than fixed global accelerator rankings. — [arXiv 2601.20875](https://arxiv.org/abs/2601.20875)
  - Earlier synergy/trade-off studies cannot tell whether SDG X causes SDG Y, the reverse, or a third factor drives both (v1 framing, search snippet). — [arXiv 2601.20875v1](https://arxiv.org/html/2601.20875v1)

### Inferences
- **Synthesis of the six problems.** Data/licence and baseline columns come from Cited Findings; the gap-type column is my classification.

| # | SDG target | ML formulation | Open data (flag) | Strongest cited baseline | Open-gap types |
|---|---|---|---|---|---|
| P1 | 16.1 / 16.1.2 | Probabilistic count forecasting (samples, CRPS), cm and pgm, 1–12 months | UCDP (OPEN); ACLED (RESTRICTIVE) | VIEWS conflictology/bootstrap benchmarks | Distribution shift (onset), calibration, zero-inflation, regional coverage |
| P2 | 17.18 / 17.19, e.g. 1.1.1 | Masked-holdout imputation, nowcasting, downscaling of country-year (or subnational) indicators | WDI (OPEN); UN SDG API (UNCLEAR) | GDP-scaled last survey distribution | Missing not at random, uncertainty, official acceptance |
| P3 | 9.1 / 9.1.1 | Road segmentation → graph; passability classification; population-weighted aggregation | MS Roads, OSM (ODbL); RAI outputs (licence not stated) | MS CNN (APLS P/R 87.5/79.3); SDSN heuristic RAI | No ground truth, geographic shift, fairness |
| P4 | Cross-cutting (17.14 / 17.19 tooling) | Text → SDG(s) with partial, binary-validated labels | OSDG-CD (OPEN) | BERT on OSDG-CD (acc 0.90, 16 SDGs); prompt-tuned LLMs | Label noise, no SDG 17, source bias, multilinguality |
| P5 | 16.10 | Evidence retrieval + verdict, scored jointly | AVeriTeC (NON-COMMERCIAL) | Shared-task winner, AVeriTeC score 63% | Temporal leakage, reproducibility, language coverage |
| P6 | 17.14 | Directed lagged dependency / causal discovery on country-year panels | WDI (OPEN); UN SDG API (UNCLEAR) | Panel Granger + FDR; local projections | Confounding, instability, heterogeneity by income |

- **Missing data is worst where SDG 16 matters.** Goal 16 trend coverage is below 30% (2025 report), and the conflict-affected settings in P1 are plausibly where survey and administrative data are scarcest. So P2 imputation probably faces missing-not-at-random patterns that correlate with fragility. Imputation benchmarks should therefore mask whole country-year blocks, oversample low-capacity countries, and report probabilistic scores (as VIEWS does with CRPS) rather than only RMSE.
- **Distribution shift.**
  - In P1, onset in "previously peaceful locations" is a label/covariate shift that pooled historical training underweights.
  - In P3, the Africa vs Europe recall gap for Microsoft footprints, and OSM's urban skew, suggest models and labels are weakest in exactly the rural Global South areas 9.1.1 measures.
  - In P4, the over-representation of UN-sourced texts suggests a domain shift when classifying research papers, budgets or company reports.
- **Causal inference.**
  - P6 relies on Granger-type tests and local projections, which give predictive precedence rather than identified causal effects; v1 to v3 changes in sample (168 vs 114 countries) and method changed the headline findings.
  - In P2, nowcasts driven by GDP growth (the strongest baseline) cannot be used to estimate growth-poverty relationships without circularity.
  - A benchmark could pair interlinkage discovery with placebo/permutation tests and held-out-country stability.
- **Fairness.**
  - P3's passability model leans on national GDP per capita as a maintenance proxy, which ties within-country rural access estimates to national wealth.
  - P1 grid forecasts cover only Africa and the Middle East.
  - P4 and P5 resources are mainly English-language (OSDG 2.0 claims 15 languages, but the open labelled data was not checked for language mix).
  - Error asymmetries (under-predicting deaths vs false alarms; under-counting remote populations) deserve explicit metrics.
- **Licensing constraints on benchmark design.** P1 should use UCDP, not ACLED. P5's CC BY-NC 4.0 data blocks commercial deployment. P3 outputs derived from OSM or Microsoft roads inherit ODbL share-alike. P2 and P6 are best built on CC BY 4.0 World Bank panels, with UN SDG API pulls scripted rather than redistributed.
- **P5 headroom.** The winning AVeriTeC score of 63% means the best 2024 system still failed the joint verdict-plus-evidence criterion on roughly 37% of claims (my arithmetic).
- **Target mapping.** The SDG target attached to P4 (17.14/17.19) is my own mapping; SDG text classification supports progress measurement and policy-coherence analysis but has no official indicator.

### Gaps
- **P1:** CRPS/IGN/MIS scores per model and the winning approaches of the 2023/24 challenge were not retrieved; the journal article or VIEWS dashboard has them. No open conflict-onset benchmark separate from VIEWS was found.
- **P2:** I found no public leaderboard or standard benchmark for SDG-indicator imputation or nowcasting. A peer-reviewed comparison of ML imputation methods (matrix/tensor completion, gradient boosting, Bayesian hierarchical models) against official UN/custodian estimates was not found in this pass. The licence of World Bank PIP poverty data and the WDI-specific catalogue entry were not checked (the catalogue API call returned an error).
- **P3:** Two figures were seen only in search snippets and are unverified:
  - a Random Forest classifier with 97.0–97.5% overall accuracy for all-season road detection ([ISPRS Archives 2023](https://isprs-archives.copernicus.org/articles/XLVIII-M-1-2023/123/2023/));
  - an "integrated RAI" with MAE 0.52 / RMSE 0.65 against conventional RAI ([ISPRS Annals 2026](https://isprs-annals.copernicus.org/articles/X-5-W4-2025/417/2026/)).
  Licences of WorldPop, GHSL and GRIP were not verified. SDG 9.c.1 (mobile network coverage) was not researched (e.g., the Ookla open-data licence).
- **P4:** There is no official train/test split or leaderboard for OSDG-CD. The reported scores (BERT accuracy 0.90; LLM results) use different versions, label sets and metrics, so they are not comparable. The language composition of OSDG-CD was not checked. A UNDP "SDGi Corpus" and LLM-synthetic training data (LëtzSDG) appeared in searches but were not verified.
- **P5:** The AVeriTeC label set, the baseline's AVeriTeC score and the shared task's temporal-leakage controls were not retrieved. A multimodal extension, AVerImaTeC (reported in snippets as 1,297 image-text claims, CC BY-NC 4.0, [arXiv 2602.11221](https://arxiv.org/pdf/2602.11221)), was not verified. Open-licence alternatives (FEVER, X-Fact, CLEF CheckThat!) were not checked.
- **P6:** The problem's empirical claims rest on a single preprint with no peer-reviewed venue shown (arXiv 2601.20875), whose v1 and v3 differ in sample, methods and title. The data source for v3's 114-country panel (e.g., the SDSN Sustainable Development Report dataset) and its licence were not confirmed. v1 details come from a search listing of the v1 HTML, not a full read. No benchmark with "ground-truth" interlinkages (e.g., expert-coded SDG interaction matrices) was found.
