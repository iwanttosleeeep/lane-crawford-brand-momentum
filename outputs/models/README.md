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
5 have none and are median-imputed inside each training fold).

**Hyperparameters.** Ridge alpha in {0.1, 1, 10, 100}; for embedding arms, PCA
components in {5, 10, 20}. Selected by calendar-month-grouped, purged,
expanding-window CV with validation origins 2025-10, 2025-12 and 2026-02, keeping a
training origin u only when u + 3 months <= v. Imputation, scaling and PCA are fitted
inside each fold and inside the final training block; the test rows are only
transformed.

**Validation of the panel.** The Trends-only arm reproduces Part B's matched-history
Ridge exactly (MAE 0.2039, Spearman 0.218 / 0.527 / 0.574), which confirms the panel
and the feature definitions are aligned with Part B.

---

## 2. Results on the locked test set (90 rows)

| Model | Test MAE | Spearman May | Jun | Jul | Prediction SD |
| --- | --- | --- | --- | --- | --- |
| **Trends only** | **0.2039** | 0.218 | 0.527 | 0.574 | 0.166 |
| Trends + 8 semantic scores + visual change | 0.2220 | 0.272 | 0.491 | 0.451 | 0.195 |
| Predict the training mean | 0.2439 | — | — | — | 0.000 |
| Trends + CLIP | 0.2531 | -0.160 | -0.091 | -0.011 | 0.087 |
| Trends + CLIP + YOLO + OCR | 0.2543 | -0.207 | -0.338 | -0.486 | 0.037 |
| Trends + CLIP + YOLO | 0.2544 | -0.204 | -0.346 | -0.479 | 0.037 |
| Images only | 0.2546 | -0.188 | -0.324 | -0.502 | 0.035 |

Reference points on the same rows: Part B persistence 0.2296; Part B extended-history
Ridge 0.1893 (a longer training window, not a matched-data comparison).

---

## 3. What the results say

**Image features do not improve the forecast.** Every arm that includes CLIP, YOLO or
OCR is worse than the Trends-only model, and all of them are worse than simply
predicting the training mean. The extended-history Trends baseline from Part B also
remains better than any multimodal arm tested here.

**Why — the image block carries almost no signal at this sample size.** A univariate
screen of all 93 image features against the training target (`univariate_screen.csv`)
finds only two with |Spearman| above 0.15, and the strongest are implausible counts such
as `yolo_hot_dog_count` and `yolo_kite_count`. With 420 training rows and 30 brands,
that is the pattern expected from noise.

**Why the rank correlations go negative.** The multimodal arms shrink almost to a
constant: prediction standard deviation falls to 0.037-0.087, against 0.362 for the
observed target. Rank correlation on a near-constant prediction vector is numerically
unstable, so the negative Spearman values should be read as "no usable ordering",
not as a genuine inverse relationship. MAE is the primary metric for these arms.

**What still works.** The compact interpretable alternative, which uses the eight
hand-defined CLIP semantic scores plus the lagged visual-change scalar rather than the
full embedding, comes second and improves the May rank correlation (0.272 vs 0.218).
That is one month out of three, so it is a hint rather than a result.

**Interpretation.** For these 30 curated brands and 400 images per brand, what a brand's
Instagram imagery looks like is a weak predictor of how its search interest will move
next quarter. The dominant signal is the brand's own recent Trends history.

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
| `test_predictions.csv` | `slug, origin_month, y_true, y_pred, model` for all arms |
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
2. **Image features are monthly aggregates over at most ten posts.** They describe the
   sampled posts, not the brand's full social presence.
3. **Target noise.** Trends series are scaled 0-100 per brand, single-extraction, and
   the three-month growth target has substantial variance (SD 0.36).
4. **No tuning on the test set.** Hyperparameters were chosen by the purged CV only; the
   locked test rows were scored once.
5. **The watchlist is unvalidated.** Origins after 2026-07 have no observed target.
