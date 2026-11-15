# Session handoff (for Claude Code on another machine)

Read this first, then `caravan/PLAN.md`, which has every verified number and the rebuild commands.

## Project
Competition entry: open-data ML for Indonesian river floods (SDG 6.5, 11.5, 13.1, 17.18). Use open data only, with no data requests.
- **Atlas** (`caravan/product_a/`): 84% of Indonesia's land lies outside open flood-AI gauge coverage.
- **Flood What-If** (`caravan/product_b/`, `caravan/notebooks/indonesia_flood_whatif.ipynb`):
  - Model: HistGradientBoosting with monotonic constraints, trained on DELUGE flood days outside Indonesia. Non-flood examples are drawn from the same basin.
  - Test: within-basin rank (= within-basin ROC AUC) 0.787 on 416 Indonesian flood days.
- **Live site:** https://indonesia-flood-whatif.pages.dev (`caravan/site/`, Open-Meteo weather, 230 basins). Deploy with `npx wrangler@3.114.17` (Node 18).
- **Branches:** `live-site` holds the latest work and is not merged into `main`.

## Latest state (commit 544e3b2)
The notebook now has:
- a training curve (sklearn's recorded `train_score_` / `validation_score_`)
- 5-fold cross-validation by basin (ROC AUC 0.815 ± 0.003)
- standard metrics, a within-basin ROC chart, and a hits/misses table per alert level

The model is byte-identical to before.
- Build with `.venv/bin/python scripts/build_notebook.py data/product_b/idn_labels.json`. The system python3 lacks nbformat.
- Test in a Colab-like venv: Python 3.12, sklearn 1.6.1, pandas 2.2.2, numpy 2.0.2.

## Findings not yet in the repo
**Precision is capped by the flood records, not the model.**
- Very high precision is 0.37% (lift 6×). Even a perfect model could reach only 6.2% against satellite labels at that level.
- Flagging fewer days, counting alert episodes, and a "where" model gave no real gain.
- Ranking across all basins gives +19 flood days caught at High (CI +4 to +36), but it changes what the levels mean.

**Groundsource** (Google 2026, CC BY 4.0, zenodo.org/records/18647054, 667 MB parquet):
- 335,966 news-reported floods in Indonesia; 288,178 fall in the 123 test basins.
- Re-scored, strict (no day exclusion):

| Record | Window | AUC | Very high precision | Lift |
|---|---|---|---|---|
| Satellite (DELUGE) | 2002–2016 | 0.787 | 0.37% | 6.0× |
| News (Groundsource) | 2002–2016 | 0.781 | 11.5% | 7.3× |
| News (Groundsource) | 2017–2026 | 0.765 | 56% | 4.5× |

- Only 13% of satellite flood days have a news flood in the same basin within 3 days.
- Method: assign each event's `point_on_surface` to a basin polygon; cap events at 7 days.

**Other open sources checked:**
- GEOGLOWS v2 river discharge (`s3://geoglows-v2/retrospective/daily.zarr`, CC BY 4.0, 6.8M river reaches, 1940–2026) is a promising untested feature.
- BNPB DIBI: bulk export and licence unconfirmed.

## Pending, awaiting the user
1. Add Groundsource as a second test set in the notebook (ship a small extract for the test basins, with attribution).
2. Optional: GEOGLOWS discharge experiment; show the precision ceiling in the notebook.
3. Open: merge `live-site` into `main`; competition language, format and deadline.

## Notes
- Earth Engine is not used (no subscription). The key file was deleted; never commit keys.
- Raw data is not in git; the notebooks download it.
