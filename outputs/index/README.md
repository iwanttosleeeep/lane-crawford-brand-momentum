# Brand Momentum Index — post-hoc exploratory analysis

This index was specified after E's locked test had already been scored. Its
[protocol](PROTOCOL.md) was committed alone as `be116b22938cfe4b9d77aa81b8c49d9830e546ce`
**before any index or validation computation**, then left unchanged. Source
snapshot: `345d465b46a4f3ec21dfc7eb4c5c10b2b668dafe`. This is a downstream ranking summary, not a replacement for
E's forecasting evaluation or a new confirmatory holdout.

## Results

**The PCA index does not add value over model_forecast: its pooled test correlation is lower, with the paired 95% difference interval wholly below zero.**

Pooled Spearman difference (PCA minus model_forecast): -0.8522,
paired brand-cluster 95% interval [-1.2735, -0.3584].
All methods below use the same complete-case test cohort. Higher rho is better.
Rows are resampled by brand, preserving the three overlapping test origins.

| scope | method | n_rows | spearman | ci_low | ci_high | rho_difference_vs_model_forecast | difference_ci_low | difference_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-05 | index_pca | 30 | -0.2360 | -0.5825 | 0.2095 | -0.4543 | -1.1004 | 0.3427 |
| 2026-05 | model_forecast | 30 | 0.2182 | -0.2179 | 0.5783 | 0.0000 | 0.0000 | 0.0000 |
| 2026-05 | search_yoy | 30 | -0.2534 | -0.6149 | 0.1669 | -0.4716 | -1.1090 | 0.2945 |
| 2026-05 | index_equal_weight | 30 | 0.0478 | -0.3276 | 0.4773 | -0.1704 | -0.7427 | 0.4951 |
| 2026-05 | index_pca_without_announcement | 30 | -0.1430 | -0.5153 | 0.3196 | -0.3613 | -1.0646 | 0.5059 |
| 2026-06 | index_pca | 30 | -0.5030 | -0.7587 | -0.1639 | -1.0305 | -1.4613 | -0.4531 |
| 2026-06 | model_forecast | 30 | 0.5275 | 0.1713 | 0.7512 | 0.0000 | 0.0000 | 0.0000 |
| 2026-06 | search_yoy | 30 | -0.3184 | -0.6412 | 0.0364 | -0.8458 | -1.3045 | -0.2292 |
| 2026-06 | index_equal_weight | 30 | -0.0861 | -0.4740 | 0.2624 | -0.6136 | -0.9643 | -0.2150 |
| 2026-06 | index_pca_without_announcement | 30 | -0.5244 | -0.7617 | -0.1644 | -1.0518 | -1.4887 | -0.3832 |
| 2026-07 | index_pca | 30 | -0.4234 | -0.6850 | -0.0563 | -0.9971 | -1.3691 | -0.4862 |
| 2026-07 | model_forecast | 30 | 0.5737 | 0.2605 | 0.7773 | 0.0000 | 0.0000 | 0.0000 |
| 2026-07 | search_yoy | 30 | -0.1230 | -0.5304 | 0.2702 | -0.6968 | -1.1270 | -0.1642 |
| 2026-07 | index_equal_weight | 30 | -0.0220 | -0.4356 | 0.3341 | -0.5958 | -0.9239 | -0.2421 |
| 2026-07 | index_pca_without_announcement | 30 | -0.5088 | -0.7590 | -0.1927 | -1.0825 | -1.4822 | -0.5195 |
| pooled | index_pca | 90 | -0.3835 | -0.6316 | -0.0927 | -0.8522 | -1.2735 | -0.3584 |
| pooled | model_forecast | 90 | 0.4687 | 0.1887 | 0.6692 | 0.0000 | 0.0000 | 0.0000 |
| pooled | search_yoy | 90 | -0.2256 | -0.5264 | 0.0954 | -0.6944 | -1.1370 | -0.1569 |
| pooled | index_equal_weight | 90 | -0.0049 | -0.3388 | 0.3194 | -0.4737 | -0.8204 | -0.0708 |
| pooled | index_pca_without_announcement | 90 | -0.4246 | -0.6581 | -0.1286 | -0.8933 | -1.3091 | -0.3374 |

