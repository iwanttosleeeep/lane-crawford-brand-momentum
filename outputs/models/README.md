# Part E — multimodal prediction, evaluation and results

Owner: Member E. Depends on Part B (`outputs/trends/`) and Part D
(`outputs/images/monthly_image_features.parquet`).

```bash
python src/models/build_panel.py     # assemble the modelling panel
python src/models/fit_models.py      # CV, final fit, locked-test evaluation
python src/models/forecast.py        # refit and forecast beyond the test window
python src/models/make_figures.py    # figures
```

Python 3.11, pandas, numpy, scikit-learn, scipy, matplotlib.

---

## 1. Protocol

**Target.** Part B's `target_growth`: log(1 + mean Trends over t+1..t+3) minus
log(1 + mean Trends over t-2..t).

**Split (locked).** Train origins 2025-01 to 2026-02 (420 rows), purge 2026-03 and
2026-04 (60 rows, neither trained nor tested), test 2026-05 to 2026-07 (90 rows).
Every arm is scored on the same 90 rows.

**Predictors at origin t.** Only information available by the end of month t.

| Block | Definition |
| --- | --- |
| Trends | `lag_0`, `lag_1`, `lag_2`, `roll3`, `roll6`, `growth_1..3`, same definitions as Part B |
| CLIP | 512 embedding dims, averaged over t-2..t |
| CLIP semantic | 8 `clip_sem_*` scores, averaged over t-2..t |
| YOLO | 80 COCO class counts + total detections, averaged over t-2..t |
| OCR | 6 numeric OCR features, averaged over t-2..t |
| Visual change | 1 - cosine(CLIP mean at t, mean of t-1 and t-2) |

Image windows are averaged over the months actually available; `img_months_available`
records how many of the three months had data (548 rows have all three, 17 have fewer,
5 have none and are median-imputed inside each training fold). No test row is missing
image data: all 90 test brand-months have three complete months.

**Hyperparameters.** Ridge alpha in {0.1, 1, 10, 100, 1000, 10000}; PCA components in
{1, 2, 3, 5, 10, 20}. Selected by calendar-month-grouped, purged, expanding-window CV
with validation origins 2025-10, 2025-12 and 2026-02, keeping a training origin u only
when u + 3 months <= v.

**Preprocessing scope.** Imputation and scaling apply to every block and are fitted
inside each CV fold and inside the final training block. **PCA is applied to the CLIP
embedding block only**, not to the Trends features; the test rows are only transformed.

**Validation of the panel.** The Trends-only arm reproduces Part B's matched-history
Ridge **exactly** — all 90 test predictions are identical to the last floating-point
digit — which confirms the panel, the feature definitions and the split all agree with
Part B.

---

## 2. Results on the locked test set (90 rows)

| Model | Test MAE | Spearman May | Jun | Jul | Prediction SD |
| --- | --- | --- | --- | --- | --- |
| **Trends only** | **0.2039** | 0.218 | 0.527 | 0.574 | 0.166 |
| Trends + CLIP | 0.2048 | 0.143 | 0.551 | 0.526 | 0.160 |
| Trends + 8 semantic scores + visual change | 0.2220 | 0.272 | 0.491 | 0.451 | 0.195 |
| Trends + CLIP + YOLO | 0.2399 | -0.144 | 0.255 | 0.178 | 0.025 |
| Trends + CLIP + YOLO + OCR | 0.2401 | -0.160 | 0.246 | 0.188 | 0.025 |
| Predict the training mean | 0.2439 | — | — | — | 0.000 |
| Images only | 0.2469 | -0.301 | -0.129 | -0.116 | 0.021 |

Reference points on the same rows: Part B persistence 0.2296; Part B extended-history
Ridge 0.1893 (a longer training window, not a matched-data comparison).

---

## 3. What the results say

**CLIP neither helps nor hurts materially.** Trends + CLIP gives 0.2048 against 0.2039
for Trends only: a difference of one thousandth of a rating-growth unit, well inside the
noise of a 90-row test set. Its CV error is marginally better (0.2489 against 0.2496),
so the honest reading is that CLIP carries no usable signal for this target.

