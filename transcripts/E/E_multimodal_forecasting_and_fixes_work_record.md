# Member E — Work Record

(Curated version)

## 1. Tasks and files

Requirements set at the start:

- **Prediction target and timing**: image collection time must match the target Y period; differences in product age are acceptable.
- **Feature X**: image-derived features should be added as predictors, as part of the input variables X.
- **Target design**: the output label must specify whether the prediction is a number, a score or a text passage; the group decides the quantitative metrics.
- **Data split**: training and test data are handled separately and never mixed.
- **Brand scope**: 30 brands for the Final Project; Jellycat and Stanley are required, the other 28 are chosen by the group, not by random sampling.

**Question**: I am responsible for part E (multimodal forecasting and model evaluation). Please complete this part and show where the other members' deliverables are.

**Answer**:

- Role: E — multimodal forecasting and model evaluation.
- Repository: https://github.com/iwanttosleeeep/lane-crawford-brand-momentum
- Code in `code/E/` (B uses `src/trends/`; follow the same convention as C and D); results in `outputs/models/`; branch `workstream-E`, submitted as a PR.

Deliverables (README contract):

| File | Content |
|---|---|
| `outputs/models/model_comparison.csv` | MAE and ranking metrics for each model |
| `outputs/models/test_predictions.csv` | `slug, origin_month, y_true, y_pred, model` |
| `outputs/models/future_forecasts.csv` | `slug, forecast_origin, predicted_growth, model` |
| `outputs/models/figures/` | Predicted vs actual; brand movers |
| `outputs/models/README.md` | Method, CV folds, hyperparameters, reproduction commands |

Inputs delivered by other members:

| Member | Deliverable |
|---|---|
| B | `outputs/trends/targets_and_split.csv` (570 rows: 420 train / 60 purge / 90 test), `baseline_predictions.csv` |
| C | `outputs/images/sample_manifest.csv` (5,863 images), `clip_features.parquet`, `yolo_features.parquet` |
| D | `outputs/images/monthly_image_features.parquet` (30 brands × 25 months = 750 rows), used as the image feature input |

Task: use D's image features and B's Trends features to predict B's target, and test whether adding image features improves on Trends alone. Ablation ladder (README requirement):

1. Trends only (aligned with B's baseline)
2. Trends + CLIP
3. + YOLO
4. + OCR

Same test set (2026-05 to 07, 90 rows) and the same calendar-month-grouped purged CV throughout.

First step: merge D's `monthly_image_features.parquet` and B's `targets_and_split.csv` with `brands.csv` by slug and month; reproduce the "Trends only" layer and confirm it matches B's baseline before adding image features.

## 2. Completing part E

**Question**: Please complete part E and show where the other members' deliverables are.

**Answer**:

Locations: B's `targets_and_split.csv` (570 rows) and `baseline_predictions.csv` in `outputs/trends/`; C's `sample_manifest.csv`, `clip_features.parquet` and `yolo_features.parquet` in `outputs/images/`; D's `monthly_image_features.parquet` (750 rows × 622 columns) in `outputs/images/`.

Part E pipeline (4 scripts and all outputs):

```
src/models/build_panel.py    → assemble the modelling panel
src/models/fit_models.py     → CV and locked-test evaluation
src/models/forecast.py       → future forecasts and brand movers
src/models/make_figures.py   → 3 figures
```

Check: the Trends-only layer gives MAE = 0.2039, identical to B's matched baseline, confirming the panel joins and feature definitions are correct.

First results:

| Model | Test MAE |
|---|---|
| Trends only | 0.2039 (best) |
| Trends + 8 semantic scores | 0.2220 |
| Training-mean prediction | 0.2439 |
| Trends + CLIP | 0.2531 |
| Trends + CLIP + YOLO + OCR | 0.2543 |
| Images only | 0.2546 |

Adding image features increased the error, worse even than predicting the training mean. Reasons recorded in the README:

- Image-feature predictions are almost flat (SD 0.035 vs target SD 0.362);
- Only 2 of the 93 image features correlate with the target above 0.15, and both are meaningless classes (hot dog, kite);
- The negative Spearman values are not a reverse relationship but unstable rankings caused by near-constant predictions; the README states that MAE is the metric to judge by.

PR #6 opened (OPEN).

## 3. Self-check and fixes

**Question**: Please run a self-check on the part E results.

**Answer**:

**1) Main problem: PCA compressed the Trends features together with CLIP**

