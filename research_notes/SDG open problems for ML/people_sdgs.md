# People & Prosperity SDGs (1, 2, 3, 4, 5, 8, 10): open ML problems with openly licensed data

Research date: 2026-11-13. Two kinds of citation appear below. **VERIFIED** means the license string was read on a primary page in this session. **(search summary)** means the fact came from a search engine's summary of the linked page and should be spot-checked before it is quoted. Candidates are numbered C1 to C10.

## 1. Which problems remain genuinely unsolved, and which concrete candidates fit (C1-C10)?

### Takeaway
Ten candidates are listed, and eight of them have open or open-access data (C1, C2, C3, C4, C6, C7, C8, C10). The other two are leads that do not yet meet the open-data constraint. C5 (food-crisis early warning) names no dataset with a verified license, and C9's (digital gender gaps) license is not stated. Four candidates have a license read on a primary page plus a usable evaluation protocol:
- dengue forecasting (OpenDengue, CC BY-SA, plus the live Infodengue-Mosqlimate sprint);
- subnational crop-yield forecasting (CY-Bench, EUPL-1.2);
- early-childhood learning-outcome modelling (Thrive by Five 2024, CC BY);
- SustainBench's satellite tasks (raw data CC-BY-SA 4.0). Its poverty, health and education tasks appear to use DHS-derived labels, and the terms for redistributing those labels are not stated.

In-distribution accuracy is not what keeps these problems open. The open parts are generalization to unseen countries, years and outbreak regimes, the label pipeline (the DHS Program was terminated in Feb 2025), and local accuracy and fairness.

### Cited Findings

