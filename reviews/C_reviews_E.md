# C → E independent review

**Reviewed commit:** `26f1b22e6bfcf40f7b51778c1c784bae76d40d41` (main snapshot, branch `codex/c-reviews-e`). **Date:** 2 December 2026. **Reviewer:** Member C's fresh Codex review session, with a separate independent reviewer agent; neither was supplied E's original implementation conversation. The model family is the session's inherited model; a different model from E's original session cannot be established. This is an AI-assisted review, not human annotation.

**Disposition:** The independently checked numbers and point-in-time construction pass. One **P2 figure correction** is requested from E before reusing that figure in final deliverables. Two **P3 interpretation corrections** remain open. This is not an unconditional sign-off of every model rerun or every presentation claim. No frozen analysis or model output was changed by this review.

## Findings and requested owner actions

### E-01 — P2: prediction scatter plot silently hides all three largest negative outcomes

`src/models/make_figures.py:82–85` fixes both axes at `(-0.9, 0.9)`. The committed `outputs/models/figures/fig2_predictions_vs_actual.png` was visually inspected and has those limits. In each of its two panels, **3 of the 90 evaluated observations lie outside the plot**: Herman Miller, May/June/July 2026, with true growth approximately −1.569887, −1.696044 and −1.243396. Metrics printed on the plot include them, but the display does not show their large forecast errors. The independent checks record the clipping counts and full target range in `C_reviews_E_checks.json`. The plot does not disclose that it is a zoomed view.

**Requested action, E:** change the figure code to show the full observed and predicted ranges, regenerate this figure from the unchanged predictions, and replace downstream copies if used. An explicitly labelled zoom with a complete-range companion plot would also resolve the issue. Preserve the predictions and metrics. Resolution pending; reviewer did not implement the owner's change.

Those three omitted observations contribute about 19.63% of total absolute error for Trends-only and 19.95% for Trends+CLIP, calculated directly from the unchanged test predictions. The clipping therefore hides a material portion of the models' error, despite affecting only 3/90 rows.

### E-02 — P3: interval overlap with zero does not establish equivalence

`outputs/models/README.md:91–93` calls CLIP and semantic scores “statistically indistinguishable” from the baseline. The reproduced cluster-bootstrap intervals are compatible with both a small improvement and deterioration; no equivalence margin or equivalence test was declared. The negative finding itself is supported, but the stronger interpretation is not established.

**Requested action, E:** say “no clear evidence of a difference under this bootstrap” or “no demonstrated improvement on this test,” and retain the intervals and sample-size caveat. Resolution pending.

### E-03 — P3: shrinkage and boundary optima are overinterpreted

`outputs/models/README.md:117–123` says boundary hyperparameters demonstrate that “no usable direction exists” and that near-constant predictions make Spearman unstable. Large regularisation and one selected CLIP component show what this limited search selected, rather than proving that no predictive visual direction exists. Spearman is unchanged by a positive rescaling of distinct predictions; small prediction SD alone does not establish rank instability. No perturbation or rank-stability experiment is supplied. The poor MAEs and reproduced rank correlations can be reported directly.

**Requested action, E:** qualify these as results for the tested features, model family and folds; remove the unsupported general absence-of-signal and rank-instability explanations. No additional modelling experiment is requested. Resolution pending.

## Scope and reproducible commands

Read the current `README.md`, `AGENTS.md`, `outputs/models/README.md` and seasonal notes. Inspected all ten scripts under `src/models/`: `build_panel.py`, `e_common.py`, `fit_models.py`, `forecast.py`, `uncertainty.py`, `predict_new_brands.py`, `new_brand_multimodal.py`, `post_activity_sensitivity.py`, `seasonal_sensitivity.py` and `make_figures.py`. Checked the actual saved panel, target/split inputs, monthly Trends and image features, candidate ZIP/registry, metrics, prediction tables, saved CV grids, bootstrap outputs, forecast coverage/watchlist and seasonal supplement. D's already-completed review was context only; C's original image extraction is not self-certified here.

Commands, executed from the review worktree root:

```powershell
git rev-parse HEAD
& 'C:/Users/Lenovo/Documents/ChatGPT/lane-crawford-brand-momentum/project-final-c/.venv-c/Scripts/python.exe' -B reviews/check_E.py
& 'C:/Users/Lenovo/Documents/ChatGPT/lane-crawford-brand-momentum/project-final-c/.venv-c/Scripts/python.exe' -B reviews/check_E_refits.py
```

