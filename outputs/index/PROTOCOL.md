# Brand Momentum Index — frozen protocol

This downstream analysis is **post-hoc / exploratory**: E's locked test has already
been scored. This protocol must be committed alone before any index values or
validation metrics are computed. It will never be edited; implementation
deviations belong in README.md. No existing repository file is changed.

## Sources, time and components

Source snapshot: repository main commit
`345d465b46a4f3ec21dfc7eb4c5c10b2b668dafe`. Join brands with the official
`slug` / `instagram_handle` mapping in brands.csv (30 existing brands) and
new_brands.csv (four separate candidates). Calendar windows are inclusive UTC
months. Origin t is the **end** of the month. Exclude all months after 2026-10,
including the partial November scrape month. Never read future outcomes to
construct a component. Require every specified month in a window; unavailable
months stay missing, with reasons recorded, and are never replaced by zero.

Four components, in this order:

1. **search_yoy** = log1p(mean GT[t-2..t]) -
   log1p(mean GT[t-14..t-12])). Use outputs/trends/trends_monthly.csv;
   arithmetic means precede log1p. Respect valid_from and require six finite,
   valid monthly observations, including the specified three older months.
2. **model_forecast** = E's frozen trends_only y_pred from
   outputs/models/all_predictions.csv. Accept only out_of_fold for training
   origins, test for 2026-05..07, and future for 2026-08..10. **Never use
   rolling_retrospective.** Do not refit E or change any split.
3. **posting_change** = log1p(sum n_posts_full[t-2..t]) -
   log1p(sum n_posts_full[t-5..t-3])). Use
   outputs/instagram/monthly_post_activity.csv. Every one of the six months
   must have D's coverage_status = observed, month_is_partial = 0, and a finite
   count. before_first_observed_post, no_post_in_export_unverified and partial
   months are unavailable, not verified zeros.
4. **announcement_share** = sum kw_new / number of classified captioned posts
   published in t-2..t, from data/instagram/caption_news/post_caption_news.csv.
   Pool posts across the three months, rather than averaging monthly shares.
   Require all three months observed under D's coverage rule and exact post-key
   agreement with the numeric post exports. Use has_caption = 1 with kw_new in
   {0,1}; exclude empty captions from the denominator, report that denominator
   and missing-caption count. A zero denominator or missing classification for
   a nonempty caption makes the component unavailable. This is a **secondary**
   component based on a small independent-LLM audit, not human ground truth.

Likes, comments and video plays are **not components** and never enter scaling,
PCA, ranking or validation predictors. Report mean_log1p_likes_change solely as
a descriptive column: mean of D's three monthly mean_log1p_likes_observed values
in t-2..t minus the analogous mean in t-5..t-3, requiring six observed months
and six finite monthly summaries. These are cumulative Nov-2026 snapshot
interactions; this column is not a historical predictor.

## Fitting and application

E's locked training calendar is 2025-01..2026-02; purge 2026-03..04; test
2026-05..07; future 2026-08..10. Fit only existing-brand training rows with all
four components finite. The actual OOF source has only **2025-10, 2025-12,
2026-02**, at most **90** eligible rows before component missingness, not 420.
Report exact fit rows and exclusions. New brands, purge, test and future rows
never affect fitting. Training scores are descriptive in-sample PCA scores,
not a further prospective validation of the fitted index.

Fit StandardScaler (population variance, ddof=0), then PCA(n_components=1,
svd_solver="full") on that same complete-case training matrix. No imputation,
clipping, winsorisation, target-based fitting or hyperparameter search.
index_pca = (Z - PCA training mean) dot PC1; orient PC1 so its search_yoy
coefficient is positive. If this coefficient is zero, stop and document the
problem rather than selecting a sign from outcomes. index_equal_weight = mean
of the four training-standardised components. Freeze both transforms and use
them unchanged for every scored row, including all later origins and new
brands. Report scaler means/scales, signed unit-vector PC1 coefficients
("loadings"), eigenvalue and explained_variance_ratio.

For the predeclared secondary-component ablation, fit a separate three-column
StandardScaler/PCA with search_yoy, model_forecast and posting_change, using
**exactly the same training rows** as the four-component index; orient it the
same way. This holds fitting/evaluation membership constant. Its output is
index_pca_without_announcement.

Produce the full existing-brand 30 x monthly-origin grid 2025-01..2026-10,
including unavailable origins with explicit missing-component reasons. No
permitted E forecast exists for other training origins or the purge: do not
invent it or score those rows with an alternate source. A score requires all
components for its corresponding version.

## Labels and separate flags

