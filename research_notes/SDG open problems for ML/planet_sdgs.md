# Planet & Environment SDGs (6, 7, 11, 12, 13, 14, 15): Open Problems for ML with Openly Licensed Data

Research date: 2026-11-13. Licenses marked "API-verified" were read directly from the Zenodo, Hugging Face, GitHub or GBIF REST API, or from the repository landing page, on that date. Licenses marked "snippet" come from search-result text only and were not opened. For snippet-level claims, the linked URL is the most likely source among the search results, not a confirmed one.

Nine candidates (C1 to C9) are carried through all three sections. Four alternates are listed at the end of KQ1. Their evidence was too thin to include as full candidates.

---

## KQ1. Which problems are still unsolved and can be framed as ML tasks on open data?

### Takeaway
Nine candidates are carried forward, but the evidence behind them is uneven:
- **Fully supported** (open dataset + license + benchmark result + cited weakness): C1 methane plumes, C2 ungauged floods, C5 marine litter and oil spills, C8 wildfire spread, C9 ClimSim emulation.
- **Partly supported**: C3 SAR deforestation has a dataset and cited weaknesses but no benchmark numbers. C4 biodiversity has datasets and a competition, but no retrieved scores.
- **Data-only**: C6 solar nowcasting and C7 air quality. Open datasets are verified, but no baselines or leaderboards were retrieved.

### Cited Findings