**YOLO and OCR make it worse.** Adding them degrades the model until it nearly predicts
the mean (0.2399 and 0.2401, against 0.2439 for the mean-only reference). Both arms
select the **maximum** regularisation in the grid (alpha = 10,000) and a **single**
principal component, which is the model's way of saying that these predictors should be
ignored. That both hyperparameters sit on the grid boundary is itself the evidence: no
useful direction exists. Images-only (0.2469) is worse still.

**Why the rank correlations are unstable for these arms.** The multimodal arms shrink
nearly to a constant: prediction SD falls to 0.021-0.025, against 0.362 for the observed
target. Spearman on a near-constant vector is numerically unstable, so those values
should be read as "no usable ordering", not as an inverse relationship. MAE is the
primary metric for these arms.

**The one place image features help at all.** The compact interpretable alternative uses
the eight hand-defined CLIP semantic scores plus the lagged visual-change scalar instead
of the full embedding. It comes third on MAE but has the best May rank correlation
(0.272 against 0.218) and the widest prediction spread among the image arms. One month
out of three is a hint, not a result.

**Interpretation.** For these 30 curated brands, what a brand's Instagram imagery looks
like is a weak predictor of how its search interest will move next quarter. The dominant
signal is the brand's own recent Trends history. This matches the expectation stated in
the proposal: with leakage-free predictors, predictive power should be modest.

---

## 4. Future forecasts and watchlist

`future_forecasts.csv` refits the selected Trends-only specification on all training
origins and predicts growth at origins 2026-08, 2026-09 and 2026-10, using only
information available at each origin.

`watchlist.csv` ranks brands at the latest origin (2026-10) by predicted growth.
Rising: Fortnum & Mason, Polaroid, Aesop, Teenage Engineering, Herman Miller.
Declining: Trudon, Assouline, Vitra, Knoll, Frette.

**These forecasts are outside the validated period.** They come from the Trends-only
model, are not compared against observed outcomes, and should be presented as a
watchlist to monitor, not as a prediction of sales or brand strength.

---

## 5. Files

| File | Contents |
| --- | --- |
| `panel.parquet` | One row per brand-origin, all predictors and the target |
| `panel_meta.json` | Row counts, block sizes, image-window availability |
| `model_comparison.csv` | Every arm: predictors, CV MAE, test MAE, rank metrics, prediction SD |
| `test_predictions.csv` | `slug, origin_month, y_true, y_pred, model` for every arm, including the mean-only reference |
| `cv_grid.csv` | Full hyperparameter grid with fold MAE |
| `univariate_screen.csv` | Each image feature's rank correlation with the target |
| `baseline_reference.csv` | Part B's matched-history Ridge on the same rows |
| `future_forecasts.csv` | `slug, forecast_origin, predicted_growth, model` |
| `watchlist.csv` | Top and bottom ten brands at the latest forecast origin |
| `figures/fig1_model_comparison.png` | Test MAE by arm, with the persistence reference |
| `figures/fig2_predictions_vs_actual.png` | Trends-only versus Trends + CLIP scatter |
| `figures/fig3_watchlist.png` | Rising and declining brands |

---

## 6. Limitations

1. **Small sample.** 420 training rows for 30 brands, so models with hundreds of
   predictors are heavily constrained. This is a limit of the data, not of the method.
2. **Monthly averages of at most ten posts.** Image features describe the sampled posts,
   not the brand's full social presence. Averaging embeddings across three months may
   also dilute short-lived visual signals.
3. **Target noise.** Trends series are scaled 0-100 per brand, single-extraction, and
   the three-month growth target has substantial variance (SD 0.36).
4. **No tuning on the test set.** Hyperparameters were chosen by the purged CV only; the
   locked test rows were scored once.
5. **Boundary optima.** The YOLO and OCR arms select the largest alpha and the smallest
   PCA dimension available. The grid was widened once to confirm this, but a still wider
   grid would only push these arms closer to the mean-only reference.
6. **The watchlist is unvalidated.** Origins after 2026-07 have no observed target.
