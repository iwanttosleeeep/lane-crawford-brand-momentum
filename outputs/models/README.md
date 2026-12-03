# Part E — multimodal prediction, evaluation and results

Owner: Member E. Depends on Part B (`outputs/trends/`) and Part D
(`outputs/images/monthly_image_features.parquet`).

```bash
python src/models/build_panel.py              # assemble the modelling panel
python src/models/fit_models.py               # CV, final fit, locked-test evaluation
python src/models/uncertainty.py              # brand-cluster bootstrap
python src/models/post_activity_sensitivity.py
python src/models/forecast.py                 # forecasts + all_predictions.csv
python src/models/predict_new_brands.py       # candidate Trends-only forecasts
python src/models/new_brand_multimodal.py     # unseen-brand image-model evaluation
python src/models/make_figures.py
```

Python 3.11, pandas, numpy, scikit-learn, scipy, matplotlib.

---

## 1. Protocol

**Target.** Part B's `target_growth`: log(1 + mean Trends over t+1..t+3) minus
log(1 + mean Trends over t-2..t).

**Split (locked).** Train origins 2025-01 to 2026-02 (420 rows), purge 2026-03 and
2026-04 (60 rows, neither trained nor tested), test 2026-05 to 2026-07 (90 rows).
Every arm is scored on the same 90 rows. The locked rows are scored **once** and are
never used to choose a model.

**Predictors at origin t.** Only information available by the end of month t.

| Block | Definition | Columns |
| --- | --- | --- |
| Trends | lags, 3/6-month rolling means, log growth, as in Part B | 8 |
| CLIP | raw embedding dims `clip_000..clip_511`, averaged over t-2..t | 512 |
| CLIP semantic | 8 `clip_sem_*` scores, averaged over t-2..t | 8 |
| YOLO | 80 COCO class counts + total detections, averaged over t-2..t | 81 |
| OCR | 6 numeric OCR features, averaged over t-2..t | 6 |
| Visual change | 1 - cosine(CLIP mean at t, mean of t-1 and t-2) | 1 |

The block sizes are asserted in `fit_models.py`. `clip_visual_change` belongs to the
compact semantic comparison only and is **not** part of the CLIP embedding block.

**Hyperparameters.** Ridge alpha in {0.1, 1, 10, 100, 1000, 10000}; PCA components in
{1, 2, 3, 5, 10, 20}. Chosen by calendar-month-grouped, purged, expanding-window CV
(validation origins 2025-10, 2025-12, 2026-02; rule u + 3 <= v). Imputation and scaling
are fitted inside each fold and inside the final training block; **PCA is applied to the
CLIP block only**, also fitted inside the fold.

**Panel validation.** The Trends-only arm reproduces Part B's matched-history Ridge
exactly: all 90 test predictions agree to about 5e-11.

---

## 2. Results on the locked test set (90 rows)

| Model | Test MAE | Spearman May | Jun | Jul | Pred. SD |
| --- | --- | --- | --- | --- | --- |
| B: Chronos-T5-small *(separate benchmark)* | 0.1920 | 0.175 | 0.419 | 0.616 | — |
| **Trends only** | **0.2039** | 0.218 | 0.527 | 0.574 | 0.166 |
| Trends + CLIP | 0.2048 | 0.143 | 0.551 | 0.526 | 0.160 |
| Trends + 8 semantic scores + visual change | 0.2220 | 0.272 | 0.491 | 0.451 | 0.195 |
| Trends + CLIP + YOLO | 0.2399 | -0.144 | 0.251 | 0.178 | 0.025 |
| Trends + CLIP + YOLO + OCR | 0.2401 | -0.160 | 0.242 | 0.185 | 0.025 |
| Predict the training mean | 0.2439 | — | — | — | 0.000 |
| Images only | 0.2470 | -0.301 | -0.129 | -0.116 | 0.021 |
| B: growth continuation *(separate benchmark)* | 0.4043 | -0.528 | -0.662 | -0.147 | — |

`model_comparison_with_benchmarks.csv` holds this table. Part B's extended-history
Ridge (0.1893) is also a separate benchmark with a longer training window, not a
matched-data comparison.

---

## 3. Uncertainty on the differences

`uncertainty.py` resamples the **30 brands** with replacement (1,000 draws, seed 2026)
and recomputes the test-MAE difference against Part B's matched-history Ridge, because
the 90 rows are 30 brands x 3 months and are not independent.

| Arm | MAE difference | 95% interval | Contains zero |
| --- | --- | --- | --- |
| Trends only | 0.0000 | 0.0000 to 0.0000 | by construction — identical predictions |
| Trends + CLIP | +0.0009 | -0.0043 to +0.0062 | **yes** |
| Trends + 8 semantic scores | +0.0181 | -0.0041 to +0.0430 | **yes** |
| Trends + CLIP + YOLO | +0.0360 | +0.00004 to +0.0762 | no (barely) |
| Trends + CLIP + YOLO + OCR | +0.0362 | +0.0003 to +0.0761 | no (barely) |
| Images only | +0.0430 | +0.0018 to +0.0871 | no |