Validation uses May–July 2026 **origins**, with targets in the following three
months, not holiday-season origins. Seasonal cautions are a separate post-hoc
October diagnostic. Bootstrap draws = 1000, seed = 2026; the finite-draw
counts are in validation.csv. Test exclusions = 0.

## Components and frozen fit

All four components use only publication/Trends months <= origin t and complete
inclusive calendar windows through 2026-10:

- search_yoy = log1p(mean GT[t-2..t]) - log1p(mean GT[t-14..t-12]).
- model_forecast = E's trends_only y_pred: out_of_fold for training, test for
  May–July, future for August–October. rolling_retrospective is never used.
- posting_change = log1p(sum posts[t-2..t]) - log1p(sum posts[t-5..t-3]).
  Every month must have D's observed coverage status; unavailable is never zero.
- announcement_share = keyword-positive / classified captioned posts, pooled
  over t-2..t. Empty captions are excluded and their count is reported. All
  three months must be observed; post keys/months exactly match the numeric
  exports. This secondary proxy is not verified launch activity.

The caption method was selected using independent Claude/ChatGPT reviews,
**not human labels**; its small-sample precision uncertainty is described in
[the caption audit](../../data/instagram/caption_news/README.md). The
three-component ablation below removes its influence without changing fit or
test membership. No caption model or collection was rerun.

Only complete four-component rows in E's fixed 2025-01..2026-02 training split
fit either scaler/PCA. E supplies compliant OOF forecasts for just three
months; other training months and the purge stay explicitly unscored. The
three-component PCA uses precisely the same 89 fit rows.

| origin_month | n_fit_rows |
| --- | --- |
| 2025-10 | 29 |
| 2025-12 | 30 |
| 2026-02 | 30 |

Each component is standardised using its training mean and population SD.
Full-SVD PC1 is oriented to positive search_yoy loading; its score is the dot
product of the centred standardised vector and the signed unit loading vector.
Equal weight = mean of the four standardised components. The three-component
ablation has its own training-only scaler/PCA. No target-based weights, tuning,
imputation or later refitting. Loadings are PCA coefficients, not coefficients
from a supervised growth regression.

| index_version | component | training_mean | training_scale | pc1_loading | explained_variance_ratio |
| --- | --- | --- | --- | --- | --- |
| index_pca | search_yoy | 0.2410 | 0.3815 | 0.6636 | 0.3157 |
| index_pca | model_forecast | 0.0153 | 0.1456 | -0.2638 | 0.3157 |
| index_pca | posting_change | 0.0103 | 0.3116 | 0.3901 | 0.3157 |
| index_pca | announcement_share | 0.2373 | 0.1620 | 0.5813 | 0.3157 |
| index_pca_without_announcement | search_yoy | 0.2410 | 0.3815 | 0.6233 | 0.3882 |
| index_pca_without_announcement | model_forecast | 0.0153 | 0.1456 | -0.6304 | 0.3882 |
| index_pca_without_announcement | posting_change | 0.0103 | 0.3116 | 0.4628 | 0.3882 |

PCA maximises component variance, not correlation with future demand. Component
directions can disagree; a positive search loading does not force other loadings
positive. Training-period scores use the full frozen training fit and are
descriptive in-sample scores, not point-in-time estimates of a 2025-deployed index.

## October watchlist and flags

All 30 existing brands are ranked by descending PCA score, ties by slug:
1–9 green, 10–21 amber, 22–30 red. A green label means a relative top-30%
score, and can accompany a negative model forecast. No label is assigned if an
origin lacks a score for any of the 30; reduced-universe ranks are not substituted.