#### C1. Methane super-emitter plume detection from imaging spectrometers and Sentinel-2 (SDG 13, also 7 and 12)
- **STARCOP dataset** (*Scientific Reports* 2023): an ML-ready set of methane plumes with manually refined annotations on AVIRIS-NG hyperspectral data, plus simulated WorldView-3 views of the same scenes for benchmarking hyperspectral against multispectral sensors — [Zenodo 7863343](https://zenodo.org/records/7863343); [PubMed 37978332](https://www.pubmed.gov/37978332/)
- **License:** dataset CC BY-NC 4.0 (API-verified, published 2023-10-16); code GPL-3.0 (API-verified); trained models also CC BY-NC 4.0 (model card) — [Zenodo](https://zenodo.org/records/7863343); [GitHub spaceml-org/STARCOP](https://github.com/spaceml-org/STARCOP); [HF isp-uv-es/starcop](https://huggingface.co/isp-uv-es/starcop/blob/main/README.md?code=true)
- **Splits:** a held-out test set, with training data split by difficulty. Plumes with source emission qplume ≥ 1000 are "easy"; qplume < 1000 (small plumes) are "hard". The snippet did not give units — [Zenodo 7863343](https://zenodo.org/records/7863343)
- **Transfer result:** the model transferred zero-shot to NASA EMIT despite different spectral and spatial resolution, gaining 40% F1 over the baseline on an annotated EMIT subset (snippet) — [PubMed 37978332](https://www.pubmed.gov/37978332/)
- **Sentinel-2 follow-up:** an ESA study built STARCOP-SEN2, real Sentinel-2 images with validated plumes over Turkmenistan and Algeria, which have persistent emissions. The authors call their MultiSTARCOP-SEN2 the "first automatic model" to detect plumes in Sentinel-2 without multi-temporal information. This is the project's own claim. — [ESA STARCOP executive summary](https://nebula.esa.int/sites/default/files/neb_tec_study/1482/public/C4000138110ExS.pdf)

#### C2. Streamflow and flood forecasting in ungauged basins (SDG 6, 11, 13)
- **Caravan** (*Scientific Data* 2023):
  - 6,830 catchments drawn from CAMELS (US), CAMELS-AUS, -BR, -CL, -GB, HYSETS and LamaH-CE.
  - Only basins between 100 and 2,000 km² are included.
  - Built for benchmarking hydrological models.
  - Released under CC BY 4.0 on Zenodo and Google Cloud.
  - Source: [Caravan, Sci. Data](https://www.nature.com/articles/s41597-023-01975-w)
- **Count conflict:** Fathom's page gives 6,380 watersheds, which conflicts with the paper's 6,830. Use 6,830 — [Fathom](https://www.fathom.global/academic-papers/caravan-dataset-for-large-sample-hydrology/)
- **GRDC-Caravan extension:** 5,356 catchments in 25 countries. Because the GRDC database license is restrictive, only gauges with permissive licenses were included. Each Caravan extension ships its own license file. — [ESSD preprint essd-2024-427](https://essd.copernicus.org/preprints/essd-2024-427/essd-2024-427.pdf)
- **State of the art** (Nearing et al., *Nature* 627:559–563, 2024): AI forecasting reaches reliability on extreme river events in ungauged watersheds at up to 5-day lead time, comparable to or better than GloFAS nowcasts (0-day lead). GloFAS is described as the current state of the art for real-time global hydrological prediction. — [Nature](https://www.nature.com/articles/s41586-024-07145-1)
- **Caveat that favours GloFAS:** GloFAS metrics were computed over a mix of gauged and ungauged locations and a mix of calibration and validation periods — [Nature](https://www.nature.com/articles/s41586-024-07145-1)
- **Rarer events:** on 5-year return-period events, the model's precision and recall were similar to or better than GloFAS on 1-year events. This is reported in the blog but "not shown" in the main text. The model runs in an operational early-warning system with free public forecasts in more than 80 countries. — [Google Research blog, 2024-03-20](https://blog.research.google/2024/03/using-ai-to-expand-global-access-to.html); [Nature](https://www.nature.com/articles/s41586-024-07145-1)

#### C3. Tropical deforestation and forest-disturbance detection from SAR time series (SDG 15, also 13)
- **BraDD-S1TS** (ISPRS Annals 2023): about 25,000 Sentinel-1 image sequences paired with deforestation masks derived from PRODES, released under CC BY 4.0 (snippet; PDF text extraction failed). The authors note that the operational RADD and GLAD alert systems use traditional ML. — [ISPRS Annals X-1-W1-2023-835](https://isprs-annals.copernicus.org/articles/X-1-W1-2023/835/2023/isprs-annals-X-1-W1-2023-835-2023.pdf)
- **GFW Integrated Deforestation Alerts:** combine GLAD-L, GLAD-S2 and RADD into one layer, licensed CC BY 4.0 per the GFW and Open Net Zero metadata — [GFW Data API](https://data-api.globalforestwatch.org/dataset/gfw_integrated_alerts); [Open Net Zero](https://opennetzero.org/world-resources-institute/integrated-deforestation-alerts)
- **RADD:** Sentinel-1 radar alerts from WUR, limited to primary humid tropical forest, with a 0.1 ha minimum mapping unit — [Open Net Zero RADD](https://opennetzero.org/world-resources-institute/deforestation-alerts-radd); [GEE community catalog](https://gee-community-catalog.org/projects/radd/)
- **Alerts are not confirmed deforestation** and do not distinguish human-caused from other disturbance (snippet) — [Open Net Zero RADD](https://opennetzero.org/world-resources-institute/deforestation-alerts-radd)

#### C4. Biodiversity monitoring: species ID from camera traps and bioacoustics, plus occurrence data (SDG 15, also 14)
- **Camera traps:** LILA BC's Snapshot Serengeti is released under the Community Data License Agreement, permissive variant (verified from the page) — [LILA Snapshot Serengeti](https://lila.science/datasets/snapshot-serengeti)
- **Bioacoustics:** the BirdSet benchmark on Hugging Face is CC BY-NC 4.0 and not gated (API-verified) — [HF DBD-research-group/BirdSet](https://huggingface.co/datasets/DBD-research-group/BirdSet)
- **BirdCLEF+ 2025 competition** (snippet):
  - Scored by macro-averaged ROC-AUC, with a $50,000 prize pool.
  - Inference had to run CPU-only within 90 minutes on Kaggle.
  - Sources: [ImageCLEF BirdCLEF 2025](https://www.imageclef.org/BirdCLEF2025); [arXiv 2507.08236](https://arxiv.org/pdf/2507.08236)
- **BirdCLEF+ 2025 top-3 solutions** (snippet): CNN/SED hybrids, pseudo-labeling and self-training, external data, aggressive augmentation, and smoothing at inference — [Benhamou top-3 review slides](https://www.lamsade.dauphine.fr/~ebenhamou/Becoming_a_Kaggle_Master/static/slides/Birdclef_2025_top3_solution_review.pdf)
- **BirdCLEF+ 2025 2nd place** (snippet): transfer learning plus semi-supervised distillation — [CEUR-WS Vol-4038 paper 256](https://ceur-ws.org/Vol-4038/paper_256.pdf)
- **GBIF:** 3,894,036,186 occurrence records (API-verified, 2026-11-13). The "iNaturalist Research-grade Observations" dataset on GBIF is CC BY-NC 4.0 (API-verified). — [GBIF occurrence API](https://api.gbif.org/v1/occurrence/search?limit=0); [GBIF dataset API](https://api.gbif.org/v1/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)

#### C5. Marine litter and oil-spill segmentation from Sentinel-2 (SDG 14, also 12 and 6)
- **MARIDA** (Kikaki et al., *PLOS ONE* 2022):
  - 63 Sentinel-2 scenes from 2015–2021, cut into 1,381 patches of 256×256 px with 837,357 annotated pixels.
  - 15 classes: Marine Debris, Dense and Sparse Sargassum, Natural Organic Material, Ship, Clouds, Cloud Shadows, Marine Water, Sediment-Laden, Turbid and Shallow Water, Foam, Waves, Wakes, and Mixed Water.
  - Source: [PMC8740969 (read via Europe PMC full text)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8740969)
- **MARIDA baselines:** Random Forest and U-Net for weakly supervised pixel-level segmentation. The U-Net input takes 11 Rayleigh-corrected Sentinel-2 bands, and IoU is the main metric. — [PMC8740969](https://pmc.ncbi.nlm.nih.gov/articles/PMC8740969)
- **MARIDA license:** dataset CC BY 4.0 (API-verified, Zenodo v1.0.0, 2021-08-01); code MIT (API-verified) — [Zenodo 5151941](https://zenodo.org/record/5151941); [GitHub marine-debris](https://github.com/marine-debris/marine-debris.github.io)
- **Why MARIDA is still open:**
  - Annotations at 10 m resolution are not pure pixels; some are sparse debris or debris under thin cloud.
  - The paper says separating debris from ships and foam spectrally "is not straightforward".
  - Natural Organic Material behaves spectrally like Marine Debris and follows the same linear spatial patterns.
  - Source: [PMC8740969](https://pmc.ncbi.nlm.nih.gov/articles/PMC8740969)
- **MADOS** (2024, Marine Debris and Oil Spill):
  - 174 Sentinel-2 scenes from 2015–2022 across 47 tiles worldwide, about 1.5M annotated pixels, 15 classes including Oil Spill, Marine Debris, Sargassum and Jellyfish.
  - Dataset CC BY 4.0 (API-verified, 2024-02-16). Code at github.com/gkakogeorgiou/mados (license not checked).
  - Sources: [MADOS project page](https://marine-pollution.github.io); [Zenodo 10664073](https://zenodo.org/records/10664073)

#### C6. Short-term solar PV nowcasting from sky images (SDG 7)
- **SKIPP'D** (Stanford):
  - Three years (2017–2019) of 64×64 sky images from a ground fish-eye camera.
  - Paired with power output from a 30 kW rooftop PV array about 125 m away, both logged every minute.
  - High-resolution raw data (2048×2048 at 20 fps) is also available.
  - License CC BY 4.0 (from the repository landing page).
  - The authors state the aim of "a standardized benchmark for evaluating and comparing different solar forecasting models".
  - Sources: [Stanford Digital Repository dj417rh1007](https://purl.stanford.edu/dj417rh1007); [arXiv 2207.00913](https://arxiv.org/abs/2207.00913)
- **TorchGeo** ships a SKIPP'D dataset loader (MIT license; covers the loader code only) — [torchgeo docs](https://torchgeo.readthedocs.io/en/v0.5.0/_modules/torchgeo/datasets/skippd.html)
- **Open Climate Fix `uk_pv`** on Hugging Face: CC BY 4.0, gated with automatic approval, last modified 2025-10-08 (API-verified) — [HF openclimatefix/uk_pv](https://huggingface.co/datasets/openclimatefix/uk_pv)

#### C7. Ground-level air-quality estimation where monitors are sparse (SDG 11, also 3)
- **Evidence status:** this candidate is a pairing of open sources (OpenAQ stations + Sentinel-5P) that I proposed, not an existing benchmark. No baseline, leaderboard, or cited statement of what is still open was retrieved.
- **OpenAQ licensing:**
  - No single license; terms depend on each original provider.
  - The API reports the license for each monitoring location.
  - OpenAQ ingests only openly licensed data (e.g., CC0, CC BY 4.0).
  - Attribution to OpenAQ is required, and commercial users are asked to contact OpenAQ.
  - Sources: [OpenAQ Data Policy](https://docs.openaq.org/docs/data-policy); [OpenAQ FAQ](https://docs.openaq.org/about/faq); [OpenAQ Terms](https://docs.openaq.org/about/terms)
- **Satellite predictors:** Copernicus Sentinel data, which include Sentinel-5P, are free, full and open to any individual or organisation. Attribution is required, with "Contains modified Copernicus Sentinel data [Year]" for derived products. — [Copernicus Sentinel data licence](https://ewds.climate.copernicus.eu/licences/ec-sentinel); [CDSE Terms](https://dataspace.copernicus.eu/node/10)

#### C8. Next-day wildfire spread prediction (SDG 13, 15, 11)
- **WildfireSpreadTS** (Gerard et al., NeurIPS 2023 Datasets & Benchmarks):
  - 13,607 images across 607 US fire events, January 2018 to October 2021.
  - The paper flags highly imbalanced and noisy labels.
  - Sources: [NeurIPS 2023 paper](https://papers.neurips.cc/paper_files/paper/2023/file/ebd545176bdaa9cd5d45954947bd74b7-Paper-Datasets_and_Benchmarks.pdf); [NeurIPS poster](https://neurips.cc/virtual/2023/poster/73593)
- **License:** CC BY 4.0 (API-verified, Zenodo v1.0, 2023-10-25) — [Zenodo 8006177](https://zenodo.org/records/8006177)

#### C9. ML emulation of sub-grid atmospheric physics (ClimSim) (SDG 13)
- **ClimSim** low-res and high-res datasets on Hugging Face: both CC BY 4.0 and not gated (API-verified) — [HF LEAP/ClimSim_low-res](https://huggingface.co/datasets/LEAP/ClimSim_low-res); [HF LEAP/ClimSim_high-res](https://huggingface.co/datasets/LEAP/ClimSim_high-res)
- **Kaggle "LEAP – Atmospheric Physics using AI (ClimSim)":** ran about three months in summer 2024 with roughly 700 teams and a $50,000 prize pool. The competition paper's title frames the goal as "hybrid physics-ML climate simulation". — [arXiv 2511.20963v2](https://arxiv.org/html/2511.20963v2)

#### Alternates (evidence too thin for a full card)
- **Dark-vessel and illegal-fishing detection (SDG 14):** xView3-SAR (NeurIPS 2022 D&B) has nearly 1,000 analysis-ready Sentinel-1 scenes and is described as the largest labeled SAR dataset for vessels and ocean structures. Data is at iuu.xview.us; the first-place code is MIT (API-verified); the reference repo's license is NOASSERTION. **No data license found.** — [NeurIPS 2022](https://proceedings.neurips.cc/paper_files/paper/2022/hash/f4d4a021f9051a6c18183b059117e8b5-Abstract.html); [arXiv 2206.00897](https://arxiv.org/abs/2206.00897v4); [GitHub xView3_first_place](https://github.com/DIUx-xView/xView3_first_place)
- **Harmful algal bloom severity from satellite (SDG 6, 14):** NASA/DrivenData's "Tick Tick Bloom" asked teams to detect and classify the severity of cyanobacteria blooms in small inland water bodies from public satellite, climate and elevation data. The winners' write-up notes that regions and data providers have distinct bloom patterns. **Scores and data license not retrieved.** — [DrivenData winners blog](https://blog.drivendata.org/blog/tick-tick-bloom-challenge-winners)
- **Wind farm power forecasting (SDG 7):** SDWPF (KDD Cup 2022) covers 134 turbines over about 245 days of 10-minute SCADA from Longyuan Power, hosted on Baidu AI Studio. **Dataset license unknown.** An aggregator lists CC BY-NC-ND 4.0 for the arXiv paper, which may not apply to the data. — [arXiv 2208.04360](https://arxiv.org/abs/2208.04360v1); [fugumt aggregator](https://fugumt.com/fugumt/paper_check/2208.04360v1_enmode)
- **Urban heat island / land-surface temperature (SDG 11):** not researched this session (budget).

### Inferences

**Candidate summary.** The SDG mapping, ML framing and feasibility columns are my own judgments. Dataset and license facts are sourced above. SDG target text was not re-fetched this session; see Gaps.

| # | Problem | SDG targets (my mapping) | ML formulation (inputs → outputs) | Primary open dataset (license) | Benchmark / competition | Feasibility for a student or small team |
|---|---|---|---|---|---|---|
| C1 | Methane plume detection | 13.2; 7 (energy-sector emissions); 12.4 / 11.6 (landfills) | Semantic segmentation: hyperspectral (AVIRIS-NG/EMIT) or Sentinel-2 bands → plume mask. Optional regression of emission rate. | STARCOP (**CC BY-NC 4.0**) | STARCOP easy/hard splits; EMIT zero-shot transfer | **Medium-hard.** Large hyperspectral volumes; non-commercial license; Sentinel-2 detection is the harder, more open variant. |
| C2 | Floods in ungauged basins | 6.5, 11.5, 13.1 | Sequence regression: daily meteorological forcings + static catchment attributes → streamflow; evaluate on held-out basins (out-of-sample in space) | Caravan (**CC BY 4.0**) | Nearing 2024 vs GloFAS | **High.** Tabular time series and modest compute; open questions on extremes and transfer to data-poor regions. |
| C3 | Deforestation from SAR | 15.1, 15.2; 13.2 | Segmentation or change detection on time series: Sentinel-1 sequence → deforestation mask. Variants: driver attribution, risk forecasting. | BraDD-S1TS (**CC BY 4.0**, snippet); GFW alerts (**CC BY 4.0**) as weak labels | No public leaderboard found | **Medium.** SAR preprocessing; labels are alerts or PRODES masks rather than confirmed field truth. |
| C4 | Species ID and biodiversity | 15.5, 15.7; 14.2 | Image classification (camera traps); multi-label audio tagging (soundscapes); species distribution modeling (occurrences + covariates) | Snapshot Serengeti (**CDLA-Permissive**); BirdSet (**CC BY-NC 4.0**); GBIF (**per dataset**) | BirdCLEF+ 2025 (macro ROC-AUC, CPU-only inference) | **High** for camera traps; **medium** for bioacoustics under the CPU and time limits. |
| C5 | Marine litter and oil spills | 14.1; 12.5; 6.3 | Pixel-wise semantic segmentation: Sentinel-2 bands (MARIDA's U-Net uses 11) → 15 classes | MARIDA, MADOS (**CC BY 4.0**) | MARIDA RF/U-Net baselines; MADOS MariNeXt | **High.** Small dataset; strong classical baseline to beat; the confusion with Natural Organic Material is a clear research hook. |
| C6 | Solar PV nowcasting | 7.2 | Image + time-series regression: past sky-image sequence + past PV → PV power 15 min ahead (probabilistic variant) | SKIPP'D (**CC BY 4.0**); OCF uk_pv (**CC BY 4.0**, gated with automatic approval) | No verified leaderboard | **High.** 64×64 images and laptop-scale compute. |
| C7 | Surface air quality | 11.6; 3.9 | Spatial regression or gap-filling: Sentinel-5P columns + meteorology + land use → station NO₂/PM2.5; out-of-region validation | OpenAQ (**per-source open licenses**); Sentinel-5P (**Copernicus free/full/open**) | None verified this session | **Medium.** Heavy data engineering; license bookkeeping per station. |
| C8 | Wildfire spread | 13.1, 15.1, 11.5 | Binary segmentation: multi-day multimodal rasters (active fire, weather, vegetation, topography) → next-day fire mask | WildfireSpreadTS (**CC BY 4.0**) | AP-based benchmarks; WildfireSpreadBench (2026) | **High.** Moderate size; well-documented baselines; evaluation design is itself a research topic. |
| C9 | Climate physics emulation | 13.1, 13.3 | Multi-output column regression: atmospheric state profiles → sub-grid tendencies. Hard part: online coupled stability. | ClimSim (**CC BY 4.0**) | Kaggle LEAP 2024 | **Medium-hard.** Very large data; offline gains may not transfer online. |

- The SDG coverage is uneven:
  - SDG 12 is served only indirectly: marine litter (C5) and methane from waste (C1).
  - SDG 11 is served by C7 and by the disaster parts of C2 and C8.
  - A dedicated waste-sorting or urban-heat candidate would need another search pass.
- Three candidates have the cleanest licenses plus a ready benchmark: C2, C5 and C8, all CC BY 4.0. These are the lowest-risk student projects.
- C1 and C4 have high impact but non-commercial data licenses.

### Gaps
- The official SDG target wording (e.g., 14.1 on marine debris, 15.2 on deforestation, 7.2 on renewable share) was not fetched this session. The target mappings come from background knowledge and should be checked at sdgs.un.org.
- No verified recent benchmark or SOTA numbers were found for C6 (SKIPP'D or OCF PVNet baselines), C7 (air quality), or C3 (BraDD-S1TS: the PDF text could not be extracted).
- The units for STARCOP's qplume = 1000 split, and the STARCOP-SEN2 dataset license, were not found.
- Not researched for budget reasons: urban heat islands; waste-sorting image datasets (e.g., TACO, ZeroWaste); coral reef mapping; GEO-Bench, WeatherBench 2 and BigEarthNet details; Climate Change AI workshop paper surveys.

---

## KQ2. Which datasets are truly openly licensed?

### Takeaway
Most purpose-built benchmarks here are genuinely open (CC BY 4.0 or CDLA-Permissive): Caravan, MARIDA, MADOS, WildfireSpreadTS, ClimSim, SKIPP'D, OCF uk_pv and GFW alerts. BraDD-S1TS is also CC BY 4.0, but only per a search snippet. The base satellite archives are also open with attribution: Copernicus Sentinel, and NASA Earthdata with no restrictions.

Several high-value sources are only open-access under non-commercial licenses: STARCOP, BirdSet, and the iNaturalist research-grade data on GBIF. Aggregators such as OpenAQ and GBIF license per source or per dataset, so they must be checked record by record.

### Cited Findings

**Verified open (attribution-only or permissive)**
- **Caravan:** CC BY 4.0 (Zenodo and GCP). Extensions carry their own licenses; GRDC-Caravan includes only permissively licensed gauges. — [Sci. Data](https://www.nature.com/articles/s41597-023-01975-w); [ESSD preprint](https://essd.copernicus.org/preprints/essd-2024-427/essd-2024-427.pdf)
- **MARIDA:** CC BY 4.0 (API-verified) — [Zenodo 5151941](https://zenodo.org/record/5151941)
- **MADOS:** CC BY 4.0 (API-verified) — [Zenodo 10664073](https://zenodo.org/records/10664073)
- **WildfireSpreadTS:** CC BY 4.0 (API-verified) — [Zenodo 8006177](https://zenodo.org/records/8006177)
- **ClimSim** low-res and high-res: CC BY 4.0, not gated (API-verified) — [HF ClimSim_low-res](https://huggingface.co/datasets/LEAP/ClimSim_low-res); [HF ClimSim_high-res](https://huggingface.co/datasets/LEAP/ClimSim_high-res)
- **SKIPP'D:** CC BY 4.0 (from the repository landing page) — [Stanford PURL](https://purl.stanford.edu/dj417rh1007)
- **Open Climate Fix `uk_pv`:** CC BY 4.0, gated with automatic approval (API-verified) — [HF openclimatefix/uk_pv](https://huggingface.co/datasets/openclimatefix/uk_pv)
- **LILA Snapshot Serengeti:** Community Data License Agreement, permissive variant (from the dataset page) — [LILA](https://lila.science/datasets/snapshot-serengeti)
- **GFW Integrated Deforestation Alerts:** CC BY 4.0 (from metadata pages) — [GFW Data API](https://data-api.globalforestwatch.org/dataset/gfw_integrated_alerts); [Open Net Zero](https://opennetzero.org/world-resources-institute/integrated-deforestation-alerts)
- **BraDD-S1TS:** CC BY 4.0 (snippet only) — [ISPRS Annals](https://isprs-annals.copernicus.org/articles/X-1-W1-2023/835/2023/isprs-annals-X-1-W1-2023-835-2023.pdf)
- **Copernicus Sentinel data:** free, full and open to any person or organisation, with required attribution ("Contains modified Copernicus Sentinel data [Year]") — [Copernicus Sentinel data licence](https://ewds.climate.copernicus.eu/licences/ec-sentinel); [CDSE Terms](https://dataspace.copernicus.eu/node/10)
- **NASA Earthdata:** "While there are no restrictions on the use of these data, data users are very strongly urged to cite the data used" — [NASA Earthdata data use guidance](https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-use-guidance)

**Open access but non-commercial (not fully open)**
- **STARCOP:** dataset CC BY-NC 4.0 (API-verified); models CC BY-NC 4.0; code GPL-3.0 — [Zenodo 7863343](https://zenodo.org/records/7863343); [HF model card](https://huggingface.co/isp-uv-es/starcop/blob/main/README.md?code=true); [GitHub](https://github.com/spaceml-org/STARCOP)
- **BirdSet:** CC BY-NC 4.0 (API-verified) — [HF BirdSet](https://huggingface.co/datasets/DBD-research-group/BirdSet)
- **"iNaturalist Research-grade Observations" on GBIF:** CC BY-NC 4.0 (API-verified) — [GBIF dataset API](https://api.gbif.org/v1/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)

**License varies per record or source**
- **OpenAQ:**
  - The license depends on the original provider and is exposed per location in the API.
  - Only openly licensed data is ingested, e.g., CC0 or CC BY 4.0.
  - Attribution to OpenAQ is required; commercial users should contact OpenAQ.
  - Sources: [OpenAQ Data Policy](https://docs.openaq.org/docs/data-policy); [FAQ](https://docs.openaq.org/about/faq); [Terms](https://docs.openaq.org/about/terms)
- **GBIF:** the license is set per dataset. The non-commercial iNaturalist example above shows that GBIF data is not uniformly open. — [GBIF dataset API](https://api.gbif.org/v1/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)

**License not found or unverified**
- **xView3-SAR data:** no data license found. The first-place code is MIT; the reference repo is NOASSERTION. The site text only mentions "license constraints" in another context. — [GitHub xView3_first_place](https://github.com/DIUx-xView/xView3_first_place); [GitHub xview3-reference](https://github.com/DIUx-xView/xview3-reference); [iuu.xview.us](https://iuu.xview.us/)
- **SDWPF (KDD Cup 2022 wind):** dataset license not found. An aggregator lists CC BY-NC-ND 4.0, which probably refers to the paper. — [arXiv 2208.04360](https://arxiv.org/abs/2208.04360v1); [fugumt](https://fugumt.com/fugumt/paper_check/2208.04360v1_enmode)
- **ERA5:** a 2024 change to CC BY 4.0 could not be confirmed. Search returned only a secondary, unofficial source saying Copernicus Climate Data Store data allow free reuse, including commercial, with attribution; it does not mention CC BY 4.0. — [CASRAI guide (secondary)](https://casrai.org/guides/copernicus-climate-data-store-c3s)
- **TreeOfLife-10M** (Imageomics): no license tag in the HF API metadata — [HF API result, imageomics/TreeOfLife-10M](https://huggingface.co/datasets/imageomics/TreeOfLife-10M)

### Inferences
- **Open data, restrictive derivatives.** Raw Earth observation is the most open layer (Sentinel, NASA). Restrictions tend to enter through labels and derived ML datasets (STARCOP NC) and through community-sourced media (BirdSet, iNaturalist NC). A student can build a fully open project by deriving labels from CC BY products: GFW alerts, PRODES-based BraDD, and Caravan gauges.
- **Code vs. data licenses.** Code licenses (MIT, GPL) are frequently confused with data licenses in aggregator listings, as with xView3, STARCOP and SKIPP'D. Always check the data repository record itself (Zenodo, HF or PURL).
- **Gated HF datasets** (OCF uk_pv) carry a CC BY 4.0 license tag. I did not inspect the gate's access terms, so whether the gate adds conditions beyond CC BY is unverified.

### Gaps
- No primary source was retrieved for ERA5, Sentinel-5P-specific, Landsat/USGS or GEDI license terms. The Copernicus Sentinel licence covers Sentinel-5P only by its general scope.
- No licenses were retrieved for BirdCLEF or Kaggle competition data, GeoLifeCLEF, iWildCam/WILDS, BigEarthNet v2, Sen1Floods11, Kuro Siwo, TACO, or the Tick Tick Bloom data.
- Whether non-commercial licenses count as "open" depends on the definition used. I did not fetch the Open Definition text.
- The OCF `uk_pv` gate terms (the text users accept on Hugging Face) were not read.

---

## KQ3. What are SOTA results and known gaps?

### Takeaway
In several of these benchmarks, simple or carefully tuned baselines still match or beat heavier models:
- On MARIDA, Random Forest beats U-Net on marine debris.
- On PANGAEA, U-Net beats most geospatial foundation models in the full-label setting.
- In the LEAP/ClimSim follow-up, most of the winners' offline gain over U-Net disappears under a controlled pipeline.
- On WildfireSpreadTS, model rankings flip depending on the metric.

The main open frontiers are rare or extreme events (5-year floods, small methane plumes), transfer across sensors and regions, and validation that reflects real operational use.

### Cited Findings
- **C2 Floods.** Google's model is reliable to 5-day lead time in ungauged basins, which is at least as good as GloFAS 0-day nowcasts. The comparison favours GloFAS. On 5-year return-period events it roughly matches GloFAS's 1-year-event skill (reported in the blog but "not shown" in the main text). — [Nature 2024](https://www.nature.com/articles/s41586-024-07145-1); [Google blog](https://blog.research.google/2024/03/using-ai-to-expand-global-access-to.html)
- **C1 Methane.**
  - STARCOP models transferred zero-shot to EMIT with +40% F1 over the baseline on an annotated EMIT subset (snippet) — [PubMed 37978332](https://www.pubmed.gov/37978332/)
  - Small plumes (qplume < 1000) form a separate "hard" split — [Zenodo](https://zenodo.org/records/7863343)
  - Sentinel-2 detection without multi-temporal input is presented as new in the ESA STARCOP study (report date not retrieved) — [ESA summary](https://nebula.esa.int/sites/default/files/neb_tec_study/1482/public/C4000138110ExS.pdf)
- **C5 Marine debris, MARIDA baselines** (Table 4):

  | Model | Marine Debris IoU | Marine Debris F1 | Average IoU | Average F1 |
  |---|---|---|---|---|
  | RF (spectral signatures + indices) | 0.67 | 0.80 | 0.59 | 0.70 |
  | RF (spectral + indices + GLCM textures) | 0.65 | 0.79 | 0.69 | 0.79 |
  | U-Net | 0.33 | 0.50 | 0.57 | 0.69 |

  The paper also notes:
  - **Averages** cover the 11 classes evaluated in Table 4, not all 15.
  - **Natural Organic Material** scores poorly for every model; U-Net reaches only F1 0.04.
  - **U-Net** is more robust to Sentinel-2 noise and single anomalous pixels.

  Source: [PMC8740969](https://pmc.ncbi.nlm.nih.gov/articles/PMC8740969)
- **C5 Marine debris, MADOS.** MariNeXt (SegNeXt plus VSCP augmentation plus test-time augmentation) "outperforms all baselines by at least 12% in F1 and mIoU". The exact numbers sit in a table image that was not readable. — [MADOS page](https://marine-pollution.github.io)
- **C8 Wildfire.**
  - **Baseline AP:** UTAE reaches mean AP 0.378 over 12 folds with vegetation and active-fire features, versus 0.191 for persistence. — [arXiv 2510.09666](https://arxiv.org/html/2510.09666v1)
  - **Time-series inputs** gave the best results on WSTS. — [arXiv 2502.12003](https://arxiv.org/pdf/2502.12003)
  - **WildfireSpreadBench** (arXiv / NeurIPS 2026) finds that AP alone misleads:
    - The highest-AP model flagged 4–5× the observed fire area at a 0.5 threshold and ranked 5th of 6 on F1 and IoU.
    - Going from 7 to 23 input channels changed AP by only 0.03 on average, against a 0.21–0.24 spread across architectures.
    - Sources: [arXiv 2609.22191](https://arxiv.org/pdf/2609.22191); [NeurIPS 2026 listing](https://neurips.cc/virtual/2026/174631)
  - **Conflict:** the arXiv abstract says the three models whose flagged area stayed close to the observed area scored 24–37% lower AP. The NeurIPS listing frames these as the models with "more usable predictions". Same numbers, different framing; check the final version. — [arXiv 2609.22191](https://arxiv.org/pdf/2609.22191); [NeurIPS 2026 listing](https://neurips.cc/virtual/2026/174631)
- **C9 ClimSim / LEAP.**
  - About 700 teams took part — [arXiv 2511.20963v2](https://arxiv.org/html/2511.20963v2)
  - Top leaderboard R² was about 0.77–0.78. This comes from a third-party, country-filtered mirror, and it is unclear whether these are public or private scores, so treat it as indicative only. — [clist.by mirror](https://clist.by/standings/leap-atmospheric-physics-using-ai-climsim-earth-science-atmospheric-science-physics-artificial-intelligence-regression-r2-score-51228655/?country=KR)
  - **Controlled comparison:** the competition follow-up paper (arXiv 2511.20963) reports that the large offline R² gap between winning solutions and the U-Net baseline mostly disappears once features, preprocessing, normalisation, training settings and postprocessing are controlled. This was seen via a secondary review. — [Moonlight review of arXiv 2511.20963](https://www.themoonlight.io/review/crowdsourcing-the-frontier-advancing-hybrid-physics-ml-climate-simulation-via-50000-kaggle-competition)
  - **TeamZ Lab design:** a top team (TeamZ Lab) used an LSTM with residual connections, smooth L1 plus an auxiliary difference loss, and per-group fine-tuning. Their placement was not confirmed. — [recapio digest](https://recapio.com/digest/kaggle-solution-walkthroughs-leap-atmospheric-physics-using-ai-climsim-with-teamz-lab-shu-ju-shi-yan)
- **C4 Biodiversity.** BirdCLEF+ 2025 winning recipes were CNN/SED hybrids with pseudo-labeling under a 90-minute CPU-only limit (snippet). The winning score was not retrieved. — [Benhamou slides](https://www.lamsade.dauphine.fr/~ebenhamou/Becoming_a_Kaggle_Master/static/slides/Birdclef_2025_top3_solution_review.pdf); [ImageCLEF](https://www.imageclef.org/BirdCLEF2025)
- **Cross-cutting: geospatial foundation models (PANGAEA, arXiv 2412.04204, Dec 2024).**
  - In the full-label setting, supervised baselines, especially U-Net, beat most GFMs.
  - With 10% labels, most GFMs pre-trained on low-resolution imagery fall behind, except CROMA and DOFA.
  - On multispectral datasets, U-Net does well and Scale-MAE underperforms.
  - Code: github.com/VMarsocci/pangaea-bench.
  - Sources: [arXiv abs](https://arxiv.org/abs/2412.04204); [arXiv HTML v2](https://arxiv.org/html/2412.04204v2)
- **C3 Deforestation.** The operational alert systems (RADD, GLAD) use traditional ML, and alerts conflate human and other disturbance (snippet) — [ISPRS Annals](https://isprs-annals.copernicus.org/articles/X-1-W1-2023/835/2023/isprs-annals-X-1-W1-2023-835-2023.pdf); [Open Net Zero RADD](https://opennetzero.org/world-resources-institute/deforestation-alerts-radd)

### Inferences
- **Careful baselines and evaluation are a strong student contribution.** Several of the leaderboard-style gains above are within what a well-tuned baseline reaches (MARIDA RF, PANGAEA U-Net, the LEAP follow-up). A student project that runs strong baselines with honest validation is publishable-grade and cheap: spatially held-out regions, ungauged-basin splits, and calibrated metrics beyond AP or ROC-AUC.
- **Specific, well-defined open gaps:**
  - small or rare signals: methane plumes below the "easy" threshold, flood return periods of 5 years or more, sparse sub-pixel litter
  - spectrally confusable classes: debris versus Natural Organic Material or foam; deforestation versus natural disturbance
  - sensor and region transfer: AVIRIS-NG → EMIT → Sentinel-2; Caravan → under-gauged regions
  - offline-to-online gaps for climate emulators
- **Compute-light vs. compute-heavy.** C2, C5, C6 and C8 can be done on a single GPU. C1 (hyperspectral) and C9 (ClimSim scale) are heavier.

### Gaps
- No exact final private-leaderboard scores were retrieved for BirdCLEF+ 2025, the LEAP/ClimSim winner, Tick Tick Bloom, or xView3.
- No exact MADOS MariNeXt mIoU/F1 values (the table is an image).
- No BraDD-S1TS baseline numbers (PDF not extractable).
- No STARCOP absolute F1 or AUPRC values for the AVIRIS-NG test set.
- No Caravan- or Nearing-style NSE/KGE numbers for ungauged-basin LSTMs.
- No SKIPP'D forecast-skill baseline.
- WeatherBench 2, GEO-Bench and BigEarthNet SOTA were not checked this session.
- The claim that ClimSim's open problem is online, coupled stability is inferred from the competition paper's "hybrid physics-ML climate simulation" framing. It was not directly confirmed.