Read this carefully: **CLIP and the semantic scores show no clear evidence of a difference
from Part B's baseline under this bootstrap.** The intervals include zero, so a small
improvement or deterioration cannot be ruled out; this is not an equivalence test. Only
YOLO/OCR and images-only are worse, and their lower bounds sit close to zero.

---

## 4. Choosing the production model

The production specification is a **fixed choice**: not the test-set winner, and not the
CV winner either.

> **Trends-only Ridge, alpha = 100.**

Reasons: it is the simplest specification in the ladder; it reproduces Part B's baseline
exactly, so both workstreams quote the same numbers; and it needs only Google Trends, so any brand with sufficient search history can be scored
without requiring an image-feature pipeline.

Stated plainly: the purged CV would prefer the semantic arm (CV MAE 0.2458 against
0.2496). Choosing Trends-only is a **conservative operational decision** about
interpretability, coverage and comparability with Part B, **not the CV-optimal arm**. The
locked test plays no part in the choice; its results in section 2 are final evaluation
evidence and are not used to revisit or justify the decision.

## 5. What the results say

**CLIP shows no clear improvement.** +0.0009 MAE, interval spanning zero; a small
improvement or deterioration cannot be ruled out.

**YOLO and OCR perform worse in this setup.** Both arms select the largest alpha (10,000)
and a single principal component. These boundary choices show what this limited grid and
feature set selected; they do not prove that no predictive visual direction exists.

**Rank correlations.** These arms shrink nearly to a constant (prediction SD 0.021-0.025
against target SD 0.362). We report the observed Spearman values as measured; small
prediction SD alone does not establish rank instability. MAE and its bootstrap interval
are the metrics to quote.

**Interpretation.** On this fixed Worldwide test, the selected official-account image representations showed no demonstrated incremental gain over matched Trends Ridge. This does not establish that all Instagram content is uninformative, or that marketing calendars caused the result. Captions were not tested as forecast predictors. Matched Ridge versus zero growth and Chronos versus matched Ridge have MAE-difference intervals including zero; see Part B's uncertainty table. The PCA index's negative association does not validate a peak-avoidance purchasing policy.

---

## 6. Separate sensitivity: post activity

`post_activity_sensitivity.py` adds D's posting-activity features (post counts, video share,
collaborations, hashtag use) averaged over t-2..t, using only months with
`coverage_status == "observed"` and only months <= the origin. Likes and comments are
excluded: they are cumulative and change after posting, so they are descriptive only.

| Comparison | Test MAE | Spearman May / Jun / Jul |
| --- | --- | --- |
| Trends only | 0.2039 | 0.218 / 0.527 / 0.574 |
| Trends + post activity | 0.2042 | 0.157 / 0.493 / 0.498 |

This posting-activity specification showed no test-MAE improvement; it does not establish a zero effect for all posting information. This comparison is reported **alongside**, not merged into,
the image-feature ladder.

---

## 7. Forecasts and watchlist

`forecast.py` refits the production model for each forecast origin t on **every origin
whose three-month label is observable by the end of t** (u + 3 <= t), including origins
that were purged or held out in the backtest. The backtest itself is not rerun.

`all_predictions.csv` contains four blocks, **510 distinct brand-origin predictions** in total (no duplicated `(slug, origin_month, model)` keys):

| Block | Rows | Origins | Status |
| --- | --- | --- | --- |
| `rolling_retrospective` | 240 | 2025-04 .. 2026-02 (8 x 30; excludes three validation months) | retrospective rolling fits |
| `out_of_fold` | 90 | 2025-10, 2025-12, 2026-02 | the designated validation months |
| `test` | 90 | 2026-05 .. 2026-07 | locked backtest |
| `future` | 90 | 2026-08 .. 2026-10 | no observed target |

The 2025-10, 2025-12 and 2026-02 validation-month predictions appear **only** in the `out_of_fold` block, not duplicated in `rolling_retrospective`.

**Important caveat on the rolling block.** Each origin v is fitted only on origins u with
u + 3 <= v, with imputation and scaling fitted inside that subset, so no future label
enters the predictors or the fit. But the model form and the hyperparameter (alpha = 100)
are the globally fixed production choices, so these are **retrospective rolling-fit
predictions**, not leakage-free real-time out-of-fold predictions. The earliest origin,
2025-04, has only 30 training rows; `n_train_rows` is recorded per row so A can filter by
sample size. `all_predictions_coverage.csv` documents every block.

Watchlist at origin 2026-10, taken directly from `watchlist.csv` — rising: Fortnum &
Mason, Teenage Engineering, Polaroid, Aesop, Tom Dixon; declining: Trudon, Assouline,
Vitra, Knoll, Frette.

