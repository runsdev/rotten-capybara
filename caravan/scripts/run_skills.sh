#!/usr/bin/env bash
# Run the data-analytics-skills scripts that apply to Caravan on the flattened basin tables.
# Re-run after extract_prefix.sh + build_tables.py; each output lands in outputs/skills/<name>.txt
set -uo pipefail
cd "$(dirname "$0")/.."
# T/O override the input tables and output dir, e.g. T=data/tables_grdc O=outputs/skills_grdc
SK=../data-analytics-skills T=${T:-data/tables} O=${O:-outputs/skills}
E=$SK/01-data-quality-validation/programmatic-eda/scripts
Q=$SK/01-data-quality-validation/data-quality-audit/scripts
mkdir -p $O

run() {
  local name=$1; shift
  python3 "$@" > "$O/$name.txt" 2>&1
  printf '%-24s exit %s\n' "$name" "$?" | tee -a "$O/$name.txt"
}

# programmatic-eda on the basin attribute table (grain: one row per gauged basin)
run eda_overview       $E/data_overview.py        --input $T/attributes.csv --sample 5
run eda_nulls          $E/null_profiler.py        --input $T/attributes_full.csv
run eda_outliers       $E/outlier_detector.py     --input $T/attributes.csv --method both
run eda_distributions  $E/distribution_summary.py --input $T/attributes.csv
run eda_correlations   $E/correlation_explorer.py --input $T/attributes.csv --method spearman

# data-quality-audit: keys, cross-table integrity, physical-range rules
run dq_dupe_id         $Q/duplicate_finder.py     --input $T/attributes.csv --key gauge_id
run dq_dupe_location   $Q/duplicate_finder.py     --input $T/attributes.csv --key gauge_lat,gauge_lon --show-examples
run dq_ts_has_attrs    $Q/referential_integrity.py --child $T/basin_summary.csv --parent $T/attributes.csv --child-key gauge_id --parent-key gauge_id
# reverse: orphans = basins with attributes but no timeseries (expected > 0 until the download is complete)
run dq_attrs_have_ts   $Q/referential_integrity.py --child $T/attributes.csv --parent $T/basin_summary.csv --child-key gauge_id --parent-key gauge_id
run dq_attr_ranges     $Q/value_range_validator.py --input $T/attributes.csv --rules '{
  "gauge_lat": {"min": -90, "max": 90}, "gauge_lon": {"min": -180, "max": 180}, "area": {"min": 0.5},
  "frac_snow": {"min": 0, "max": 1}, "p_mean": {"min": 0, "max": 20},
  "pet_mean_ERA5_LAND": {"min": 0, "max": 10}, "pet_mean_FAO_PM": {"min": 0, "max": 10},
  "moisture_index_ERA5_LAND": {"min": -1, "max": 1}, "moisture_index_FAO_PM": {"min": -1, "max": 1},
  "source": {"allowed": ["camels", "camelsaus", "camelsbr", "camelscl", "camelsgb", "hysets", "lamah", "GRDC"]}}'
run dq_flow_ranges     $Q/value_range_validator.py --input $T/basin_summary.csv --rules '{
  "n_negative": {"max": 0}, "pct_gap_in_span": {"max": 20}, "years_valid": {"min": 10}, "q_max": {"max": 500},
  "q_mean": {"max": 30}, "runoff_ratio": {"max": 1},
  "n_days_file": {"min": 26662, "max": 27027}}'  # Caravan 26,662 (CAMELS-AUS v2 27,027); GRDC-Caravan 26,801-26,802

# segmentation-analysis (script only profiles a metric by a group column; no k-means despite SKILL.md)
# skill_main.py: these two scripts never call main() themselves and would print demo data.
for m in aridity_FAO_PM frac_snow area; do
  run seg_${m}_by_source scripts/skill_main.py $SK/03-data-analysis-investigation/segmentation-analysis/scripts/segmentation_runner.py \
    --csv $T/attributes.csv --segment-col source --metric-col $m --agg mean
done

# time-series-analysis: characterise individual basins only (see PLAN.md for why not ARIMA/MAPE)
for f in $T/sample_*.csv; do
  run ts_$(basename "$f" .csv) scripts/skill_main.py $SK/03-data-analysis-investigation/time-series-analysis/scripts/ts_analyzer.py \
    --csv "$f" --date-col date --metric-col streamflow --freq daily --window 30
done

# analysis-assumptions-log (exit 1 = critical assumptions still open, by design)
run assumptions_report scripts/skill_main.py $SK/02-documentation-knowledge/analysis-assumptions-log/scripts/assumptions_tracker.py \
  --load assumptions.json --report

# analysis-qa-checklist automated pass on the derived summary table
run qa_basin_summary   $SK/05-stakeholder-communication/analysis-qa-checklist/scripts/qa_runner.py --input $T/basin_summary.csv