The first verifier independently implements target/feature formulas and metric/bootstrap calculations, imports no E analysis script, and writes only review evidence. The second uses independent NumPy median imputation, population-standard-deviation scaling and closed-form Ridge with an intercept. It does not import E's model code. Evidence: `reviews/C_reviews_E_checks.json` and `reviews/C_reviews_E_refit_checks.json`. Environment: Python 3.12.14, NumPy 2.3.5, pandas 3.0.1; SciPy and pyarrow available. Scikit-learn is absent in this environment, so the original complete model-training entry points were not executed.

## Core panel, split and feature checks

- All **570 unique brand-origin rows** match B's target/split handoff: **420 train / 60 purge / 90 test**. Independently reconstructed every target from monthly Trends using arithmetic means before `log1p`; no numerical mismatch at tolerance `1e-10`.
- Reconstructed all eight Trends predictors for every panel row using only the origin month and earlier values. Reconstructed all saved image-feature means using available months within **t−2 through t**, with maximum absolute difference `2.85e-14`.
- Independently reconstructed the full raw **512-dimensional** cosine visual-change feature at every row. It compares month t against the mean of available t−2/t−1 monthly vectors. Missing current/prior history remains missing. **11 visual-change values are missing**; maximum finite reconstruction difference `8.89e-16`.
- Image history coverage: 548 rows have 3 available months, 14 have 2, 3 have 1 and 5 have none. No test rows are silently removed to produce complete image cases.
- Source inspection confirms each CV iteration creates and fits a new imputer/scaler/PCA/Ridge pipeline. PCA is confined to raw CLIP dimensions, and the semantic/change arm remains separate. Univariate screening is descriptive and is not used for predictor selection.
- Fold eligibility reproduces **210 / 270 / 330 training rows**, latest origins **2025-07 / 2025-09 / 2025-11**, and 30 validation rows for October/December 2025 and February 2026. Each satisfies **u+3 ≤ v**; outer purge/test rows are excluded from tuning.

## Core metrics, hyperparameters and uncertainty

All seven saved arms have 90 unique test rows aligned to the same targets. Independently reproduced MAE, population prediction SD and monthly Spearman at the published precision:

| Arm | Independently recomputed MAE |
| --- | ---: |
| Trends only | 0.2039143948 |
| Trends + CLIP | 0.2048044539 |
| Trends + semantic/change | 0.2219922904 |
| Trends + CLIP + YOLO | 0.2399462214 |
| Trends + CLIP + YOLO + OCR | 0.2401206457 |
| Training mean | 0.2438719511 |
| Images only | 0.2469564967 |

Every selected alpha/PCA setting is the minimum of its **saved** CV grid, using the script's ordered selection rule. This checks winner selection from the stored grid, not every grid score by training. The semantic arm has the lowest stored CV MAE (**0.2458463914** versus Trends-only **0.2496191968**). Production remains the explicitly documented fixed operational Trends-only arm. Current code and metadata agree; a present-day snapshot cannot prove the historical timing of that operational decision or that the test was inspected only once.

Trends-only predictions reproduce B's matched-history baseline to maximum absolute difference **4.95e-11**. The independent small Ridge refits reproduce all 90 held-out predictions for Trends-only alpha 100 (maximum error **3.34e-16**) and semantic alpha 1 (**3.28e-15**); the three selected-parameter CV fold MAEs average to the corresponding stored CV scores within **2.78e-17**.

Recomputed all **six** core brand-cluster bootstrap comparisons using 30 complete three-row brand clusters, 1,000 draws, seed 2026, percentile limits 2.5/97.5. Independent implementation averages per-brand paired loss differences over sampled brands, equivalent here because every brand has three rows. Observed differences, interval endpoints, positive-draw shares and zero-containment flags match saved rounding. CLIP interval is **[−0.004335874, +0.006222342]**; semantic **[−0.004101682, +0.043041172]**. The YOLO arm's lower endpoint is only **+0.000036268**; do not oversell a barely positive finite-bootstrap bound. Brand resampling does not model independent calendar-shock uncertainty or adjust the family of comparisons.

## Forecast and production-output checks

The saved prediction table has **510 unique brand-origin-model keys**: 240 retrospective rolling rows, 90 designated validation rows, 90 locked test rows and 90 future rows. Validation origins occur only in their designated block. Recorded training-row counts satisfy label availability for the rolling/validation/future rows; test predictions use the fixed outer training block.

