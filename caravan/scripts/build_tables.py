"""Flatten Caravan into one-row-per-basin CSVs that the data-analytics-skills scripts can read.

data/tables/attributes.csv       other + caravan attributes (24 cols) + source
data/tables/attributes_full.csv  ... + 196 HydroATLAS columns
data/tables/basin_summary.csv    streamflow record stats for every timeseries file extracted so far
data/tables/sample_<id>.csv      date,streamflow (gap rows dropped) for ts_analyzer.py

Usage: python scripts/build_tables.py [raw_dir] [out_dir]
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

RAW = Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw/Caravan-csv")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "data/tables")


def attrs(kind):
    return pd.concat(pd.read_csv(f) for f in sorted(RAW.glob(f"attributes/*/attributes_{kind}_*.csv")))


def summarise(f):
    q = pd.read_csv(f, usecols=["date", "streamflow"], parse_dates=["date"], index_col="date").streamflow
    v = q.dropna()
    row = dict(gauge_id=f.stem, n_days_file=len(q), n_valid=len(v), n_negative=int((v < 0).sum()))
    if len(v):
        span = q.loc[v.index.min():v.index.max()]
        row |= dict(first_valid=v.index.min().date(), last_valid=v.index.max().date(),
                    years_valid=round(len(v) / 365.25, 1), pct_gap_in_span=round(100 * span.isna().mean(), 2),
                    pct_zero=round(100 * (v == 0).mean(), 2), q_mean=v.mean(), q_p99=v.quantile(0.99), q_max=v.max())
    return row


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    a = attrs("other").merge(attrs("caravan"), on="gauge_id", validate="1:1")
    a.insert(1, "source", a.gauge_id.str.split("_").str[0])
    a.to_csv(OUT / "attributes.csv", index=False)
    a.merge(attrs("hydroatlas"), on="gauge_id", validate="1:1").to_csv(OUT / "attributes_full.csv", index=False)

    files = sorted(RAW.glob("timeseries/csv/*/*.csv"))
    with ProcessPoolExecutor() as ex:
        s = pd.DataFrame(ex.map(summarise, files, chunksize=32))
    # water balance: long-term runoff (mm/day) should not exceed ERA5-Land precipitation (mm/day)
    s["runoff_ratio"] = s.q_mean / s.merge(a[["gauge_id", "p_mean"]], on="gauge_id", how="left").p_mean
    s.to_csv(OUT / "basin_summary.csv", index=False)
    print(f"{len(a)} basins with attributes, {len(s)} with timeseries -> {OUT}")

    # ts_analyzer.py does float(row) on every line, so it needs gap-free date,value input.
    for f in files[:3]:
        pd.read_csv(f, usecols=["date", "streamflow"]).dropna().to_csv(OUT / f"sample_{f.stem}.csv", index=False)
