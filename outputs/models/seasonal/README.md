# Post-hoc seasonal sensitivity analysis

**Status: post-hoc, exploratory.** This analysis was added after E's locked test
had already been scored. It is not a predeclared arm, a new independent test,
or a replacement for E's production model. Every generated CSV includes an
`analysis_status=post-hoc` label; all files are isolated in this directory.

## Post-hoc purpose and formulas

Recent-lag predictors may miss a November-January gifting pattern at the October
2026 origin (e.g. Jo Malone, Trudon and Jellycat). This is a sensitivity question,
not evidence in advance that these brands will rise.

For origin t, the unchanged target is:

`target(t) = log1p(mean GT[t+1..t+3]) - log1p(mean GT[t-2..t])`

The added feature and no-fit benchmark are:

`seasonal_growth(t) = log1p(mean GT[t-11..t-9]) - log1p(mean GT[t-14..t-12])`

`seasonal_naive prediction(t) = seasonal_growth(t)`

This is last year's growth over the same target calendar window. All six source
months must be observed and finite; otherwise the feature is unavailable, not a
partial-window mean. The newest source month is t-9. At t=2026-10 the numerator
is Nov 2025-Jan 2026 and the denominator is Aug-Oct 2025. The feature uses only
past months, although Google Trends' full-window normalisation still has the
source look-ahead limitation documented by E.

## Post-hoc protocol (E's settings retained)

- Reuse the frozen 570-row panel and its original split: 420 train, 60 purge,
  and the same 90 test rows. No exclusions or target changes.
- `trends_seasonal` uses E's eight Trends columns plus `seasonal_growth`.
  `e_common.build_model_pipeline` provides median imputation, standardisation
  and Ridge; preprocessing is fitted inside each fold. No PCA.
- Constants are read from `fit_models.py`, `forecast.py` and `uncertainty.py`
  without importing their experiment bodies. E's actual `cv_mae` function and
  month helper are reused through their AST definitions.
- Validation origins: 2025-10, 2025-12, 2026-02; alpha grid: [0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0].
  Each fold admits only train origins u with u+3 <= v. Alpha ties follow E's
  ordered-grid rule. Selected seasonal alpha: **10**, CV MAE **0.231929**.
- Each new arm is evaluated once on the previously scored 90 rows. The
  `trends_only` metrics row and predictions are copied from E, not rerun.
  `model_comparison.csv` retains E's metric columns plus the post-hoc label.

| validation_origin | latest_training_origin | train_rows | validation_rows |
| --- | --- | --- | --- |
| 2025-10 | 2025-07 | 210 | 30 |
| 2025-12 | 2025-09 | 270 | 30 |
| 2026-02 | 2025-11 | 330 | 30 |

## Post-hoc test results

| model | alpha | cv_mae | test_mae | spearman_2026-05 | spearman_2026-06 | spearman_2026-07 | pred_sd | n_test |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| trends_only | 100.0 | 0.2496 | 0.2039 | 0.218 | 0.527 | 0.574 | 0.1655 | 90 |
| seasonal_naive | — | — | 0.382700 | -0.183000 | -0.556000 | -0.323000 | 0.287600 | 90 |
| trends_seasonal | 10.000000 | 0.231900 | 0.246500 | 0.171000 | 0.311000 | 0.500000 | 0.186900 | 90 |

Brand-cluster bootstrap follows `uncertainty.py`: resample all 30 brands with
replacement, retaining all three rows per drawn brand, **1000 draws,
seed 2026**, percentile interval [2.5, 97.5]. The
reference is E's stored `trends_only` predictions. Difference is seasonal-arm
MAE minus trends_only MAE, so negative favours the seasonal arm.

| model | observed_mae_difference | boot_ci_low | boot_ci_high | interval_contains_zero |
| --- | --- | --- | --- | --- |
| seasonal_naive | 0.178744 | 0.091650 | 0.266634 | False |
| trends_seasonal | 0.042617 | 0.015757 | 0.074597 | False |

**seasonal_naive has higher test MAE than trends_only, and the exploratory bootstrap interval excludes zero** (difference +0.178744; 95% interval [+0.091650, +0.266634]).