| portfolio_rank | brand_name | index_pca | model_forecast | label | flags |
| --- | --- | --- | --- | --- | --- |
| 1 | Jo Malone London | 2.7211 | -0.0904 | green | seasonal caution |
| 2 | Artemide | 1.7315 | 0.0960 | green |  |
| 3 | Anya Hindmarch | 0.8493 | -0.0053 | green |  |
| 4 | Knoll | 0.8433 | -0.2218 | green |  |
| 5 | Louis Poulsen | 0.7931 | 0.0311 | green |  |
| 6 | Fortnum & Mason | 0.6402 | 0.4649 | green | uncertain |
| 7 | Frette | 0.3875 | -0.1893 | green | seasonal caution |
| 8 | Trudon | 0.3773 | -0.2623 | green | seasonal caution |
| 9 | Vitra | 0.3187 | -0.2354 | green |  |
| 10 | Assouline | 0.2661 | -0.2498 | amber | uncertain; seasonal caution |
| 11 | Teenage Engineering | 0.2628 | 0.1577 | amber |  |
| 12 | Sennheiser | 0.1664 | 0.0437 | amber |  |
| 13 | Marshall | 0.0698 | -0.0731 | amber | seasonal caution |
| 14 | Buccellati | -0.1428 | -0.0798 | amber | uncertain; seasonal caution |
| 15 | Nothing | -0.1724 | -0.0055 | amber | uncertain |
| 16 | Oura | -0.2612 | -0.1300 | amber | seasonal caution |
| 17 | Herman Miller | -0.2910 | 0.1023 | amber | uncertain |
| 18 | Baccarat | -0.3313 | -0.0463 | amber | uncertain; seasonal caution |
| 19 | Astier de Villatte | -0.3653 | -0.0582 | amber | seasonal caution |
| 20 | Jellycat | -0.5853 | -0.0253 | amber | seasonal caution |
| 21 | Stanley | -0.7184 | -0.0339 | amber | uncertain; seasonal caution |
| 22 | Flos | -0.8949 | 0.0900 | red | seasonal caution |
| 23 | Kodak | -0.9352 | -0.0359 | red | seasonal caution |
| 24 | Polaroid | -1.0293 | 0.1450 | red | uncertain; seasonal caution |
| 25 | Noritake | -1.1799 | -0.0700 | red | seasonal caution |
| 26 | Tom Dixon | -1.1942 | 0.1244 | red | seasonal caution |
| 27 | Christofle | -1.2282 | -0.1340 | red | seasonal caution |
| 28 | LEGO | -1.2956 | 0.0100 | red |  |
| 29 | Bang & Olufsen | -2.3867 | 0.0971 | red | uncertain; seasonal caution |
| 30 | Aesop | -3.5094 | 0.1417 | red | uncertain |

| label | n | uncertain | seasonal_caution |
| --- | --- | --- | --- |
| amber | 12 | 6 | 8 |
| green | 9 | 1 | 3 |
| red | 9 | 3 | 7 |

Uncertain = ten widest Chronos growth intervals per origin (ties by slug),
independently of the index. Widths exist only in May–October 2026; outside that
range the uncertainty value is missing and uncertainty_flag_available is false.
Widths are a relative uncertainty indicator; the existing Chronos calibration
does not support treating these as calibrated 80% intervals. Seasonal caution
marks **all** October brands in the existing seasonal sign-disagreement file,
including a disagreement from either seasonal arm. Neither flag changes labels.

![Index over time by brand](figures/index_over_time.png)

![October watchlist](figures/watchlist_2026-10.png)

## New brands — separate frozen-transform case study

Not used in fitting or test validation and assigned **no portfolio ranks or
colour labels**. Trends come directly from the four files in Google Trends New
Brands.zip. E's existing October trends_only predictions are used. D's original
post aggregation script is run unchanged with its documented new-brand inputs
and snapshot date, saving only the separate monthly summary/checks under
new_brand_activity/. Counts, coverage and caption denominators use the same rules.

| brand_name | search_yoy | model_forecast | posting_change | announcement_share | index_pca | index_equal_weight | missing_components |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BAGGU | 0.1770 | -0.1761 | 0.0260 | 0.1781 | 0.0425 | -0.4491 |  |
| Dusen Dusen | -0.1456 | 0.0114 | -0.4700 | 0.1429 | -1.6056 | -0.7909 |  |
| Our Place | 0.0140 | 0.1024 | 0.1752 | 0.2364 | -0.3495 | 0.1318 |  |
| Owala | 0.2194 | -0.2385 | -0.1609 | 0.2742 | 0.3401 | -0.5302 |  |