The original implementation standardized all features and then applied PCA to everything, mixing the 8 Trends features with the 512 CLIP dimensions; the README contract applies PCA to CLIP only. Changed to block-wise processing (`ColumnTransformer`): CLIP reduced separately, Trends kept as is.

The bug changed the conclusions:

| Model | Before fix | After fix |
|---|---|---|
| Trends + CLIP | 0.2531 | 0.2048 |
| Trends + CLIP + YOLO | 0.2544 | 0.2399 |
| Trends + CLIP + YOLO + OCR | 0.2543 | 0.2401 |
| Images only | 0.2546 | 0.2469 |
| Trends only (unchanged) | 0.2039 | 0.2039 |

**2) Hyperparameter grid stuck at the boundary**: alpha capped at 100 and PCA at a minimum of 5, and both selected values were the boundaries. Extended to alpha ≤ 10000 and PCA ≥ 1. After the extension, every YOLO/OCR arm selected alpha=10000 with a single component, i.e. the model compresses these features to the minimum; this is itself evidence of no signal and is recorded in the README.

**3) Small inconsistency**: `test_predictions.csv` was missing the mean_only row; added.

Revised conclusions:

- CLIP gives essentially no gain (0.2048 vs 0.2039, a difference of 0.001, within the noise of the 90-row test);
- YOLO/OCR are worse (0.2399 / 0.2401, close to the training-mean prediction of 0.2439);
- Only the 8-semantic-score variant has a higher May rank correlation (0.272 vs 0.218 for Trends only), and only for one month.

Conclusion: not "image features are harmful" but "image features provide no additional information".

Other checks: predictions for the 90 test rows are identical to B's baseline row by row; all 90 test rows have complete 3-month image coverage; the 5 missing rows are all in training (B&O and Marshall, early 2025).

## 4. Review round 1 (5 items)

**Question**: Part E received 5 review comments; please address them.

**Answer**:

**CLIP block size check**:

- The original implementation defined the CLIP block by prefix filtering and never asserted that its length equals 512;
- `panel_meta.json` says `clip_dims: 513` while the results table says `n_predictors: 521`; 521 − 8 (Trends) = 513 ≠ 512;
- This is the subtraction the reviewer performed. The self-check covered engineering correctness (runs, alignment, grid boundaries) but missed contract correctness: each feature block must have exactly the size specified in the README.
- After the fix the results barely change (0.2048 → 0.2048), but the fix is required: if the CLIP block contains other variables, all downstream interpretation is unsupported.

**Changes for the five items** (PR #6, 3 commits):

**1) CLIP block**: prefix filtering had mixed `clip_visual_change` into the 512-dimensional vector (521/602/608/600); now takes exactly `clip_000..clip_511` (520/601/607/599) and adds a block-size assertion.

**2) Model selection no longer uses the test set**: `forecast.py` previously took the first row sorted by test_mae (i.e. selected on the holdout). The production model is now declared in advance as Trends only (alpha=100): simplest, fully aligned with B, and scores new brands without images. CV actually favours the semantic variant (0.2458 vs 0.2496), but its test interval includes 0, so the extra complexity is not warranted.

**3) Future forecasts use all available labels**: at each origin t, refit on all observed labels with u+3 ≤ t, including purged and held-out months whose labels are known by then; the locked backtest is unchanged.

**4) Fill in the 28 November follow-up items**: brand-cluster bootstrap (30 brands × 1000 draws, seed 2026); `all_predictions.csv` (OOF + test + future) with coverage notes; `predict_new_brands.py` (four candidate brands, never in training); a separate post-activity sensitivity comparison; B's Chronos and growth continuation added to the benchmark table.

**5) Align the documentation and PR description**: the text said 0.2531, the actual value is 0.2048.

**Revised conclusions** (wording after adding the bootstrap):