At any origin with all 30 existing brands scored, sort descending index_pca,
breaking exact ties by ascending slug. Ranks 1..9 (top 30%) are **green**;
10..21 **amber**; 22..30 (bottom 30%) **red**. If fewer than 30 are scored,
leave ranks/labels unavailable for that origin and report the coverage; do not
silently redefine a percentile against a reduced universe. Labels are relative
ranks and do not imply positive/negative absolute growth.

Independently rank Chronos interval_width descending at each origin, ties by
ascending slug. The top **10 of 30** (top third) receive **uncertain**, using
outputs/trends/chronos_quantiles/growth_quantiles.csv. Require all 30 widths
finite and nonnegative for an origin-level threshold. Chronos covers only
2026-05..10; elsewhere uncertainty flag availability is false and its value
is missing, rather than declaring confidence. This is a relative-width flag,
not a claim of calibrated 80% coverage. Record widths, ranks and availability.

At 2026-10, **seasonal caution** applies to every slug listed in
outputs/models/seasonal/sign_disagreements_2026-10.csv (either seasonal arm's
sign disagreement, not just the Ridge arm). Outside that origin the flag is
false. Neither flag changes rank or label.

## Validation, comparison and uncertainty

Use only E's locked 2026-05, 2026-06, 2026-07 targets from
outputs/trends/targets_and_split.csv. Report the expected 90 rows and all
exclusions. Use a single common complete-case cohort across all five methods:
index_pca, model_forecast alone, search_yoy alone, index_equal_weight, and
index_pca_without_announcement. Compute Spearman correlation with realised
target_growth separately for each month and pooled. Spearman uses average
ranks for ties; report undefined correlations as missing.

Brand-cluster percentile bootstrap: 1000 draws, numpy default_rng(seed=2026),
sample the sorted eligible existing-brand slugs with replacement, retaining
all test-origin rows for every sampled brand, with multiplicity. Use identical
brand draws for all methods, the monthly and pooled summaries. Report 2.5th
and 97.5th percentiles and the number of finite draws; do not convert undefined
correlations to zero. Also report paired bootstrap intervals for each method's
rho minus model_forecast rho, using the same draws, to assess added ranking
information. State that the PCA index adds test evidence over model_forecast
only if its **pooled paired 95% difference interval is wholly above zero**;
otherwise state no demonstrated added value (and report if it is worse).
These are exploratory comparisons after the locked test was previously seen,
not a new confirmatory holdout or evidence of causal business impact. Do not
alter components, weights, labels, fitting membership or thresholds after
examining these results.

## New brands

BAGGU, Dusen Dusen, Our Place and Owala are never used in fitting, threshold
selection or validation. Read their exact per-brand files from the repository's
Google Trends New Brands.zip (Google Trends New Brands/), respect valid_from
and the same cutoff/windows. Use trends_only predicted_growth at forecast_origin
2026-10 from outputs/models/new_brand_predictions.csv. Reuse D's unchanged
src/instagram/build_post_activity.py with post_engagement_new_brands.csv,
new_brands.csv and snapshot-date 2026-11-24, directing its separate aggregation
and checks under outputs/index/. Apply the identical count/coverage and
descriptive-like definitions. Use the same caption-news table and official
handle mapping. Score complete cases with the frozen 30-brand transforms;
report missing components if not possible. Output a separate October table
with **no portfolio rank or colour label**; do not rank the four within the 30.

## Reproducibility, scope and outputs

Execution versions fixed before computation: Python **3.14.6**, numpy **2.5.3**,
pandas **3.0.6**, scipy **1.18.1**, scikit-learn **1.9.1**, matplotlib **3.11.2**.
PCA uses deterministic full SVD; bootstrap seed **2026**, draws **1000**.
No pretrained model is run: use the already committed E, Chronos and caption
outputs. Record source-file SHA256 digests, base/code/protocol commits and
actual runtime versions in outputs/index/metadata.json. The protocol is
enforced as a separately committed, unchanged file before execution.

New code only: src/index/build_momentum_index.py. New outputs only under
outputs/index/: momentum_index.csv, watchlist_2026-10.csv, validation.csv,
new_brands_2026-10.csv, README.md; supplementary fit rows/loadings, component
coverage, aggregation checks and metadata; figures/index_over_time.png
(one panel per existing brand) and figures/watchlist_2026-10.png. Run from the
repository root: `python src/index/build_momentum_index.py`. Do not modify or
rerun any existing Trends collection, model/baseline result, split or caption
classification. Do not commit raw captions, raw exports or model weights.

Known limitations to discuss: post-hoc status; full-window independently
normalised Google Trends (source look-ahead and sampling uncertainty; log1p
growth is not exactly scale invariant); possible caption edits and incomplete
Instagram history; noisy independent-LLM announcement labels; OOF coverage
restricted to three training months and E's already selected settings;
correlated components and PC1 maximising variance rather than forecast skill;
uncalibrated Chronos widths; relative labels rather than sales forecasts.