#### C1. Poverty / asset-wealth mapping from satellite imagery, over space and over time (SDG 1)
- SustainBench bundles 15 benchmark tasks across 7 SDGs. Its SDG 1 tasks are Task 1A "Predicting poverty over space" and Task 1B "Predicting change in poverty over time" — [SustainBench GitHub README](https://github.com/sustainlab-group/sustainbench). "Datasets for 11 of the 15 tasks are released publicly for the first time" — [SustainBench dataset docs](https://sustainlab-group.github.io/sustainbench/docs/datasets/).
- License (VERIFIED): "The raw data can be downloaded from Google Drive and is released under a CC-BY-SA 4.0 license". Code is labelled MIT. The README says nothing about DHS terms or how DHS-derived labels may be redistributed. Baselines sit in a `baseline_models` folder, and the README shows no leaderboard — [SustainBench GitHub](https://github.com/sustainlab-group/sustainbench).
- KidSat (2024) is a newer dataset and benchmark for mapping *child* poverty from satellite imagery. Its spatial test split holds out clusters, not whole countries, and the authors say a leave-one-country-out evaluation would be stricter — [KidSat, arXiv 2407.05986](https://arxiv.org/pdf/2407.05986); [OpenReview version](https://openreview.net/pdf?id=NPAgarrM73) (search summary).
- A Nov 2025 study combined compact satellite embeddings (AlphaEarth) with graph neural networks across 37 DHS surveys (2017-2023). It cross-validated across surveys to mimic unseen national contexts and found that graph structure added only slight gains over image-only baselines — [arXiv 2511.01408](https://arxiv.org/abs/2511.01408) (search summary).
- Cornell "structural poverty" maps (Feb 2025) were piloted in four southern and eastern African countries. A model trained on all four explained 72-78% of the variation in structural poverty across villages and performed well on data held out from training — [Cornell Chronicle](https://news.cornell.edu/stories/2025/02/structural-poverty-maps-could-steer-help-worlds-neediest) (search summary).

#### C2. Within-country inequality: local accuracy and fairness of global wealth maps (SDG 10, SDG 1)
- Meta's Relative Wealth Index (RWI): UNDP GeoHub's raster copy is listed as Creative Commons BY 4.0. It covers 93 LMICs at 2.4 km resolution and credits Data for Good at Meta — [UNDP GeoHub](https://geohub.data.undp.org/data/fcde6ab53a79657a27906b3248a1979d). Meta says RWI can be downloaded from HDX and covers nearly 100 countries — [Meta AI for Good](https://ai.meta.com/ai-for-good/datasets/relative-wealth-index/). Meta's 2022 post calls the estimates free for public use — [Meta Research blog](https://research.facebook.com/blog/2022/1/microestimates-of-wealth-for-all-low-and-middle-income-countries/) (search summary).
- Sources conflict on the license. An ICPAC copy of the Ethiopia RWI lists its license as "Not Specified" — [ICPAC geoportal](https://geoportal.icpac.net/catalogue/csw_to_extra_format/a3ca19b2-3a0a-4b93-9b14-f4706f0a3dca/ethiopia-relative-wealth-index.html). The authoritative HDX page returned HTTP 403 to my fetch — [HDX RWI](https://data.humdata.org/dataset/relative-wealth-index).
- A 2025 perspective on the interpretability of Earth-observation poverty maps notes that multi-country models such as RWI have given inaccurate estimates in specific locations and often ignore local context — [ScienceDirect 2025](https://sciencedirect.com/science/article/pii/S266601722500104X?via=ihub%3D) (search summary).
- Adjacent work on slum mapping (SDG 11.1): a 2025 ACM study used leave-one-city-out evaluation (train on 4 cities, test on a held-out city) and concluded that cross-domain generalization in slum segmentation is limited. Adding unlabeled data gave about a 10% gain over the cross-country supervised baseline — [ACM DL 10.1145/3748699.3749772](https://dl.acm.org/doi/10.1145/3748699.3749772) (search summary).

#### C3. Subnational economic output (GRP per capita) for regions without official statistics (SDG 8.1, 10.1)
- DOSE (Scientific Data, Jul 2023) compiles reported subnational economic output for 1,661 regions in 83 countries, 1960-2020 — [DOSE paper, PMC10318086](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10318086/) (search summary).
- The World Bank Reproducibility Repository lists DOSE V2.11 under CC BY 4.0 and cites Zenodo DOI 10.5281/zenodo.16313760 — [World Bank RRR catalog/530](https://reproducibility.worldbank.org/catalog/530). An older Zenodo record (v2) is at [zenodo.org/records/7573249](https://zenodo.org/records/7573249) (search summary).
- The `subincomeR` R package downloads DOSE. Its MIT license covers only the package code, not the data — [subincomeR reference manual](https://mirror.uned.ac.cr/cran/web/packages/subincomeR/refman/subincomeR.html) (search summary).

#### C4. Subnational crop-yield forecasting in data-poor regions, plus smallholder field and crop-type mapping (SDG 2)
- CY-Bench (Earth System Science Data 18, 3997-4018, 2026; AgML community) covers maize in 38 countries and wheat in 29, on six continents. Yield targets are subnational statistics at admin levels 1-3. Predictors span 2003-2023:
  - AgERA5 weather (daily, ~0.1°)
  - GLDAS soil moisture (daily, 0.25°)
  - fPAR (dekadal, ~500 m)
  - NDVI (8-day, 0.05°)
  - WISE soil properties (~0.9 km)
  - ESA WorldCereal crop masks (~500 m)
  - crop calendars (0.5°)

  Source: [CY-Bench, ESSD 2026](https://essd.copernicus.org/articles/18/3997/2026/).
- License (VERIFIED): "The CY-Bench dataset and the python library are licensed under EUPL-1.2". Dataset DOI 10.5281/zenodo.11502142; code DOI 10.5281/zenodo.20456375 — [ESSD 2026](https://essd.copernicus.org/articles/18/3997/2026/). Zenodo records: [17279151](https://zenodo.org/records/17279151), [14883421](https://zenodo.org/record/14883421). Users are asked to respect the license and citation terms of the underlying datasets, and the code is on GitHub at WUR-AI/AgML-CY-Bench (search summary).
- The authors name these coverage holes: wheat lacks Canada, Ukraine and Russia; maize lacks Ukraine, Uganda and Tanzania — [ESSD 2026](https://essd.copernicus.org/articles/18/3997/2026/).
- Evaluation uses leave-one-year-out validation and reports NRMSE, MAPE and R², averaged across folds and regions. The paper calls its ML results "only illustrative" and defers a full model comparison to a follow-up study — [ESSD 2026](https://essd.copernicus.org/articles/18/3997/2026/).
- SustainBench's SDG 2 imagery tasks (same CC-BY-SA 4.0 raw data) are 2A cropland mapping, 2B1 crop-type mapping (Ghana and South Sudan), 2B2 crop-type mapping (Kenya), 2C crop-yield prediction and 2D field delineation — [SustainBench GitHub](https://github.com/sustainlab-group/sustainbench).

#### C5. Food-crisis early warning: forecasting IPC phase and phase transitions months ahead (SDG 2.1/2.2)
- Westerveld et al. built an XGBoost model that forecasts monthly IPC-phase transitions in Ethiopia at livelihood-zone level, 1-12 months ahead. Macro-F1 was 0.61 at 7 months and 0.51 at 3 months. The authors argue that combining ML, IPC ratings and open data extends lead time compared with consensus methods — [Utrecht University research portal](https://research-portal.uu.nl/en/publications/forecasting-transitions-in-the-state-of-food-security-with-machin/); [Cambridge Core](https://www.cambridge.org/core/product/CA4DFA39526F318373259921C10D1C3F/core-reader) (search summary).
- Busker et al. 2024 (Earth's Future): an XGBoost model predicts food-security crises up to 12 months ahead in the Horn of Africa from more than 20 datasets plus FEWS NET/IPC estimates. It performed similarly to FEWS NET in pastoral and agropastoral areas but poorly in crop-farming areas — [Busker et al. 2024 PDF](https://down2earth.eri.ucsb.edu/assets/pdfs/publications/Busker_etal_2024.pdf) (search summary).
- Balashankar et al. (World Bank): text features from more than 11 million news articles feed an ML model that produces monthly, district-level IPC predictions. In one example, pest-related news terms peaked about 5 months before an IPC phase change in South Sudan — [World Bank Data Blog](https://blogs.worldbank.org/en/opendata/predicting-food-crisis-outbreaks-using-natural-language-processing-news-streams) (search summary).
- Herteux et al. forecast the regional prevalence of insufficient food consumption in Uganda using real-time data — [arXiv 2312.00626](https://pdf.arxiv.org/pdf/2312.00626) (search summary).

#### C6. Dengue outbreak forecasting: probabilistic, subnational (SDG 3.3)
- OpenDengue v1.2 holds more than 56 million dengue cases from 102 countries, 1924-2023. Over 95% of records are weekly or monthly, and subnational data exist for 40 countries. Records are geomatched to FAO GAUL Admin0/1/2 and to Natural Earth, and imputed or zero-filled records are flagged by a UUID suffix — [Clarke et al. 2024, Scientific Data, Europe PMC full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10940302/fullTextXML); [nature.com/articles/s41597-024-03120-7](https://www.nature.com/articles/s41597-024-03120-7).
- License (VERIFIED, from the paper): "OpenDengue data is made available under a creative commons CC BY-SA licence ... all adaptations of the OpenDengue dataset must also be made available under the same terms." Files are CSVs on Figshare, and new versions are planned at least every six months under new DOIs — [Clarke et al. 2024](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10940302/fullTextXML).
- The GitHub repo cites version 1.3 (Figshare, 2025). The GitHub page itself shows no license, which is stated only in the paper — [OpenDengue GitHub](https://github.com/OpenDengue/master-repo).
- The authors' Table 1 explains why a new database was needed. Project Tycho covers 80 countries for 1960-2012, has not been updated since 2012, has Admin2 data for only 2 countries and nothing weekly. PAHO PLISA is weekly but covers only the Americas, and only 9 countries publicly report subnational data there. GIDEON is a paid subscription — [Clarke et al. 2024](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10940302/fullTextXML).
- Competition and benchmark: the Infodengue-Mosqlimate dengue forecasting sprint (IMDC 2024) launched in June 2024 to forecast the 2025 season in Amazonas, Paraná, Minas Gerais, Rio de Janeiro and São Paulo. Submitted models were combined into ensembles, and the results fed into the Brazilian Ministry of Health's dengue response agenda — [medRxiv 2025.05.12.25327419](https://www.medrxiv.org/content/10.1101/2025.05.12.25327419.full.pdf) (search summary).
- BSC reports that multi-model ensembles improve forecasts, especially under extreme or atypical outbreaks, and that the challenge continues in 2026 (IMDC26) — [BSC news](https://ess.bsc.es/news/new-models-improve-dengue-forecasting-in-brazil-amid-unprecedented-outbreaks) (search summary).
- One secondary source says the 2025 sprint grew to 15+ teams and added vaccines. This is a single source and unverified — [Fiocruz/TGHN](https://fiocruz.tghn.org/news/forecast-dengue-cases-2025-what-experts-say).

#### C7. Women's and children's welfare indicators from imagery: child mortality, women's BMI, women's education (SDG 3.2, 2.2, 4.5, 5)
- SustainBench lists Tasks 3A child mortality rate, 3B women's BMI and 4A women's educational attainment (plus 6A clean water and 6B sanitation), and its docs have a separate "DHS survey-based datasets" section — [SustainBench GitHub](https://github.com/sustainlab-group/sustainbench); [SustainBench docs](https://sustainlab-group.github.io/sustainbench/docs/datasets/). The fetched pages did not say which tasks use DHS labels. That these do is my inference from the task names.
- The US government terminated the DHS Program on 24 Feb 2025. Since 1984 the Program had supported 450+ household surveys (DHS, MIS) and facility surveys (SPA) in 90+ LMICs. A temporary bridge grant kept core activities and some countries' surveys going, but the long-term future is uncertain — [Khaki et al. 2025, "When health data go dark", BMC Medicine (APHRC KnowHub record)](https://knowhub.aphrc.org/items/15316f68-d5ae-42ca-addf-d6163e1bb7ff); [LSHTM record](https://researchonline.lshtm.ac.uk/4676005) (search summary).
- Our World in Data tracked the DHS surveys that were ongoing at termination. Intellinews, citing OWID, reports disruption in 23 countries — [OWID archive](https://archive.ourworldindata.org/20250718-104717/grapher/demographic-and-health-surveys-that-were-ongoing-before-termination.html); [Intellinews](https://www.intellinews.com/usaid-funding-cuts-have-disrupted-crucial-demographic-and-health-surveys-in-23-countries-says-owid-392871/).
- A May 2025 PRB meeting report sorts the disrupted surveys into categories, such as fieldwork complete but report unfinished, or ongoing with non-USAID funds — [PRB 2025 DHS Meeting Report](https://www.prb.org/wp-content/uploads/2025/06/2025-DHS-Meeting-Report.pdf) (search summary).
- UN Women published an analysis of what the end of DHS means for gender data — [UN Women Data Hub](https://data.unwomen.org/features/end-dhs-program-and-future-gender-data-whats-stake) (title seen only; not read).

#### C8. Early-childhood learning outcomes: prediction and driver analysis (SDG 4.2, 4.1)
- Thrive by Five Index 2024, South Africa:
  - Producer DataDrive2030, with oversight from the Department of Basic Education.
  - Round 2 fieldwork ran 28 Oct-21 Nov 2024; Round 1 was in 2021, during COVID-19.
  - Outcome measure: the ELOM 4&5 Years assessment tool (children aged 50-69 months).
  - Sample: three-stage stratified design (wards, then early learning programmes, then children). A separate non-enrolled sub-study in three provinces is not representative.

  Source: [DataFirst study description](https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1129/study-description).
- License (VERIFIED): "Creative Commons CC-BY attribution only access and use license". Re-users must send DataFirst links to resulting publications — [DataFirst study description](https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1129/study-description). Microdata files cover facilities, practitioners, principals and caregivers; DOI 10.25828/k91x-gm18 — [DataFirst catalog 1129](https://www.datafirst.uct.ac.za/Dataportal/index.php/catalog/1129) (search summary).
- Competition: the Zindi "DataDrive2030 Early Learning Predictors Challenge" asked which early-learning-programme features predict children's ELOM scores. It drew 1,001 participants, with 8,665 children in train and 3,600 in test. Rules limit teams to the provided data and ban AutoML, and data access appears to require joining the competition — [Zindi challenge](https://zindi.africa/competitions/datadrive2030-early-learning-predictors-challenge); [Zindi data page](https://zindi.africa/competitions/datadrive2030-early-learning-predictors-challenge/data) (search summary).
- Related school-level work: Wandera, Marivate & Sengeh (2020) applied interpretable ML to secondary-school results in South Africa (2016 NSC school reports, 5,302 schools, 32 variables) and Sierra Leone — [ar5iv 2004.11369](https://ar5iv.org/html/2004.11369) (search summary).

#### C9. Nowcasting digital gender gaps in internet use and mobile ownership from web/ad data (SDG 5.b, 10.2)
- Fatehkia, Kashyap & Weber (World Development 107:189-209, 2018) combined Facebook ad-audience estimates by gender, age and device with offline development indicators to predict official internet and mobile gender-gap statistics. For internet gaps, Facebook-based models beat offline-only models, and combined models did best — [EconPapers](https://econpapers.repec.org/RePEc:eee:wdevel:v:107:y:2018:i:c:p:189-209); [Oxford ORA](https://ora.ox.ac.uk/objects/uuid:a5d3257c-3e50-4be2-9c07-578d4792748f/files/ma5b3042322a4bd739b6082fc6dba1e00) (search summary).
- phys.org reported that the ITU had gender statistics for 84 countries and that Facebook data extended estimates to 152. Not checked against the paper — [phys.org](https://phys.org/news/2018-03-student-big-global-digital-gender.pdf).
- Caveat: the Facebook gender-gap index measures gaps in Facebook use, not internet access as such. It is compared against ITU and GSMA ground truth — [ITU Journal ICT Discoveries, Dec 2018](https://www.itu.int/en/publications/Documents/tsb/2018-ITU_Journal-ICT_Discoveries/Issue-02/files/basic-html/page49.html) (search summary).
- The Digital Gender Gaps project now publishes national estimates for 215 countries and admin-1 estimates for 117 LMICs, covering gaps and gender-specific levels for internet use and mobile ownership. The site has an API page and a dashboard. **License/terms: not stated on the homepage** — [digitalgendergaps.org](https://www.digitalgendergaps.org/).

#### C10. Brick-kiln detection as a proxy for bonded-labour hotspots and pollution compliance (SDG 8.7, 3.9)
- Brick kilns are known sites of modern slavery. Workers, including children, are exploited, and many are trafficked into bonded labour. The South Asian "brick belt" (India, Pakistan, Nepal, China, Bangladesh) has hundreds of thousands of kilns. Since 2019 the NGO Volunteers for Social Justice has used maps from Nottingham's Rights Lab ("Slavery from Space") to free bonded labourers in northern India. The original trial relied on public Google Earth imagery, and satellite data can locate kilns but cannot confirm forced labour without ground verification — [University of Nottingham, Slavery from Space](https://www.nottingham.ac.uk/vision/vision-fighting-slavery-space); [Global News](https://globalnews.ca/news/3650878/google-satellite-images-slavery-india) (search summary).
- SentinelKilnDB (NeurIPS 2025; IIT Gandhinagar Sustainability Lab):
  - 62,671 hand-validated kilns of three types (FCBK, CFCBK, Zigzag): 42,982 in India, the rest in Bangladesh, Pakistan and Afghanistan.
  - Oriented bounding boxes on free Sentinel-2 imagery (10 m) over ~2.8 million km² of the Indo-Gangetic Plain and neighbouring areas.
  - Label formats: YOLO-OBB, YOLO axis-aligned and DOTA.
  - **License: CC BY-NC 4.0.**

  Sources: [project page](https://sustainability-lab.github.io/sentinelkilndb); [dataset page](https://sustainability-lab.github.io/sentinelkilndb/dataset.html); [HF dataset card](https://huggingface.co/datasets/SustainabilityLabIITGN/SentinelKilnDB/blob/main/README.md); [NeurIPS 2025 poster](https://nips.cc/virtual/2025/poster/121530); [MLAnthology](https://mlanthology.org/neurips/2025/mondal2025neurips-sentinelkilndb) (search summary).
- Counts disagree between sources: the HF README reports 97,648 boxes across splits, while the project comparison table says 105,933 instances. The project also claims that district-level kiln counts in Uttar Pradesh correlate at r = 0.94 with the state pollution board's 2023 survey (not independently verified) — [project page](https://sustainability-lab.github.io/sentinelkilndb); [HF card](https://huggingface.co/datasets/SustainabilityLabIITGN/SentinelKilnDB/blob/main/README.md) (search summary).
- SustainBench also includes Task 13A, brick-kiln classification, under its CC-BY-SA 4.0 raw-data release — [SustainBench GitHub](https://github.com/sustainlab-group/sustainbench).

### Inferences

#### At-a-glance table (my synthesis; SDG target mapping and feasibility are judgment)

| # | Problem | SDG targets | ML task | Main open data (license tier, see Section 2) | Student/small-team feasibility |
|---|---|---|---|---|---|
| C1 | Poverty mapping over space and time | 1.1, 1.2 | Image or embedding regression; bi-temporal change regression | SustainBench 1A/1B (CC-BY-SA raw data; labels likely DHS-derived, unverified) | High for a baseline; Medium-Hard to advance SOTA |
| C2 | Audit and recalibrate global wealth maps (RWI) | 10.1, 10.2, 1.b | Evaluation, domain adaptation, few-shot local recalibration, subgroup error analysis | RWI (CC BY 4.0 per UNDP mirror; HDX unverified) + C1/C3 labels | High (low compute) |
| C3 | Subnational GRP for unmeasured regions | 8.1, 10.1 | Panel regression, leave-country-out extrapolation, nowcasting | DOSE (CC BY 4.0 per World Bank repository) | High |
| C4 | Subnational yield forecasting (+ field/crop-type mapping) | 2.3, 2.4 | Seasonal time-series regression; transfer to data-poor countries; segmentation for 2A/2B/2D | CY-Bench (EUPL-1.2); SustainBench 2A-2D (CC-BY-SA) | High (yield); Medium (segmentation, needs GPU) |
| C5 | IPC phase early warning (**lead: does not yet meet the open-data constraint**) | 2.1, 2.2, 1.5 | Ordinal/transition classification at 1-12 month leads; tabular + text features | IPC/FEWS NET-derived labels (license NOT verified) | Medium-Hard (data assembly, licensing) |
| C6 | Dengue outbreak forecasting | 3.3, 3.d | Probabilistic multi-horizon count forecasting with climate covariates; ensembles | OpenDengue (CC BY-SA); IMDC sprint protocol | High-Medium (CPU-friendly) |
| C7 | Women's and children's indicators from imagery | 3.2, 2.2, 4.5, 5.1/5.c (gender-disaggregated monitoring) | Multi-task regression and small-area estimation with uncertainty | SustainBench 3A/3B/4A (CC-BY-SA raw data; labels likely DHS-derived, unverified) | High baseline; Medium research |
| C8 | Early-learning outcome drivers (ELOM) | 4.2, 4.1, 4.5 | Tabular regression/classification + interpretable/causal ML + subgroup fairness | Thrive by Five 2024 (CC BY, VERIFIED) | High |
| C9 | Digital gender-gap nowcasting (**lead: does not yet meet the open-data constraint**) | 5.b (5.b.1), 10.2 | Small-n regression from ad-audience counts + covariates; subnational nowcasting | digitalgendergaps.org (license NOT stated) | Medium (license blocks first) |
| C10 | Brick-kiln detection for bonded-labour and pollution monitoring | 8.7, 3.9 | Oriented object detection on 10 m imagery; change detection; cross-country domain shift | SentinelKilnDB (CC BY-NC 4.0); SustainBench 13A (CC-BY-SA) | Medium (GPU; NC is fine for academic work) |

#### Candidate notes: why each is still open and what a student would do
- **C1 poverty mapping.**
  - Input: Sentinel-2/Landsat + VIIRS, or precomputed foundation-model embeddings. Output: asset-wealth index per cluster or grid cell, or the change between two dates for 1B.
  - Still open because the country-held-out error is rarely measured (KidSat's own split holds out clusters) and newer architectures add little (GNN study).
  - Cheapest credible contribution: a leave-one-country-out and out-of-year evaluation of embeddings plus ridge/GBM, with calibrated uncertainty.
- **C2 RWI audit.**
  - Join RWI's 2.4 km grid to independent labels (SustainBench cluster wealth, DOSE regions), measure error by urban/rural, region and wealth decile, then test few-shot local recalibration.
  - Still open because local inaccuracy is documented but its structure (who is mis-ranked) is not characterized in what I found.
  - Mostly geospatial joins and statistics, a good fit for a team without GPUs.
  - No baseline or competition was found this session.
- **C3 DOSE.**
  - Predict log GRP per capita at admin-1 per year from nightlights, imagery embeddings and population, holding out whole countries to simulate the countries DOSE does not cover.
  - Value lies in honest out-of-sample uncertainty, not in fitting the 83 covered countries.
  - No baseline or competition was found this session.
- **C4 yield.**
  - Input: daily/dekadal weather, soil moisture, fPAR/NDVI, soil and crop-mask features per admin unit-season. Output: yield.
  - Still open because the benchmark's authors say their ML baselines are illustrative, so no settled SOTA exists yet, and Uganda and Tanzania are missing for maize.
  - Student angle: pretrain on data-rich countries and transfer to data-poor ones under leave-one-year-out. Beating trend baselines is the bar to report against; whether ML beats trend is unverified here.
- **C5 IPC early warning.**
  - Formulate as ordinal phase or transition classification and compare against persistence and FEWS NET projections.
  - The reported pattern of lower macro-F1 at 3 months than at 7 months, and the weak results in crop-farming areas, are both research hooks.
  - Not a first project, because label and input licenses are unverified.
- **C6 dengue.**
  - Forecast weekly or monthly cases with prediction intervals, using climate covariates. The work is ensembling, handling extreme seasons, and transferring to countries that have only national series (subnational data exist for 40 of 102).
  - The sprint gives a ready protocol and a live leaderboard-like setting (IMDC26).
  - CC BY-SA means derived datasets must be shared alike.
- **C7 women's and children's indicators.**
  - Same pipeline as C1. Multi-task learning across child mortality, women's BMI and women's education gives gender-disaggregated small-area maps.
  - The post-2025 DHS disruption makes label-efficient updating, rather than accuracy on old labels, the open question.
  - SustainBench ships a `baseline_models` folder, but no numbers were retrieved and no competition was found this session.
- **C8 ELOM.**
  - A tabular, CC BY dataset with a policy question: which programme, practitioner and caregiver factors predict school readiness. That calls for interpretable and causal ML, not leaderboard ML.
  - If Round 1 (2021) is also open, it allows a temporal validation.
  - The data concern children, so the work needs ethical care and subgroup reporting.
- **C9 digital gender gaps.**
  - Small-n country and admin-1 regression with a validity caveat (Facebook use is not access). Only worth starting once the data and API terms are clarified.
- **C10 brick kilns.**
  - Train a YOLO-OBB-style detector on Sentinel-2, then study domain shift from India to Pakistan, Bangladesh and Afghanistan, and kiln change over time.
  - The labour link is indirect, so outputs must go to NGOs for ground verification, not straight to enforcement.

#### Recommended shortlist for a student or small team
1. C6, dengue (most open license plus a live benchmark).
2. C4, CY-Bench (permissive and harmonized, with no settled SOTA).
3. C8, Thrive by Five ELOM (CC BY, policy-relevant, cheap compute).
4. C1/C7 on SustainBench (well known; the contribution is rigorous out-of-distribution evaluation; flag the DHS-derived label terms).
5. C10, SentinelKilnDB (fresh NeurIPS 2025 benchmark; non-commercial license).

Avoid C5 and C9 as first projects until their licensing is resolved.

### Gaps
- SustainBench per-task baseline numbers and the leaderboard were not retrieved. The README points only to a `baseline_models` folder.
- IMDC team counts are unverified. "Six international teams (Brazil, Saudi Arabia, Spain, US)" for 2024 appears only in a search summary, and "15+ teams" for 2025 comes from one secondary source. Verify both in the medRxiv preprint.
- The 2024 Thrive by Five sample size was not stated on the DataFirst page, which refers to a technical manual. The only size seen is the Zindi challenge split (8,665 train and 3,600 test children).
- No baseline or competition was found this session for C2 (RWI audit) or C3 (DOSE). For C7, SustainBench ships a `baseline_models` folder, but no numbers were retrieved and no competition was found.
- The Mosqlimate/Infodengue sprint data license was not verified. Zenodo record [13328231](https://zenodo.org/records/13328231) appeared in search results but was not inspected.
- Not researched, possible extra candidates: CropHarvest and Fields of The World (crop/field mapping), Lacuna Fund/Zindi malaria microscopy, AfriMed-QA (medical LLM QA), DrivenData/Kaggle poverty-targeting competitions, and SDG 8 labour-market tasks (informal-employment nowcasting, skills extraction from job ads).
- Education leads not followed up: the Zindi AI4EAC education challenge (12,265 children, 2,217 facilities per search snippet; topic and license unknown) — [Zindi AI4EAC](https://zindi.africa/competitions/the-ai4eac-education-practice-challenge/data); World Bank SDI school data (license not checked); the license of the Wandera et al. school data.
- Not checked: whether the Thrive by Five Round 1 (2021) data are also openly licensed, and which round the Zindi challenge used.
- SDG target numbers in the table are my mapping. No official SDG-indicator documentation was consulted this session.

## 2. Which datasets are truly openly licensed (CC-BY, ODbL, public domain) vs. registration-gated (e.g., DHS)?

### Takeaway
Only four candidate datasets had their license read on a primary page this session:
- Thrive by Five 2024 (CC BY);
- OpenDengue (CC BY-SA);
- SustainBench raw data (CC-BY-SA 4.0);
- CY-Bench (EUPL-1.2, a copyleft license).

RWI and DOSE are CC BY 4.0 according to secondary catalogues only. SentinelKilnDB is open access but non-commercial (CC BY-NC 4.0). digitalgendergaps.org states no license. Zindi competition data are participation-gated.

DHS is in a worse position than registration-gated: the program itself was terminated in Feb 2025. That freezes a key label source for SDG 1/3/4/5 satellite benchmarks. It also leaves unclear the status of the DHS-derived labels that SustainBench appears to include in its CC-BY-SA release.

### Cited Findings
- **SustainBench** (VERIFIED): "The raw data can be downloaded from Google Drive and is released under a CC-BY-SA 4.0 license". No license is stated for processed datasets, and DHS terms are not mentioned — [SustainBench GitHub](https://github.com/sustainlab-group/sustainbench).
- **CY-Bench** (VERIFIED): "The CY-Bench dataset and the python library are licensed under EUPL-1.2" — [ESSD 2026](https://essd.copernicus.org/articles/18/3997/2026/). Users must also respect the terms of the underlying datasets (search summary) — [Zenodo 17279151](https://zenodo.org/records/17279151).
- **OpenDengue** (VERIFIED in the paper): "OpenDengue data is made available under a creative commons CC BY-SA licence. This allows all potential users (commercial and non commercial) to reuse and adapt the dataset with appropriate acknowledgement" — [Clarke et al. 2024](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10940302/fullTextXML). The GitHub page shows no license — [OpenDengue GitHub](https://github.com/OpenDengue/master-repo).
- **Thrive by Five Index 2024** (VERIFIED): "Creative Commons CC-BY attribution only access and use license", with a requirement to send DataFirst links to resulting publications. The page does not say whether registration is required to download — [DataFirst](https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1129/study-description).
- **Relative Wealth Index**: CC BY 4.0 on the UNDP GeoHub mirror — [UNDP GeoHub](https://geohub.data.undp.org/data/fcde6ab53a79657a27906b3248a1979d). "Not Specified" on the ICPAC copy — [ICPAC](https://geoportal.icpac.net/catalogue/csw_to_extra_format/a3ca19b2-3a0a-4b93-9b14-f4706f0a3dca/ethiopia-relative-wealth-index.html). The HDX original returned 403 — [HDX](https://data.humdata.org/dataset/relative-wealth-index).
- **DOSE V2.11**: CC BY 4.0 per the World Bank Reproducibility Repository — [WB RRR](https://reproducibility.worldbank.org/catalog/530) (search summary). The license field of the Zenodo record itself was not read.
- **SentinelKilnDB**: CC BY-NC 4.0, i.e. non-commercial only — [project page](https://sustainability-lab.github.io/sentinelkilndb); [HF card](https://huggingface.co/datasets/SustainabilityLabIITGN/SentinelKilnDB/blob/main/README.md) (search summary). Its imagery source, Sentinel-2, is described as free — same sources.
- **Digital Gender Gaps**: the homepage states no license or terms; there is only a privacy-policy link — [digitalgendergaps.org](https://www.digitalgendergaps.org/).
- **Zindi DataDrive2030 challenge**: data access appears to require participation, and the rules restrict use to the provided data and ban AutoML — [Zindi](https://zindi.africa/competitions/datadrive2030-early-learning-predictors-challenge) (search summary).
- **DHS**: the program was terminated on 24 Feb 2025 after USAID funding ended. A temporary bridge grant keeps some activities going, and the long-term future is uncertain — [APHRC KnowHub (Khaki et al. 2025)](https://knowhub.aphrc.org/items/15316f68-d5ae-42ca-addf-d6163e1bb7ff) (search summary). Surveys in 23 countries were disrupted — [Intellinews citing OWID](https://www.intellinews.com/usaid-funding-cuts-have-disrupted-crucial-demographic-and-health-surveys-in-23-countries-says-owid-392871/).
- **Imagery caveat**: the "Slavery from Space" trial relied on public Google Earth imagery, and the researchers were negotiating with satellite providers for more control over images — [Nottingham](https://www.nottingham.ac.uk/vision/vision-fighting-slavery-space) (search summary).

### Inferences
License tiers for the report:

| Tier | Meaning | Datasets |
|---|---|---|
| A | Open, commercial use allowed, read on a primary page | Thrive by Five 2024 (CC BY; whether download needs an account was not checked); OpenDengue (CC BY-SA); SustainBench raw data (CC-BY-SA 4.0; the README does not address terms for DHS-derived labels); CY-Bench (EUPL-1.2; underlying inputs keep their own terms) |
| A- | Open per a secondary catalogue only | RWI (CC BY 4.0, UNDP mirror); DOSE (CC BY 4.0, World Bank repository) |
| B | Open access, non-commercial | SentinelKilnDB (CC BY-NC 4.0) |
| C | License unknown | digitalgendergaps.org; IPC/FEWS NET-derived training sets; Mosqlimate sprint data |
| D | Gated | DHS microdata (registration, per the brief, not re-verified; program terminated); Zindi competition data (participation and rules) |

- **Copyleft obligations.** CC BY-SA (OpenDengue, SustainBench) and EUPL-1.2 (CY-Bench) are copyleft, so any released derivative dataset must carry the same terms. EUPL is a software license applied here to data, which is unusual, and the underlying inputs (AgERA5, GLDAS and others) keep their own terms.
- **DHS-derived labels.** SustainBench's CC-BY-SA statement covers "raw data". Whether DHS-derived cluster labels can legally be relicensed that way is not addressed on the README. Treat them as usable for research but not cleanly "open" without confirmation from the maintainers.
- **Code vs data.** Code licenses do not cover data: `subincomeR` is MIT while DOSE is CC BY, and SustainBench's code is MIT while its data is CC-BY-SA.
- **Free imagery.** Free Sentinel-2/Landsat inputs are what keep imagery-based candidates open end to end. Pipelines that rely on Google Earth or other commercial tiles inherit redistribution restrictions.

### Gaps
- The authoritative HDX license field for RWI could not be read (HTTP 403).
- Not re-verified: DHS microdata access terms (registration, approval) and whether existing DHS datasets are still downloadable as of Nov 2026.
- The license field of the DOSE V2.11 Zenodo record (10.5281/zenodo.16313760) was not read directly.
- The SentinelKilnDB license came from search summaries of the project and HF pages, not a direct fetch.
- The license on the Zindi competition data page was not read.
- The licensing and post-USAID-cut availability of FEWS NET and IPC data were not checked, nor were World Bank LSMS terms.
- The OpenDengue v1.3 Figshare record's license was not directly confirmed. The paper's CC BY-SA statement covers v1.2.

## 3. What are SOTA results and known gaps (generalization, fairness, label scarcity)?

### Takeaway
Where numbers exist, the field is "good in-distribution, weak out-of-distribution":
- Poverty-map gains from new architectures are slight, and country-held-out tests are rare.
- Food-crisis models match FEWS NET in pastoral zones but perform poorly in crop-farming zones.
- Dengue forecasting relies on ensembles to survive atypical outbreaks.
- CY-Bench has no settled SOTA yet.

Label scarcity got worse in 2025 when DHS was terminated, which makes label-efficient and transfer methods the most valuable contributions.

### Cited Findings
- **Poverty mapping, generalization.**
  - KidSat's spatial split holds out clusters, not countries, and its authors recommend leave-one-country-out — [KidSat](https://arxiv.org/pdf/2407.05986) (search summary).
  - Across 37 DHS surveys, graph neural networks over AlphaEarth embeddings gave only slight gains over image-only baselines — [arXiv 2511.01408](https://arxiv.org/abs/2511.01408) (search summary).
  - Structural-poverty models explained 72-78% of village-level variation in a four-country pilot — [Cornell](https://news.cornell.edu/stories/2025/02/structural-poverty-maps-could-steer-help-worlds-neediest) (search summary).
- **Local accuracy and fairness.** RWI-type multi-country models have given inaccurate estimates in specific locations and often ignore local context — [ScienceDirect 2025](https://sciencedirect.com/science/article/pii/S266601722500104X?via=ihub%3D). Cross-city slum segmentation generalizes poorly, and unlabeled data adds about 10% — [ACM 2025](https://dl.acm.org/doi/10.1145/3748699.3749772) (search summary).
- **Crop yield.**
  - CY-Bench evaluates with leave-one-year-out (NRMSE, MAPE, R²). Its ML results are "only illustrative", with a full comparison deferred.
  - Coverage holes include Uganda, Tanzania and Ukraine for maize.

  Source: [ESSD 2026](https://essd.copernicus.org/articles/18/3997/2026/).
- **Food crises.**
  - Ethiopia transitions: macro-F1 0.61 at 7 months vs 0.51 at 3 months — [Utrecht](https://research-portal.uu.nl/en/publications/forecasting-transitions-in-the-state-of-food-security-with-machin/).
  - Horn of Africa XGBoost: on par with FEWS NET in pastoral and agropastoral areas, poor in crop-farming areas — [Busker et al. 2024](https://down2earth.eri.ucsb.edu/assets/pdfs/publications/Busker_etal_2024.pdf).
  - News features carried a signal about 5 months ahead in South Sudan — [World Bank blog](https://blogs.worldbank.org/en/opendata/predicting-food-crisis-outbreaks-using-natural-language-processing-news-streams) (all search summaries).
- **Dengue.**
  - Ensembles improved forecasts, especially under extreme or atypical outbreaks, and the sprint outputs fed Brazil's Ministry of Health planning — [BSC](https://ess.bsc.es/news/new-models-improve-dengue-forecasting-in-brazil-amid-unprecedented-outbreaks); [medRxiv](https://www.medrxiv.org/content/10.1101/2025.05.12.25327419.full.pdf) (search summary).
  - On the data side, subnational series exist for only 40 of 102 OpenDengue countries, Tycho stops in 2012, and PLISA has public subnational data for 9 countries — [Clarke et al. 2024](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10940302/fullTextXML).
- **Gender gaps.** Facebook-based plus offline models best predict internet gender gaps — [EconPapers](https://econpapers.repec.org/RePEc:eee:wdevel:v:107:y:2018:i:c:p:189-209). The index measures Facebook use, not access — [ITU Journal](https://www.itu.int/en/publications/Documents/tsb/2018-ITU_Journal-ICT_Discoveries/Issue-02/files/basic-html/page49.html) (search summaries).
- **Brick kilns.** The project claims r = 0.94 against official Uttar Pradesh counts, while its instance counts disagree across sources — [SentinelKilnDB](https://sustainability-lab.github.io/sentinelkilndb). Satellite detection cannot confirm forced labour without ground checks — [Nottingham](https://www.nottingham.ac.uk/vision/vision-fighting-slavery-space) (search summaries).
- **Label scarcity.** DHS was terminated on 24 Feb 2025, and surveys were disrupted in 23 countries — [APHRC KnowHub](https://knowhub.aphrc.org/items/15316f68-d5ae-42ca-addf-d6163e1bb7ff); [Intellinews](https://www.intellinews.com/usaid-funding-cuts-have-disrupted-crucial-demographic-and-health-surveys-in-23-countries-says-owid-392871/).

### Inferences
Cross-cutting open problems, roughly by how tractable they are for a small team:
1. **Out-of-distribution evaluation as the default.** Many published numbers use cluster-, region- or random splits. Leave-one-country-out (C1, C3, C7, C10), leave-one-year-out (C4) and held-out outbreak seasons (C6) are where performance drops, so a careful OOD re-evaluation is itself a publishable contribution.
2. **Label-efficient updating after DHS.** Foundation-model embeddings (AlphaEarth-type) plus few-shot recalibration, self-training and transfer from labeled to unlabeled countries can keep maps current without new surveys. Non-DHS open labels (DOSE, OpenDengue, Thrive by Five, CY-Bench yields) are safer training targets.
3. **Subgroup and local error reporting (fairness).** Errors should be reported by urban/rural, wealth decile, region and sex. The evidence that global wealth maps mis-estimate specific places suggests systematic, not random, error.
4. **Probabilistic, decision-relevant outputs.** Dengue sprints and IPC early warning reward calibrated intervals and lead-time trade-offs over point accuracy. Ensembles are the current practical SOTA for dengue.
5. **Benchmark hygiene.** Results across papers are often not comparable because of different splits, label versions (OpenDengue versions every six months; DOSE v2 vs V2.11) and spatial autocorrelation leakage. Pinning versions and splits is low-cost and high-value.

### Gaps
- No concrete SOTA numbers (e.g., R² for SustainBench 1A in-country vs out-of-country) were retrieved. They would require the SustainBench paper or leaderboard.
- The work on urban-rural disparities in satellite poverty maps (e.g., Aiken et al., FAccT 2023) was not retrieved. The fairness point above rests on the 2025 perspective and the slum study only.
- Quantitative IMDC 2024/2025 scores (e.g., WIS/CRPS per state) and how ensembles ranked against single models were not retrieved.
- The CY-Bench appendix (characters after 100k) was not read and may contain baseline tables.
- Papers with Code was not consulted. It is reportedly discontinued, which was not verified this session.
- Many findings above rest on search-engine summaries rather than full papers (flagged inline). The full texts of KidSat, arXiv 2511.01408, Busker et al. 2024 and the IMDC preprint should be read before any numbers are quoted in the final report.