## Coverage, descriptive engagement and limits

| split | origin_month | n_rows | n_scored | n_ranked |
| --- | --- | --- | --- | --- |
| future | 2026-08 | 30 | 30 | 30 |
| future | 2026-09 | 30 | 30 | 30 |
| future | 2026-10 | 30 | 30 | 30 |
| purge | 2026-03 | 30 | 0 | 0 |
| purge | 2026-04 | 30 | 0 | 0 |
| test | 2026-05 | 30 | 30 | 30 |
| test | 2026-06 | 30 | 30 | 30 |
| test | 2026-07 | 30 | 30 | 30 |
| train | 2025-01 | 30 | 0 | 0 |
| train | 2025-02 | 30 | 0 | 0 |
| train | 2025-03 | 30 | 0 | 0 |
| train | 2025-04 | 30 | 0 | 0 |
| train | 2025-05 | 30 | 0 | 0 |
| train | 2025-06 | 30 | 0 | 0 |
| train | 2025-07 | 30 | 0 | 0 |
| train | 2025-08 | 30 | 0 | 0 |
| train | 2025-09 | 30 | 0 | 0 |
| train | 2025-10 | 30 | 29 | 0 |
| train | 2025-11 | 30 | 0 | 0 |
| train | 2025-12 | 30 | 30 | 30 |
| train | 2026-01 | 30 | 0 | 0 |
| train | 2026-02 | 30 | 30 | 30 |

component_missingness.csv gives every unavailable component with the offending
months/source reason, including nominal early training origins without OOF
forecasts. fit_rows.csv is the exact fitting cohort; test_exclusions.csv records
common-cohort exclusions. momentum_index.csv preserves the full 30 x 22 grid,
including purge and otherwise unscoreable rows; no alternate forecast source is
substituted. Component and flag availability columns distinguish missingness
from a true zero or a false flag.

mean_log1p_likes_change is **descriptive only**: arithmetic mean of D's monthly
mean_log1p_likes_observed over t-2..t minus that over t-5..t-3, requiring all six
observed finite summaries. Likes/comments were cumulative at the Nov-2026 scrape;
they are never fitted, ranked, or used as historical predictors.

Google Trends is independently normalised within each full retrieved series;
future peaks can affect historical scaling, the log1p change is not exactly
scale invariant, and one extraction cannot quantify sampling variation. Raw
levels/ranks are not absolute cross-brand search volumes or sales. Publication
windows enforce the historical month cutoff, but the Nov-2026 Instagram snapshot
does not establish true point-in-time completeness; captions may have changed
after publication. E's OOF forecasts retain E's already selected settings. The
index evaluation, announcement selection and seasonal sensitivity are post-hoc.
Correlated signals, sparse OOF coverage and only three test origins limit
generalisation. New-brand distribution shift is not corrected by frozen scaling.

## Protocol deviations

None. The three-month OOF fitting restriction, unavailable early-origin scores,
absence of pre-May Chronos widths, complete-case rules and secondary-component
ablation were explicitly frozen before computation. No existing file, target,
split, model result, caption classification or Trends observation was changed.

## Reproduce

From the repository root, using the committed protocol and code:

```bash
python -m pip install numpy==2.5.3 pandas==3.0.6 scipy==1.18.1 scikit-learn==1.9.1 matplotlib==3.11.2
python -B src/index/build_momentum_index.py
```

Python 3.14.6; CPU; deterministic full SVD; bootstrap seed 2026.
The builder checks the exact runtime versions and the separately committed,
unchanged protocol before computation. It writes only outputs/index/ and never
rewrites PROTOCOL.md. metadata.json records code/protocol commits, source digests,
runtime versions, cohort counts and post-key checks. Generated tables and this
README are computed from the inputs, rather than transcribed numbers.