**trends_seasonal has higher test MAE than trends_only, and the exploratory bootstrap interval excludes zero** (difference +0.042617; 95% interval [+0.015757, +0.074597]).

These intervals are exploratory: the seasonal hypothesis was added after seeing
the locked evaluation and is not adjusted for post-hoc model exploration.
**May-July test origins contain little holiday seasonality**: their target
windows run June-August, July-September and August-October, excluding the
November-January gifting window. This test cannot establish holiday forecasting
performance; any October sign change is a sensitivity result, not validation.

## Post-hoc availability and forecasts

Seasonal availability was checked for **660 brand-origins** (570
panel rows and 90 future rows). **0 cannot be computed**; every
unavailable case and its missing source months is in `seasonal_missing.csv`
(headers only when none are missing). All source windows are in `seasonal_features.csv`.

For each `FORECAST_ORIGINS` value, refit the seasonal arm at its fixed CV alpha
on every panel row u whose label is observable by the end of t (`u+3 <= t`),
exactly as `forecast.py` does. This can include old purge/test rows once their
labels are known; it does not change the backtest. `future_forecasts_seasonal.csv`
contains both seasonal arms for 2026-08, 2026-09, 2026-10; the
naive arm has zero fitted training rows.

| forecast_origin | n_train_rows | latest_training_origin | alpha |
| --- | --- | --- | --- |
| 2026-08 | 510 | 2026-05 | 10.000000 |
| 2026-09 | 540 | 2026-06 | 10.000000 |
| 2026-10 | 570 | 2026-07 | 10.000000 |

## Post-hoc sign disagreements at 2026-10

`watchlist_comparison_2026-10.csv` covers all 30 brands. E's watchlist contains
only 20; the other forecasts are read from E's full
`future_forecasts.csv`, with matching watchlist values verified. Flags compare
`sign(prediction)` with E (zero is a separate sign); either seasonal arm can
trigger the list below. Full values/flags remain in the comparison CSV.

| slug | e_predicted_growth | seasonal_naive | trends_seasonal | seasonal_naive_sign_differs_from_e | trends_seasonal_sign_differs_from_e |
| --- | --- | --- | --- | --- | --- |
| assouline | -0.249779 | 0.122745 | -0.196311 | True | False |
| astier-de-villatte | -0.058229 | 0.163515 | -0.026523 | True | False |
| baccarat | -0.046336 | 0.079467 | 0.013712 | True | True |
| bang-olufsen | 0.097125 | -0.593077 | -0.057437 | True | True |
| buccellati | -0.079841 | 0.349457 | -0.009230 | True | False |
| christofle | -0.133955 | 0.035023 | -0.134097 | True | False |
| flos | 0.089987 | -0.052192 | 0.082055 | True | False |
| frette | -0.189266 | 0.040853 | -0.144092 | True | False |
| jellycat | -0.025298 | 0.350510 | 0.034630 | True | True |
| jo-malone-london | -0.090405 | 1.725326 | 0.290852 | True | True |
| kodak | -0.035941 | 0.361310 | 0.092299 | True | True |
| marshall | -0.073132 | 0.150481 | -0.029033 | True | False |
| noritake | -0.069979 | 0.062919 | -0.040194 | True | False |
| oura | -0.129979 | 0.407725 | 0.002258 | True | True |
| polaroid | 0.145044 | -0.139850 | 0.085973 | True | False |
| stanley | -0.033905 | 0.122723 | -0.019168 | True | False |
| tom-dixon | 0.124352 | -0.222622 | 0.094004 | True | False |
| trudon | -0.262315 | 0.260919 | -0.234623 | True | False |

## Run the post-hoc analysis

```bash
python -B src/models/seasonal_sensitivity.py
```

Dependencies: NumPy, pandas, SciPy, scikit-learn and pyarrow (to read the frozen
panel). Executed versions and input/code hashes are in `analysis_meta.json`.
No data collection or image inference is required. Existing model sources,
outputs, splits and E's watchlist are verified unchanged. The two new seasonal
arms remain post-hoc sensitivities; the production choice is unchanged.