| Comparison | Difference | 95% interval |
|---|---|---|
| Trends + CLIP | +0.0009 | −0.0043 to +0.0062 (includes 0) |
| Trends + semantic scores | +0.0181 | −0.0041 to +0.0430 (includes 0) |
| Trends + CLIP + YOLO | +0.0360 | +0.00004 to +0.0762 |
| Images only | +0.0430 | +0.0018 to +0.0871 |

CLIP and the semantic scores are not statistically distinguishable from B's baseline; only YOLO/OCR and images alone are clearly worse. The README was updated to this wording.

## 5. Review round 2 (3 items)

**Question**: Part E received three new review comments; please continue.

**Answer** (PR #6, final 4 commits, 39 files):

**1) Score candidate brands with image features**: new script `new_brand_multimodal.py`; the four candidate brands (Owala, BAGGU, Our Place, Dusen Dusen) are scored with all 6 arms, reusing the same feature definitions as the 30 brands (panel construction moved to `e_common.py`).

| Arm | Candidate-brand MAE (12 brand-months) |
|---|---|
| Images only | 0.1585 |
| Trends + CLIP + YOLO | 0.1636 |
| Trends + CLIP + YOLO + OCR | 0.1638 |
| Trends only | 0.1891 |
| Trends + CLIP | 0.1958 |
| Trends + semantic scores | 0.2266 |

Training settings are split: May–July uses the original 420-row matched training block with frozen hyperparameters (12 brand-months, all with true targets); October refits on all labels with u+3 ≤ 2026-10 for the 30 brands (forecasts only, no metrics). The direction here is opposite to the 30-brand result, but with only 12 rows and 4 brands, per-brand rankings flip; the result is uncertain and cannot be compared with the 0.2039 from the 30 brands.

**2) Rolling history extended to 330 rows**: from 90 OOF rows over 3 validation months to 330 rows for 2025-04..2026-02 (11 × 30), each origin fitted only on data with u+3 ≤ v; alpha is a single global value, so the rows are labelled `rolling_retrospective` and record `n_train_rows` per row (the earliest, 2025-04, has only 30 training rows).

**3) Bootstrap zero-value fix**: the `trends_only` predictions differ from B's by 5e-11, which is floating-point error, not a real difference. Now differences within 1e-9 are treated as identical and the paired difference is forced to 0: result 0.0000, CI [0, 0], `contains_zero=True`, share=0, with an assertion added; other arms keep their original precision.

**4) Documentation reconciliation (3 items)**: growth continuation's May Spearman corrected from −0.905 to −0.528 (per the CSV); the October movers list regenerated from `watchlist.csv`; "declared before scoring" changed to "a conservative operational choice", noting that CV actually favours the semantic variant (0.2458 vs 0.2496).

**Acceptance checks**:

```
✓ test matches B exactly        90 rows
✓ rolling 330 / OOF 90 / test 90 / future 90 = 600 rows
✓ candidate backtest 72 rows = 12 × 6 arms
✓ 24 October forecasts, no y_true
✓ trends_only bootstrap = 0, CI [0,0]
✓ candidate brands not in the training panel
```

All eight scripts rerun from scratch successfully.

## 6. Review fixes (E-01/02/03)

**Question**: The review requests for part E should be in git; please find the record.

**Answer**:

The requested changes are in `reviews/C_reviews_E.md` on branch `codex/c-reviews-e` (PR #18), not on `main`. After checking `workstream-E` and `main`, all three items were unaddressed and marked Open in the review. C had already reproduced E's numbers, so no model rerun was needed.

### E-01 (P2, figure fix required)

`src/models/make_figures.py:82-85` fixes the axis limits at `(-0.9, 0.9)`. The three Herman Miller test points have true growth of about −1.5699, −1.6960 and −1.2434, all clipped; these three points account for about 19.63% / 19.95% of the total absolute error for Trends only / Trends + CLIP.

Fix: compute the range from the actual min/max and regenerate `fig2_predictions_vs_actual.png`, keeping the original predictions and metrics.

```python
both = pred[pred.model.isin([m for m, _, _ in pairs])]
lo = min(both.y_true.min(), both.y_pred.min())
hi = max(both.y_true.max(), both.y_pred.max())
pad = 0.05 * (hi - lo)
lim = (lo - pad, hi + pad)
```

Remove `lim = (-0.9, 0.9)` inside the loop, place the code above outside the loop, and use `ax.set_xlim(*lim)` / `ax.set_ylim(*lim)`.

### E-02 (P3, README wording)

`outputs/models/README.md:91-93` currently calls CLIP / semantic "statistically indistinguishable". The review asks for "no clear evidence of a difference": an interval containing 0 does not mean equivalence.

Suggested replacement:

> CLIP and the semantic scores show **no clear evidence of a difference** from Part B's baseline under this bootstrap. The intervals include zero, so a small improvement or deterioration cannot be ruled out; this is not an equivalence test.

### E-03 (P3, boundary and ranking interpretation)

`outputs/models/README.md:117-123` (and the Limitations section at 261) states that boundary optima prove "no usable direction exists" and that near-constant predictions make Spearman "unstable". The review asks that these conclusions be limited to the tested features, model family and CV folds:

> YOLO and OCR select the largest alpha and a single principal component. These boundary choices show what this limited grid and feature set selected; they **do not prove** that no predictive visual direction exists. We report the observed Spearman values as measured; **small prediction SD alone does not establish rank instability**.

**Question**: Please change only these three places in E, state what will change first, then submit.

**Answer**:

Scope (only E's three places, no A/B/C/D files):

1. `src/models/make_figures.py`: remove the fixed `(-0.9, 0.9)` limits, redraw `fig2` over the actual min/max of all test points, keeping predictions and metrics;
2. `outputs/models/README.md`: change `statistically indistinguishable` to `no clear evidence of a difference`;
3. `outputs/models/README.md`: limit the boundary/rank conclusions to the tested features, model family and CV folds, removing the strong "no usable direction / unstable" claims.

PR #6 is already merged, so the work goes on a new branch `e/review-fixes` from `main`, containing only these three changes, submitted as a PR; merged to `main` after review. Only E's files are touched; `main` is not modified.

PR description (English):

> Addresses C's review of E (E-01, E-02, E-03).
>
> - **E-01 (P2):** `make_figures.py` now uses the full observed range for `fig2_predictions_vs_actual.png`; the three Herman Miller test rows are no longer clipped. Predictions and metrics are unchanged.
> - **E-02 (P3):** README now says "no clear evidence of a difference under this bootstrap" instead of "statistically indistinguishable"; intervals are retained and no equivalence claim is made.
> - **E-03 (P3):** boundary/rank statements are limited to the tested features, model family and CV folds; removed the "no usable direction" and rank-instability claims.
>
> No model reruns. Only the figure and README wording changed. Ready for review.

**Question**: The flow should be review first, then main; can a PR be opened first?

**Answer**: The PR is that flow: branch `e/review-fixes` → open PR against `main` (a request to merge; `main` unchanged) → C/D review in the PR → continue pushing fixes → merge after approval, at which point `main` updates.

**Result**: All three changes are done: `fig2` redrawn over the full range (the three Herman Miller points are no longer clipped); E-02 / E-03 wording updated in the README. Predictions and metrics unchanged; no model rerun. The changes were submitted on `e/review-fixes` and merged as PR #23 after review.

## Appendix: execution record

Files created or modified:

- `src/models/build_panel.py`, `e_common.py`, `fit_models.py`, `forecast.py`, `make_figures.py`
- `src/models/uncertainty.py`, `post_activity_sensitivity.py`, `predict_new_brands.py`, `new_brand_multimodal.py`
- `outputs/models/README.md`, `outputs/models/*.csv`, `outputs/models/figures/` (including the regenerated `fig2_predictions_vs_actual.png`)

Key operations:

- Pulled B/C/D deliverables from GitHub and checked agreement with the baseline item by item;
- Commit messages: `E: fix PCA scope, widen grids, correct the reported results`; `E: rolling history, candidate multimodal scoring, bootstrap …`;
- `gh pr create` / `gh pr edit` / `gh pr comment` (PR #6); `git push --force-with-lease origin workstream-E`;
- New branch `e/review-fixes` from `main`, PR opened (later merged as PR #23);
- All scripts rerun from scratch successfully (8 scripts).
