# Data Quality Scorecard: Caravan v1.6 (CSV)

**Assessed by:** you (data-quality-audit skill)
**Date:** 2026-11-13
**Table / dataset:** `data/tables/attributes.csv`, `attributes_full.csv`, `basin_summary.csv` (one row per basin, built from `data/raw/Caravan-csv`)
**Pipeline / source:** Zenodo 15530022, v1.6 (2025-05-27), md5 verified; static archive
**Assessment scope:** full dataset, all 16,299 basins (attributes and streamflow records)

---

## Quality Dimension Scores

Scale from `references/quality_dimensions.md`: 5 = half of checks pass with significant issues; 8 = minor issues, usable with caveats.

| Dimension | Weight | Score (0–10) | Weighted | Key Issues |
|---|---|---|---|---|
| Completeness | 20% | 6 | 1.20 | Attributes 100% complete. 4,543 basins (28%) have <10 years of valid flow; 1,905 (12%) have >20% gaps within their record |
| Accuracy | 20% | 6 | 1.20 | 8 basins with impossible mean flow (runoff 9–353× precipitation; area errors). 794 basins with runoff > precipitation. ERA5-Land PET implausible in 8,248 basins (FAO-PM alternative fine) |
| Consistency | 20% | 7 | 1.40 | Duplicate copies across sources differ slightly in area and record span. Units (mm/day) and file lengths consistent per source |
| Timeliness | 15% | 5 | 0.75 | Forcings run to 2023, but the median streamflow record ends 2004 (HYSETS), 2014 (CAMELS-US), 2015 (GB), 2018 (BR/CL/LamaH), 2022 (AUS) |
| Uniqueness | 15% | 5 | 0.75 | IDs unique, but 641 CAMELS-US basins duplicated in HYSETS; 526 cross-source near-duplicate groups; 30 co-located in-source pairs |
| Validity | 10% | 9 | 0.90 | All physical-range rules pass except ERA5-Land PET. No negative flows; every file has the expected day count |
| **Overall** | **100%** | | **6.2 / 10** | |

**Overall verdict:** **CONDITIONAL** (5.0–6.9). Usable for the coverage study after deduplication and record filters.

---

## Critical Findings (must fix before modelling)

| # | Dimension | Finding | Rows affected | Impact |
|---|---|---|---|---|
| 1 | Uniqueness | CAMELS-US basins duplicated in HYSETS (same USGS id, median area ratio 0.995); cross-source near-duplicates | 641 pairs; 526 groups | Held-out "ungauged" basins leak into training |
| 2 | Accuracy | Impossible mean flow, e.g. `hysets_02176720` 1,142 mm/day | 8 basins | Corrupts loss and metrics; exclude |

## High Severity

| # | Dimension | Finding | Rows affected | Impact |
|---|---|---|---|---|
| 1 | Completeness | <10 years of valid flow (HYSETS 4,425, CAMELS-CL 86, LamaH 31) | 4,543 | Unstable return-period estimates and metrics; set a minimum record length per experiment |
| 2 | Accuracy | Runoff ratio > 1 (HYSETS 522, CAMELS-GB 102, CAMELS-CL 68): precipitation undercatch or area errors | 794 | Confounds skill-vs-coverage (assumption #13) |
| 3 | Timeliness | HYSETS records mostly end by 2004 | ~12k basins | Choose train and test periods per basin; few basins overlap recent years |

## Medium / Low

| # | Dimension | Finding | Notes |
|---|---|---|---|
| 1 | Accuracy | ERA5-Land PET > 10 mm/day mean | 8,248 basins; use `*_FAO_PM` attributes and the FAO-PM PET forcing |
| 2 | Completeness | >20% gaps within record span | 1,905 basins (HYSETS 1,755); keep but mask |
| 3 | Validity | >50% zero-flow days | 1,219 basins (HYSETS 1,044, CAMELS-AUS 104); real intermittent or ice-affected rivers; report separately |
| 4 | Consistency | 7 attribute pairs with Spearman ρ ≥ 0.8 | Prune for interpretable models |

---

## Checks Performed

| Check | Script | Result | Details |
|---|---|---|---|
| Null audit | `null_profiler.py` (programmatic-eda) | PASS | 0 nulls in all attribute columns |
| Duplicate detection | `duplicate_finder.py` | FAIL | gauge_id unique; 30 co-located groups (62 rows). Cross-source ID and proximity check run separately (see Critical #1) |
| Referential integrity | `referential_integrity.py` | PASS | 0 orphans in both directions (16,299 series ↔ 16,299 attribute rows) |
| Value range validation | `value_range_validator.py` | FAIL | pet_mean_ERA5_LAND 8,248; years_valid 4,543; pct_gap 1,905; runoff_ratio 794; q_max 53; q_mean 8 |
| Freshness | `freshness_check.py` | N/A | Static archive; record end years reported under Timeliness instead |

---

## Sign-off

**Approved for use in:** ML research, conditional on: deduplicate/group (step 2), drop the 8 impossible-flow basins, set a minimum record length, mask gaps, and flag runoff ratio > 1.

**Approver:** you
**Review date:** on the next Caravan release, or after the dedup step

**Action items:**

| Action | Owner | Due date | Status |
|---|---|---|---|
| Build `group_id` for duplicates and nested basins (PLAN step 2) | you | 2026-11-17 | Open |
| Exclusion list: 8 Caravan + 4 GRDC impossible-flow basins | you | 2026-11-17 | Open |
| Decide minimum record length (e.g. ≥10 valid years) and gap masking | you | 2026-11-17 | Open |