The separate independent NumPy verifier reproduced all 90 August–October forecasts with maximum error below **3.06e-16**, using **510 / 540 / 570 rows** and latest eligible origins **May / June / July 2026** respectively. Old purge/test labels become available for these later refits without changing the locked evaluation. October watchlist membership matches the saved forecasts' top/bottom ten.

The documented historical rolling fits use a globally fixed specification and alpha; they are not nested real-time model selection. The code's designated `out_of_fold` label likewise denotes fits that exclude the validation month's rows, not independent nested selection of alpha at each historical date. Forecasts after July have no observed target in this dataset. These caveats must accompany downstream interpretation.

## Candidate-brand evaluation

The four candidate slugs are disjoint from the portfolio panel. Source inspection confirms no candidate rows enter fit/preprocessing/tuning. Independently reconstructed candidate truths from the actual ZIP series with strict six-month availability. The **112 saved rows** comprise seven arms × four brands × four origins; **84** May–July rows have observed truths, and 28 October rows have none. Training counts are 420 for matched backtests, 570 for updated October fits, zero for the no-training comparator.

Recomputed all pooled multimodal candidate MAEs: zero growth **0.1559117242**, images only **0.1584791619**, Trends+CLIP+YOLO **0.1636004910**, plus OCR **0.1638408413**, Trends-only **0.1891209691**, Trends+CLIP **0.1958213118**, semantic **0.2265978404**. None beats zero growth. These are 12 observations from four brands, a separate evaluation population.

The older candidate Trends-only backtest uses rolling refits rather than the multimodal comparison's fixed 420-row regime; its pooled MAE is **0.1855873332**. Its truths and per-brand saved MAEs also reproduce. Do not merge these two training regimes under one metric. Candidate image-model predictions were inspected as saved outputs; their model fits were not rerun.

## Posting activity sensitivity

Inspected the separate 13-predictor script: only `coverage_status == observed` months in t−2..t are used; features are counts, video share, collaborations and mean hashtags. Cumulative likes/comments/plays are excluded. Imputation/scaling/Ridge are fold-local, and selection uses the same purged calendar folds and alpha grid. The independent verifier reconstructs these activity summaries and reproduces the six-alpha CV grid and selected-alpha test MAE/rank metrics with NumPy. This is separate from the frozen image ladder; source completeness remains an inherited limitation of the historical activity proxies.

## Seasonal supplement

The supplement is explicitly **post-hoc/exploratory**, isolated from the core output files. Independently reconstructed all **660 seasonal-feature rows**, with numerator t−11..t−9 and denominator t−14..t−12; no future source month is used. The current data have no unavailable seasonal rows. The saved grid selects alpha 10, CV MAE **0.2319290066**. Grid scores were inspected, not all refitted.

Recomputed both saved 90-row seasonal test metrics: naive **0.3826580983** and seasonal Ridge **0.2465309472**, including prediction SD and monthly ranks. Both cluster bootstraps reproduce: MAE differences **+0.1787437035** and **+0.0426165524**, with intervals **[0.0916501403, 0.2666336343]** and **[0.0157570112, 0.0745970673]**. Forecast code follows the same u+3 availability rule; seasonal Ridge fits and future prediction values were inspected but not independently refitted. May–July origins do not validate the November–January gifting window.

## Limits and owner resolution record

No full CLIP/YOLO/OCR or Chronos inference was run, no private source-image annotation was claimed, and no PCA-arm model training or exhaustive hyperparameter rerun was performed. Core metrics/targets/bootstrap and seasonal metrics/features/bootstrap were recalculated from actual saved artifacts; selected Ridge fits were independently reproduced as stated above. B's raw collection provenance and C's original extraction quality remain outside this C→E sign-off. Full-window Google Trends normalisation and single-extraction sampling limitations remain; past-only downstream feature construction does not remove them.

The verifier hashes protected model code/results before and after checking and confirms they remain unchanged. No model choice was changed and no additional model experiment was introduced. Review publication is handled on the review branch by C's coordinating session.

| Finding | Owner | Status | Required evidence of resolution |
| --- | --- | --- | --- |
| E-01 figure clipping (P2) | E | Open | Corrected source/figure and replacement of any reused copy |
| E-02 equivalence wording (P3) | E | Open | Qualified uncertainty wording |
| E-03 boundary/rank explanation (P3) | E | Open | Claims limited to observed tested models and metrics |

Numerical checks passing does not resolve these author-facing requests. No owner response was available when this review was written.
