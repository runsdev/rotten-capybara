# EDA Findings Summary: Caravan v1.6 + GRDC-Caravan v0.6

**Date:** 2026-11-13
**Analyst:** you (programmatic-eda skill)
**Full report:** script outputs in `outputs/skills/` (Caravan) and `outputs/skills_grdc/` (GRDC-Caravan); scorecard in `outputs/quality_scorecard.md`

---

## Dataset at a Glance

- **Caravan v1.6:** 16,299 rows, one per gauged basin, with ERA5-Land forcings 1951–2023. Streamflow records end between 2004 (HYSETS median) and 2022 (CAMELS-AUS).
- **GRDC-Caravan:** 5,356 rows, one per gauged basin. Median record length is 50 years.
- **Overall quality: acceptable, with conditions (6.2/10).** Attributes are complete and valid. Problems sit in the streamflow records and in duplicates across and between the two datasets.

---

## Top Quality Issues

### Issue 1: Duplicate basins across sources and datasets
- **What:** 641 CAMELS-US basins also appear in HYSETS. There are 526 cross-source near-duplicate groups in Caravan. 1,674 GRDC-Caravan basins duplicate Caravan basins (<2 km, area ±10%).
- **Impact:** a held-out ("ungauged") basin's twin ends up in training, which inflates skill. This is fatal for a coverage study.
- **Recommended action:** build `group_id` (PLAN step 2) and keep each group in one fold. Count GRDC duplicates as already covered, not as new coverage.
- **Owner:** analyst

### Issue 2: Short and gappy records
- **What:** 4,543 Caravan basins (HYSETS 4,425) and 253 GRDC basins have <10 years of valid flow. 1,905 Caravan and 612 GRDC basins have >20% gaps within their record.
- **Impact:** unstable return-period estimates; noisy per-basin skill.
- **Recommended action:** set a minimum record length per experiment and mask gaps. Check whether gaps cluster on flood days (assumption #5).
- **Owner:** analyst

### Issue 3: Water-balance violations confound coverage
- **What:** runoff exceeds ERA5-Land precipitation in 794 Caravan and 248 GRDC basins. These are concentrated in Norway, Canada, New Zealand, Iceland, the Alps and Great Britain. 12 basins (8 Caravan, 4 GRDC) have physically impossible mean flow.
- **Impact:** several out-of-coverage regions are also where precipitation input is worst, so a skill drop there can't be blamed on coverage alone.
- **Recommended action:** exclude the 12 impossible basins. Use runoff ratio as a covariate, and report results with and without runoff_ratio > 1 basins (assumption #13).
- **Owner:** analyst

### Issue 4: Implausible ERA5-Land PET
- **What:** mean ERA5-Land PET > 10 mm/day in 8,248 Caravan and 1,784 GRDC basins.
- **Impact:** misleading aridity attributes and inputs.
- **Recommended action:** use FAO Penman-Monteith variants only.
- **Owner:** analyst

### Issue 5: Licence limits on derived data
- **What:** LamaH is CC BY-SA and CAMELS-GB is OGL. GRDC Brazil is CC BY-ND, Czech Republic CC BY-NC-ND, Belgium non-commercial. South Africa, Namibia and Liberia are "free to use" by personal communication.
- **Impact:** fine for non-commercial research. Redistributing derived data is restricted.
- **Recommended action:** don't publish derived datasets from these sources; publish code and metrics instead.
- **Owner:** analyst

---

## What Looks Good

- All 16,299 + 5,356 basins have both attributes and a time series (0 orphans either way). Every file has the expected day count, so nothing is truncated.
- No nulls in any attribute column (including 196 HydroATLAS columns); gauge IDs are unique.
- No negative streamflow anywhere.
- Coordinates, area, snow fraction, moisture index and FAO-PM PET all pass physical-range rules.

---

## Next Step

[x] Data fix required before proceeding: deduplication and grouping (PLAN step 2), exclusion list, record-length threshold
[ ] Data is ready for analysis: proceed to coverage metrics (PLAN step 3) once the above is done
[ ] Further investigation needed: do streamflow gaps cluster on flood days? (assumption #5)