`predict_new_brands.py` scores the four candidate brands from `new_brands.csv` using their
own Trends series and the production model refitted on the 30 existing brands. Candidate
brands never enter training, tuning or the backtest. Results for origins 2026-05..07 and
2026-10 are in `new_brand_predictions.csv`.

**Forecasts beyond 2026-07 are outside the validated period.** Present them as a watchlist
to monitor, not as evidence of sales or brand strength.

---

## 8. Out-of-brand generalisation: the four candidate brands

`new_brand_multimodal.py` scores the four candidate brands (Owala, BAGGU, Our Place,
Dusen Dusen) with **every arm of the ladder**, fitted on the 30 original brands only. This
is a separate out-of-brand analysis, not part of the ladder, and it is not used to choose
the production model.

**Features.** Built by the shared builder in `e_common.py` with the same definitions as
the 30-brand panel: 8 past-only Trends predictors, image features averaged over t-2..t
with availability recorded, and `clip_visual_change`. Candidate images begin in 2026-02,
so earlier months are missing rather than zero.

**Training regimes.** May–July 2026 uses the original matched-history block (420 rows)
with the hyperparameters from the 30-brand CV, so the comparison with the 30-brand locked
test stays honest. 2026-10 refits on every 30-brand label observable by end-October
(u + 3 <= 2026-10) and publishes predictions only, because Nov 2026–Jan 2027 is not
observed.

**Observed targets** for May–July use Part B's formula with the arithmetic mean taken
before the log:

    log1p(mean(GT[t+1..t+3])) - log1p(mean(GT[t-2..t]))

All six months are required; nothing is zero-filled.

| Arm (matched 420 training) | MAE over 12 brand-origins |
| --- | --- |
| **Zero-growth baseline (no training)** | **0.1559** |
| Images only | 0.1585 |
| Trends + CLIP + YOLO | 0.1636 |
| Trends + CLIP + YOLO + OCR | 0.1638 |
| Trends only | 0.1891 |
| Trends + CLIP | 0.1958 |
| Trends + 8 semantic scores | 0.2266 |

**How to read this.** On these 12 observations, Images-only and the YOLO-based arms
beat Trends-only, but **none beats a no-training zero-growth forecast** (MAE 0.1559).
The fitted image models are heavily regularised and produce near-constant predictions;
low absolute error on this sample should not be interpreted as learning a useful visual
signal. With only four unseen brands (three months each), per-brand rankings vary sharply.
The unseen-brand result is inconclusive and should not be directly compared with the
30-brand 90-row MAE: the 420-row training regime matches, but the evaluation populations
and sizes differ. October candidate predictions have no observed future outcomes.

## 9. Files

| File | Contents |
| --- | --- |
| `panel.parquet`, `panel_meta.json` | One row per brand-origin with all predictors |
| `model_comparison.csv` | The image-feature ladder and references |
| `model_comparison_with_benchmarks.csv` | The same, plus Part B's Chronos and growth-continuation benchmarks |
| `test_predictions.csv` | `slug, origin_month, y_true, y_pred, model` for every arm |
| `mae_difference_bootstrap.csv` | Brand-cluster bootstrap of the MAE difference for each arm |
| `post_activity_sensitivity.csv` | The separate post-activity comparison |
| `cv_grid.csv`, `post_activity_cv_grid.csv` | Full hyperparameter grids |
| `univariate_screen.csv` | Each image feature's rank correlation with the target |
| `future_forecasts.csv`, `watchlist.csv` | Production forecasts and the watchlist |
| `all_predictions.csv`, `all_predictions_coverage.csv` | OOF, test and future predictions for A's index |
| `new_brand_predictions.csv` | Candidate brands, Trends-only, rolling fits |
| `new_brand_backtest.csv`, `new_brand_backtest_metrics.csv` | Candidate trends-only backtest with observed targets |
| `new_brand_multimodal_predictions.csv` | Candidate brands scored by six fitted arms plus a no-training zero-growth reference |
| `new_brand_multimodal_metrics.csv`, `..._by_brand.csv`, `..._coverage.csv` | Candidate metrics |
| `figures/` | Model comparison, predictions vs actual, watchlist |

---

## 10. Limitations

1. **Small sample.** 420 training rows for 30 brands. Hundreds of predictors are heavily
   constrained, which is why the image arms collapse toward the mean.
2. **Monthly averages of at most ten posts.** Image features describe the sampled posts,
   not the brand's full social presence.
3. **Target noise.** Trends are scaled 0-100 per brand and pulled once; the three-month
   growth target has SD 0.36.
4. **Boundary optima.** The YOLO/OCR arms select the largest alpha and the fewest
   components available. This reflects the limited grid and feature set tested here,
   not evidence that no visual signal exists.
5. **Validation-fold coverage is limited** to three designated months. Other historical predictions are retrospective rolling fits with a globally fixed alpha, not nested real-time model selection.
6. **Future watchlist and October candidate forecasts are unvalidated.** Origins after 2026-07 have no
   observed target.
