# Project handbook — Lane Crawford Brand Discovery

> Detailed working handbook used by the team and coding agents during the project (formerly the repository README). For an overview of the project, results and deliverables, see [README.md](README.md). Status lines below are kept as recorded during the project.

CUHK STAT6207 Applied Deep Learning · Group 14 · Topic 2: Lane Crawford Brand Discovery

## 1. Project objective and current status

**Research question:** Can features extracted from brands' Instagram images using pretrained deep learning models improve forecasts of future Google Trends interest, compared with a Trends-only baseline?

We study **30 existing Lane Crawford brands**, plus four separate candidate brands (BAGGU, Dusen Dusen, Our Place and Owala). The deliverables are evaluated forecasts, a descriptive Brand Momentum Index, a buyer-oriented watchlist and commercial recommendations.

**Pipeline:** Instagram posts → pretrained CLIP / YOLO / OCR → brand-month image features; historical Google Trends → targets and baseline forecasts; combine both → multimodal evaluation → descriptive index, watchlist and dashboard. Caption analysis and pretrained Chronos provide supplementary evidence.

**Frozen prediction target:** For brand b at forecast origin month t,

y(b,t) = log(1 + mean Google Trends during t+1 to t+3) − log(1 + mean Google Trends during t−2 to t).

This is next-three-month versus past-three-month search-interest growth, not sales or absolute search volume. The frozen chronological split is **420 train / 60 purge / 90 test** brand-months (Section 4). Candidate brands never enter training or tuning.

### Confirmed project scope — 3 December 2026

The project owner confirms that **Worldwide data and purposive brand selection are acceptable**. We retain the existing 30-brand methodology: Jellycat and Stanley plus 28 brands screened for retailer availability, official Instagram/Trends coverage and category breadth after ranking 407 brands by Wikipedia pageviews. This supports a feasible portfolio study, not a random-sample population estimate. Worldwide Trends offers denser coverage than the sparse HK supplement; no result establishes HK forecast transfer. See [scope, collection practices and reproduction limits](PROJECT_SCOPE_AND_REPRODUCIBILITY.md).

AI session transcripts and conversation links are **not required submissions for this final project**, as clarified by the project owner. Members remain responsible for accurate descriptions of AI assistance, code, modifications and verification. The earlier audit's M01/M02 approval requests and M04 submission requirement are superseded by this clarification.

### Status — 3 December 2026 (approved release; quantitative analysis frozen)

The core analyses and supplementary experiments are merged through PR #13; the presentation package (PR #15) and buyer-facing business interpretation (PR #16) are also merged into main. **Freeze the analysis**: do not collect more data, add models, alter the frozen protocol or tune against the test set merely to improve results. All five independent workstream reviews have been delivered and are now collected under `reviews/`. The project owner has approved the audit corrections for release; see [AUDIT_RESOLUTION.md](AUDIT_RESOLUTION.md). Remaining group work is member names (intentionally unchanged here), rehearsal, video recording/submission and the IEEE report. The release PR records the final merge SHA and deployment verification. Quantitative analysis is **FROZEN** against the baseline and artifact digest in AUDIT_RESOLUTION.md.

| Deliverable | Status | Evidence |
| --- | --- | --- |
| B: Trends baselines, Chronos, HK and momentum shifts | Complete; independently reviewed, B's documentation corrections resolved (PR #22) | [Trends results](outputs/trends/README.md), [D's review](reviews/D_reviews_B.md) |
| C: frozen sample, CLIP and YOLO | Complete; independent committed-file review passed | [Image feature notes](outputs/images/clip_yolo_notes.md), [B's review](reviews/B_reviews_C.md) |
| D: OCR, monthly integration and post activity | Complete; independently reviewed | [Integration checks](outputs/images/integration_checks.md), [C's review](reviews/C_reviews_D.md) |
| E: model comparison, evaluation, forecasts and candidate backtest | Complete; numerical review passed, E-01–03 corrections resolved (PR #23) | [Model results](outputs/models/README.md), [C's review](reviews/C_reviews_E.md) |
| A: four candidate brands and image handoff | Complete | [Candidate features](outputs/new_brands/images/README.md), [candidate results](outputs/models/new_brand_multimodal_metrics.csv) |
| Seasonal sensitivity and Chronos intervals | Complete, supplementary | [Seasonal results](outputs/models/seasonal/README.md), [Chronos calibration](outputs/trends/chronos_quantiles/README.md) |
| Caption analysis | Complete, exploratory | [Caption audit](data/instagram/caption_audit_metrics.md), [announcement signal](data/instagram/caption_news/README.md) |
| Brand Momentum Index | Complete, exploratory | [Frozen protocol](outputs/index/PROTOCOL.md), [results](outputs/index/README.md) |
| Static dashboard | Delivered; audit wording approved for release, verification recorded in AUDIT_RESOLUTION.md | [Dashboard](docs/dashboard/index.html), [rebuild/deploy instructions](docs/dashboard/README.md) |
| Topic/query level-shift check | Complete, supplementary | [Level-shift results](outputs/trends/level_shift_check/README.md) |
| Independent workstream reviews | All five delivered; prior responses and audit corrections recorded | [Review index](reviews/README.md), Section 7 |
| Business interpretation and buyer recommendations | Delivered; audit wording approved for release, verification recorded in AUDIT_RESOLUTION.md | [Business interpretation](outputs/interpretation/business_interpretation.md) |
| Presentation slides and speaker notes | 14-slide package approved; rendering checks recorded, rehearsal pending | [Presentation README](presentation/README.md), [PDF](presentation/Brand_Momentum_Presentation.pdf), [slides with notes](presentation/index.html) |
| Presentation video | Pending | Section 5 |
| Final IEEE report | Pending | Sections 5 and 8 |

### Main findings

- On the common 90-row locked test, matched-history Trends-only Ridge MAE = **0.2039**; adding CLIP = **0.2048**, adding YOLO = **0.2399**, and adding OCR = **0.2401**. CLIP shows no demonstrated improvement; the larger image blocks perform worse. Extended-history Ridge (0.1893) and pretrained Chronos (0.1920) are separate benchmarks, not matched-data image ablations.
- The 30-brand production watchlist uses fixed Trends-only Ridge. Posting-activity and seasonal sensitivities do not improve its test MAE. The four-brand external check includes all image-model arms; none beats the zero-growth reference (0.1559 MAE, 12 observed candidate rows).
- Chronos sampling q50 MAE is 0.1828; its nominal central 80% sampling intervals cover only 44/90 test outcomes (48.89%). These are not calibrated 80% prediction guarantees.
- The exploratory PCA index has pooled test Spearman −0.3835 versus +0.4687 for E's forecast alone. Keep it as a descriptive composite, not a validated future-demand ranking or buying recommendation.
- The fresh Google Trends topic series reproduce the Aesop, Artemide and Jo Malone London shifts, but none meets the predeclared query-confirmation rule. Treat these as topic/query discrepancies, not proven demand changes or proven classification artefacts.

See each linked report for precise methods, uncertainty, coverage and limitations. Preserve negative results. Matched Ridge versus zero growth and Chronos versus matched Ridge have MAE-difference intervals containing zero; lower point error alone does not establish superiority. The negative continuation correlation can reflect a shared level entering predictor and target with opposite signs, so it does not validate a peak-avoidance buying policy. Caption forecast contribution was not tested in E's ladder.

## 2. Available data and access

| Resource | Location | Notes |
| --- | --- | --- |
| **brands.csv** | This repository root | 30 selected brands, brand slug, category, official Instagram handle, Google Trends query/topic, expected Trends filename and valid-from date |
| **Google Trends.zip** | This repository root | Extract the ZIP; its 30 CSVs are in `Google Trends/`, matching `brands.csv` |
| **images.zip** (~3.7 GB) | **Google Drive link shared privately in the group chat** | Instagram images organised by account, plus a download manifest. Not stored in GitHub |
| **src/collection/download_images.py** | This repository | Original image downloader and source-post sampling script |
| **src/collection/apify_inputs/** | This repository | All **four original Apify run inputs**, including the preliminary probe; do not confuse the probe with final data |
| **src/collection/analyse_probe.py** | This repository | Original first-probe evaluation script |
| **src/collection/APIFY_RUNS.md** | This repository | Recorded run settings, returned item counts and which three exports formed the final dataset |
| **Google Trends collection scripts** | [src/trends/README.md](src/trends/README.md) | Original Worldwide collection/recheck/finalisation provenance and the separate resumable HK collector |
| **HK Trends supplement** | [outputs/trends/hk_trends_monthly.csv](outputs/trends/hk_trends_monthly.csv) | 30 brands, 60 months; HK-specific sparse series with an explicit Baccarat topic exception |
| **New-brand CLIP/YOLO/OCR features** | [outputs/new_brands/images/README.md](outputs/new_brands/images/README.md) | A's 280-image handoff and 100-row integrated monthly grid for four candidates; never used for training or tuning |
| **D: OCR + monthly image features** | [outputs/images/ocr_notes.md](outputs/images/ocr_notes.md) | `ocr_features.parquet`, `monthly_image_features.parquet` (750 slug x month rows); schema in [feature_dictionary.md](outputs/images/feature_dictionary.md), checks in [integration_checks.md](outputs/images/integration_checks.md) |
| **D supplement: post activity** | [outputs/instagram/README.md](outputs/instagram/README.md) | `monthly_post_activity.csv`; engagement columns are descriptive only (point-in-time rule) |
| **Other collection code** | See src/collection/README.md | Earlier Lane Crawford catalogue/brand-selection scripts remain to be restored |

**Instagram dataset:** 22,850 downloaded images across 30 brands. See the included manifest for image metadata.

Do not upload the full image ZIP, extracted images, large embeddings, raw Apify exports, or pretrained model weights to GitHub. Raw exports may include captions or personal information; only the original **Apify input settings** and privacy-safe collection scripts are versioned. Small tables, reproducible code, figures, and technical notes belong here.

### Trends collection provenance and HK supplement (28 Nov 2026)

The original Worldwide collection uses **`geo=""`**, one brand/topic or query at
a time, and `today 5-y`. Monthly averaging is performed during fetching and
rechecking by `fetch_google_trends.py` and `recheck_google_trends.py`.
`finalize_trends.py` selects and copies the already aggregated monthly series,
adding `valid_from` metadata; it does not perform the averaging.
See [the collection methodology](src/trends/README.md).

The separate **`geo="HK"`** handoff contains **1,800 rows (30 brands x 60 months,
2021-11 through 2026-10)**. Baccarat is the explicit exception: the HK query
`Baccarat crystal` returned empty responses, so topic `/g/1ymztwqsw` was supplied
instead; every Baccarat row records the changed source/term. The other 29 terms
are unchanged. See [the exception](outputs/trends/hk_collection/overrides/baccarat/README.md).

HK is sparse: **1,084/1,800 recorded zeros (60.22%)**, with at least 54 zero
months for 15 brands. Nothing's three pre-validity months remain unavailable for
analysis. HK and Worldwide are independently normalised indices, not comparable
absolute search volumes. [Completed HK notes](outputs/trends/hk_collection/README.md)
supersede the status of the preserved earlier blocked/stopped reports. This
supplement does not replace the frozen Worldwide data, baseline/model outputs
or training/test split. The new-brand feature handoff remains outside training
and tuning.

### Instagram post-level engagement metadata (added 27 Nov 2026)

The **numeric-only** post metadata extracts have now been checked and committed. These are **full scraped-post exports**, not C's curated image sample or a model-ready historical feature table:

| Dataset | Repository path | Scope | Valid posts | UTC post dates | Apify snapshot |
| --- | --- | --- | ---: | --- | --- |
| Existing portfolio | [`data/instagram/post_engagement.csv`](data/instagram/post_engagement.csv) | 30 official brand accounts from `brands.csv` | **12,164** | 2024-11-01 to 2026-11-22 | **2026-11-22** |
| New-brand candidates | [`data/instagram/post_engagement_new_brands.csv`](data/instagram/post_engagement_new_brands.csv) | BAGGU, Dusen Dusen, Our Place, Owala | **1,732** | 2024-11-01 to 2026-11-24 | **2026-11-24** |

- The existing-brand file matches the documented final Apify runs: **12,167** retrieved items minus **three** `restricted_page` error items = **12,164** post rows; `trudon.json` contributes 286, `part1.json` 2,858, and `part2.json` 9,020. Both uploads have unique `shortCode` values, valid UTC timestamps/month keys, valid nonnegative integer fields and correct account sets. **No duplicate post keys** appeared within or across these two extracts. These are *structural checks* of the supplied CSVs, not a second independent rerun of the original JSON-to-CSV extraction.
- **CSV schema:** `handle, shortCode, timestamp, month, type, is_collab, likes, comments, video_views, video_plays, n_hashtags, n_mentions, caption_chars, source_export`. `type` is Image/Sidecar/Video; `is_collab` is the export-derived binary account/owner mismatch indicator, **not** verified evidence of a paid endorsement. `n_mentions` counts textual @-mentions **within the account's own post caption**, not consumer conversations or independent third-party brand mentions.
- **Observed missingness:** existing 30 brands have **459** missing `likes` entries; four candidates have **8**. `comments` is present in every row (including legitimate zero counts). `video_views` is **empty in every row of both files**; do not use it as a feature. `video_plays` is populated for **4,411 of 4,416** portfolio Video posts and **642 of 642** candidate Video posts. Leave unavailable values **NA, not zero**. Do not relabel plays as views or fabricate missing saves, shares, or follower history.
- **Coverage:** 2026-11 is an **incomplete month** in both extracts (snapshot dates above); exclude it from complete-month trend analyses. Known existing-brand zero-post months within 2024-11 to 2026-10 include early unavailable data for Bang & Olufsen, Marshall and Stanley, plus a December 2024 gap for Jo Malone London, May 2025 for Teenage Engineering, and March 2025 for Trudon. Do not interpret missing post history as confirmed no activity without independent coverage evidence. The snapshot/extraction does not guarantee exhaustive historic Instagram coverage.
- **Time validity / leakage:** `likes`, `comments` and `video_plays` are **cumulative counts measured in Nov 2026**, not verified historical point-in-time counts. **Using t−1 posts at a 2025 forecast origin does not fix this.** These variables may support **descriptive** engagement analysis, but should **not** enter E's locked historical prediction ablation unless genuinely historical snapshots/point-in-time evidence become available. Post publication dates and derived monthly post counts are different: they may be considered as historical activity *proxies*, subject to source completeness, unchanged time splits, and E's agreement.
- **Privacy and interpretation:** no raw caption text, @usernames, consumer identities, personal URLs or media links are included. `shortCode` identifies public posts; `source_export` contains source filenames only. Highly skewed engagement counts mean that a simple arithmetic mean may be driven by viral outliers; present counts/coverage and consider medians or transparent `log1p` summaries. The new-brand file is **not** part of the fixed 30-brand training/testing design and should not be pooled into its models.
- **Ownership:** A supplied these files; D completed the separate portfolio `slug × month` post-activity summary, and the index builder reuses D's script for the candidates. Preserve the original `outputs/images/monthly_image_features` and E's core evaluation unchanged. Additional data or a composite Momentum Index are not substitutes for validated out-of-sample forecasting.

Ignore irrelevant Mac archive entries such as `.DS_Store` and `__MACOSX/` when reading the Trends ZIP; re-zipping is optional.

### Known coverage issues and data limitations (check before modelling)

- **Instagram availability (reported from the collection):** Bang & Olufsen and Marshall have posts starting **2025-03**; Stanley starts **2025-01**. Older posts appear unavailable/archived, but archival cause is not independently verified. **Jo Malone London has no posts for 2024-12**. C/D confirmed coverage against the manifest and preserved missing brand-months rather than imputing zero image content; see [the independent review](reviews/C_reviews_D.md).
- **Google Trends level shifts:** Artemide's November 2025 jump was retained. PR #13 checked Artemide, Aesop and Jo Malone London using fresh joint topic/query comparisons. The original topic shifts persist but are not confirmed by the selected queries; the cause is unresolved. See [the level-shift check](outputs/trends/level_shift_check/README.md). Do not silently cap, replace or remove these observations.
- **Google Trends scaling:** Values are 0–100 within each retrieved series over the full five-year window; later peaks influence how earlier months are scaled, so historical backtesting has a **look-ahead-in-the-source** limitation. Use within-brand changes or lagged ratios where appropriate rather than treating raw levels as comparable across brands. The proposed `log(1+value)` growth target is **not exactly scale-invariant**, especially near zero. State this limitation in the report; avoid claiming that the +1 transform fully fixes scaling.
- **Sampling uncertainty:** Google Trends was pulled **once** per series; Google Trends values can vary when a query is rerun because of sampling. No repeat-extraction reliability study was conducted.

## 3. Team responsibilities and remaining work

Workstream ownership stays A–E. Completed means the outputs are committed and available, not that every independent review has been completed. Do not rerun completed work unless a review identifies a material problem.

### A — Data collection, downstream analysis and business synthesis

**Completed:** portfolio/candidate data collection, numeric post metadata, four-candidate CLIP/YOLO/OCR feature handoff, caption analysis, seasonal and Chronos interval supplements, Brand Momentum Index, dashboard, targeted Trends topic/query robustness check, and [buyer-facing business interpretation](outputs/interpretation/business_interpretation.md) (PR #16). E completed the candidate forecast and backtest computation. The interpretation covers the October-origin watchlist for November 2026–January 2027, seasonal/interval/topic-shift cautions, visual and caption profiles, four candidate cases, proposed monthly buyer workflow and limitations. The 14-slide presentation and speaker notes are also delivered (PR #15).

**Current index specification:** [PR #11's frozen protocol](outputs/index/PROTOCOL.md) supersedes the preliminary 28 Nov plan. Components are search YoY growth, E's predicted growth, posting change and keyword-based announcement share. Search YoY replaces the preliminary recent-growth wording; announcement share replaces the planned CLIP visual-change component because the index now examines a separate, interpretable brand-activity proxy. CLIP visual change remains in E's compact semantic-model comparison and CLIP visual themes remain available in the dashboard. This is an explicitly documented post-hoc design, not a modification of E's frozen evaluation or a claim that caption signals improve forecasts.

PCA and equal-weight scaling use only 89 complete training rows from three designated validation-origin forecast months. The full 660-row grid preserves unavailable origins. Test comparison uses all 90 common rows; the index underperforms E's forecast. The four candidates use frozen portfolio transforms without portfolio ranks or colours. Green/amber/red are relative index ranks, not buying signals or absolute growth predictions.

**Review response:** A's P2/P3 owner fixes are merged in PR #21 ([owner response](reviews/A_response_to_C.md)); the independent audit verified the dashboard cautions. Broader interpretation corrections are recorded in [AUDIT_RESOLUTION.md](AUDIT_RESOLUTION.md). **Remaining:** rehearse the approved presentation materials. Keep forecast direction separate from descriptive index scores, and retain source-quality cautions for Aesop, Artemide and Jo Malone London. The analytical work and buyer recommendations are delivered; no further modelling is required. Coordinate the final slide checks, member names on the cover, rehearsal, video recording/submission, and report preparation with the group. The existing Pages site loaded during the audit; verify the deployed version against the approved release before the demo. See [presentation preparation instructions](presentation/README.md).

### B — Google Trends, targets and baseline forecasting

**Completed:** cleaned Worldwide Trends, validity/coverage checks, fixed target and split, persistence and matched/extended-history Ridge, expanded alpha grid, growth-continuation benchmark, pretrained Chronos point forecasts, HK coverage and descriptive momentum shifts.

Handoffs: [Trends README](outputs/trends/README.md), `trends_monthly.csv`, `targets_and_split.csv`, `baseline_predictions.csv`, `baseline_metrics.csv` and the separate supplementary files under `outputs/trends/`. The HK supplement does not replace the primary Worldwide series. The matched-history baseline must remain identical to E's Trends-only reference.

**Review response:** B-01–B-05 documentation findings addressed in PR #22; [resolution record](reviews/B_response_to_D.md). **Remaining:** support the report/presentation. The B-02 Chronos comparison wording is now qualified in the local presentation and script; see AUDIT_RESOLUTION.md. B→C was already completed on 27 Nov; see [the review](reviews/B_reviews_C.md). No new model or collection required.

### C — CLIP/YOLO and independent review coordination

**Completed:** frozen 5,863-image sample, per-image CLIP (512 embedding dimensions plus eight semantic scores), YOLO (81 numerical fields), coverage/QC and reproducible extraction commands. See [CLIP/YOLO notes](outputs/images/clip_yolo_notes.md) and the files under `outputs/images/`.

C also completed the independent D review in [PR #9](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/pull/9): full aggregation verification, source-image hash checks, eight-image independent OCR rerun and post-activity reconstruction.

**Completed reviews:** C→D, C→E and C→A; B independently reviewed C on 27 Nov. D completed the review of B, so C need not repeat it. **Remaining:** support the report/presentation using the approved correction record. Preserve the evidence and scope limitations of the completed reviews.

### D — OCR, monthly integration and post activity

**Completed:** per-image EasyOCR features on C's exact sample, one-to-one integration by image_id, 750 brand-month image-feature rows (735 observed, 15 missing), 607 numerical model features, time/coverage checks and the separate 750-row post-activity table. The scripts accept configurable candidate-brand paths.

Handoffs: [OCR notes](outputs/images/ocr_notes.md), [feature dictionary](outputs/images/feature_dictionary.md), [integration checks](outputs/images/integration_checks.md), [post-activity README](outputs/instagram/README.md). C's formal review is complete.

**Completed review:** D→B (PR #20), including independent Ridge refits and a fresh Chronos point-forecast inference rerun. **Documentation follow-up:** the disclosed CRLF hash convention in D's original records has been independently checked and documented in [the hash convention note](outputs/images/hash_conventions.md). **Remaining:** support report/presentation. B's documentation corrections have been verified in PR #22. No duplicate review is required.

### E — Multimodal prediction, evaluation and forecasts

**Completed:** matched-data image ablation ladder, compact CLIP semantic comparison, purged CV, brand-cluster bootstrap, separate post-activity comparison and B benchmark table; final Trends-only Ridge forecasts and watchlist; 510 unique existing-brand predictions (330 historical, 90 test, 90 future); 112 candidate predictions across six fitted arms plus zero-growth reference.

Handoffs: [Model README](outputs/models/README.md), `model_comparison.csv`, `test_predictions.csv`, `future_forecasts.csv`, `all_predictions.csv`, `new_brand_multimodal_predictions.csv`, `new_brand_multimodal_metrics.csv` and figures under `outputs/models/`. Historical predictions include retrospective rolling fits with a globally fixed alpha; do not label all historical rows as leakage-free OOF.

**Review response:** E-01–03 and the Chronos May Spearman transcription are addressed in PR #23; [resolution record](reviews/E_response_to_C.md). **Remaining:** support the report/presentation, using the corrected scatter figure if needed. Do not change the chosen production model based on the exploratory supplements or candidate test outcomes.

## 4. Shared interfaces and dependencies

**Brand key:** Use **slug** from brands.csv for merges. Instagram folders are named by **instagram_handle**, not slug. Join via brands.csv.

**Image key:** The download manifest has a **file** relative path like handle/shortCode_slide.jpg. Set **image_id = file**, preserve that exact value in every per-image output, and use it to join CLIP, YOLO and OCR without mismatches.

**Time key:** Instagram uses the frozen UTC month convention, not HK local month. Use calendar **month** in YYYY-MM and **origin_month** for the month at which a prediction is made. All forecasts must be made using information available *by* that origin. The target is computed from the following three complete months.

**Handoffs:**
- A → C/D: image ZIP and original image manifest.
- B ↔ E: target formula, shared split, baseline results.
- C → D: frozen image sample by **25 Nov**; completed CLIP/YOLO per-image outputs by **28 Nov**.
- D → E: integrated monthly image features.
- E → A: model evaluation, final watchlist and evidence for business recommendations.

### Fixed forecasting-origin and evaluation protocol (B and E)

**Forecast timing convention:** Each forecast origin month t refers to a prediction made **at the end of month t**, after that month's monthly Google Trends and Instagram data are available. At that point the previous three months (t−2 through t) are known. The target is the change in mean search interest over the **next three complete months**, t+1 through t+3. Do not treat the forecast as having been issued at the start of month t.

Instagram extraction starts in **2024-11**, so the first origin with a nominal three-month visual-history window is **2025-01**. The last fully observed Trends month is **2026-10**, so the last origin with all three *future* monthly target values is **2026-07**.

| Split | Forecast origins | Months | Maximum rows (30 brands) |
| --- | --- | ---: | ---: |
| **Train** | **2025-01 to 2026-02** | **14** | **420** |
| **Purge (unused)** | **2026-03 to 2026-04** | **2** | **60** |
| **Test — locked holdout** | **2026-05 to 2026-07** | **3** | **90** |

There are **19** nominal origin months. The split is **14:3 (82.35% training / 17.65% test of 17 retained months)**, closer to the course's 80/20 requirement than the previous 12:4 split, but **not exactly 80/20**. The two purged months are neither trained nor tested.

**Why purge two origins?** If the first test origin is **T = 2026-05**, a training label must be fully observed by **the end of T**: for any training origin t, require **t+3 ≤ T**. Therefore the latest training origin is **2026-02**, whose future target months are **March–May 2026**. Origins March and April are excluded because their targets would require months after the May forecast date. The first test forecast (end-May) targets **June–August 2026**; its future outcomes never enter training. Freeze the split before any model fitting or inspection of holdout metrics.

The **420/90 row counts are upper bounds** (14 or 3 months × 30 brands). In particular, Bang & Olufsen and Marshall lack early image months, Stanley begins later, and Jo Malone London misses Dec 2024. Once the three-month image-history rule and any other missingness policy are applied, actual complete-case counts can be lower. **B and E must test on the same observed brand–origin rows.** Publish the eligible-row counts and exclusions. Do not retrospectively change the split to improve model scores.

**Two baseline histories:** In the **matched-history comparison**, B's Trends-only model and E's multimodal variants use the same training origins (Jan 2025–Feb 2026) and the same three held-out origin months (May–Jul 2026). B also runs an **extended-history Trends-only baseline** using all earlier eligible Trends records, generally from 2022 onward, but only with training labels observed by the **end of May 2026** and respecting each brand's valid_from. This is a separate benchmark, not a matched-training-data ablation. All versions evaluate on the **identical May–July 2026 test rows**. Hyperparameter fitting/validation must respect chronological availability and must not use test targets.

### Internal hyperparameter validation (B and E; mandatory)

The target uses future Trends months **t+1 through t+3**, so adjacent forecast origins share outcome months. **Do not** use shuffled/random K-fold on this brand-month panel. A plain `TimeSeriesSplit(gap=2)` on the flattened panel is **not sufficient**, because its gap is counted in **rows**, not calendar months.

1. Form folds by **unique calendar `origin_month`**, applying each month's assignment to **all eligible brands**. Use **forward-only expanding-window CV** inside the fixed training-origin period, **2025-01–2026-02**; the outer 2026-03/04 purge and 2026-05–07 holdout must never be used for tuning.
2. For a validation origin **v**, include a training origin **u** only when **u + 3 calendar months ≤ v**. The latest permitted training origin is therefore **v−3**: leave the **two intermediate origin months** out of that fold. All labels in training are then observable by the end of validation month v.
3. **Predefined candidate validation months:** **2025-10**, **2025-12**, **2026-02**, with latest permitted training origin **2025-07**, **2025-09**, **2025-11** respectively. Fit on all eligible earlier origin months and validate across eligible brands in each designated month. B's extended-history baseline may use its longer past training prefix, while preserving these validation dates. If insufficient valid data require an alternative fold calendar, B and E must agree **before inspecting outer test results**, document the change and retain the three-month label-availability rule.
4. Select Ridge/Elastic Net regularisation, PCA components and other hyperparameters using **internal validation results only** (e.g., mean monthly-fold MAE). **Refit imputers, scalers, PCA, feature selection and regression from scratch inside each fold's training rows**; apply only `transform/predict` to validation rows. Report folds, row counts by fold, missingness, candidate grid and chosen settings in B/E workstream README files.
5. After tuning, refit with all eligible **fixed outer training origins through 2026-02**, then evaluate **once** on the **2026-05–07** holdout. Never choose/tune the reported winner from held-out performance; any post-hoc comparison must be labelled exploratory.

The condition addresses **forecast-time data availability**, not simply autocorrelation. Two correctly ordered, purged samples can still be statistically dependent; that does not itself invalidate the evaluation.

### Fixed feature-extraction contract (C, D and E)

**Follow this contract directly rather than letting separate agents design incompatible features.** The three pretrained models are feature extractors, not competing forecasting models. C runs CLIP + YOLO; D runs OCR and integrates their results; E performs prediction and evaluation. Internal testing is not a separate team deliverable.

1. **Shared post-level sample (C; due 25 Nov).** From successfully downloaded files in the original manifest, group by **slug × UTC month × shortCode**. Choose the **first available image** for each post (the smallest numeric slide index), then randomly select **up to 10 distinct posts per brand-month** without replacement using seed **42** and a documented deterministic sort. A post is never counted twice within a brand-month. Freeze outputs/images/sample_manifest.csv with: **image_id, file, handle, slug, shortCode, slide, timestamp, month**. Define **image_id = file** (exact original relative path); verify uniqueness. C and D must run on **exactly these same image_ids**. Do not silently drop missing months or corrupt images.

2. **Shared model settings.** Use pretrained inference (evaluation mode), without fine-tuning. Record the model checkpoint, versions, preprocessing, confidence threshold and number of valid images; apply the same settings across all brands for each model. Recommended defaults unless members agree and document a change before processing: **CLIP ViT-B/32**, **YOLO11n pretrained on COCO**, **EasyOCR English**.

3. **CLIP per-image output (C).** One row per image_id with the full original visual embedding in **clip_000, clip_001, ...** plus **eight predefined business-readable similarity fields** (broad enough for all 30 product categories):
   - `clip_sem_product_closeup` — a close-up product photo on a simple background
   - `clip_sem_styled_interior` — a styled interior or home-lifestyle photo
   - `clip_sem_person_using` — a person wearing, holding or using a product
   - `clip_sem_outdoor_travel` — an outdoor or travel lifestyle photo
   - `clip_sem_gift_packaging` — wrapped gifts or festive product packaging
   - `clip_sem_text_graphic` — typographic or promotional graphic
   - `clip_sem_material_detail` — material or craftsmanship close-up
   - `clip_sem_product_group` — a curated display of several products

   Use one consistent text-photo prompt template across concepts and record **exact English prompt strings** before model evaluation. Encode text with the **same CLIP checkpoint** that produced the image features; cosine similarity equals the dot product of **L2-normalised image and text embeddings**, **not** a probability. If the saved image features are in the matching CLIP joint embedding space, **reuse them without another image inference pass**. Store these fields in the same `clip_features.parquet` / CSV keyed by `image_id`. State embedding dimension, checkpoint, preprocessing, any scoring failure and the fixed prompts in `clip_yolo_notes.md`. Original embeddings remain available for E's full-feature model; **PCA is fitted only inside E's training folds**, never on all images.

4. **YOLO per-image output (C).** One row per image_id, including **yolo_n_detections** and detection counts for every COCO class as **yolo_<class>_count**, with snake_case class names and a consistent model-wide confidence threshold (default **0.25**). Classes with no detections are zero, not omitted columns. Generic COCO classes cannot distinguish every luxury product or brand.

5. **OCR per-image output (D).** One row per image_id, including **ocr_has_text** (0/1), **ocr_n_regions**, **ocr_n_chars**, **ocr_has_brand_mention** (0/1). For brand mentions use case-insensitive matching to brand_name in brands.csv after normalising punctuation/whitespace; document limitations. Store numerical summaries rather than full transcriptions in the feature table.

6. **D's monthly aggregation.** Start from the frozen sample manifest and left-join one-to-one by image_id to CLIP, YOLO and OCR results. Check duplicates and coverage; do **not** turn a failed image/model result into a zero count. Aggregate **one row per slug × month**, retaining **n_images**, availability/missingness indicators and the **mean of each numeric CLIP dimension, eight `clip_sem_*` scores, YOLO count and OCR feature over valid images**. Export outputs/images/monthly_image_features.parquet (or CSV) and a feature dictionary. These values describe the sampled images, not all Instagram content.

7. **E's forecasting input.** At origin month **t**, use image features from **t and earlier only**; never use t+1 or later. Use image summaries over **t−2 to t** as the default three-month history, with explicit handling for missing brand-months. During tuning, fit imputation, scaling, PCA, feature selection and regressions **within each CV training fold only**; for final evaluation, fit on the fixed outer train rows and apply without refitting to locked test. Use B's exact target and evaluation rows.

8. **Within-brand visual change (E; secondary compact model).** At each brand/origin **t**, compute `clip_visual_change = 1 − cosine_similarity` between the **monthly mean CLIP vector at t** and the **mean of available monthly CLIP vectors at t−2 and t−1**. L2-normalise both comparison vectors for this cosine calculation; use raw CLIP feature dimensions (not full-series PCA). Require a valid current month and at least one valid prior month; otherwise set this feature **missing**, not zero, and impute only inside the relevant training fold if necessary. This is a lagged **visual-composition change proxy**, not proof of a new product launch or causal sales/search impact. Avoid silently dropping matched test brand–origin rows. Pair it with the fixed eight `clip_sem_*` feature summaries and the same Trends predictors for the single compact secondary comparison.

**Delivery dependencies:** C publishes the frozen sample by **25 Nov**, both complete per-image CLIP/YOLO tables by **28 Nov**, and documentation by **29 Nov**. D runs OCR as soon as the sample is frozen, then integrates C's completed files and delivers the monthly features to E by **29 Nov**. If an embeddings file is too large for GitHub, share it via the group Drive and document the exact Drive location and schema in the repo. Any changes to this contract must be agreed by affected members before downstream work begins.

**Cross-brand Trends caution:** Each Google Trends series may be scaled to 0–100 independently; 19 brands use Topics and 11 use search queries. Raw values are **not comparable absolute search volumes across brands**. Analyse within-brand changes, document the limitations of cross-brand ranking, and do not equate predicted search attention with sales.

## 5. Timeline

| Date (2026) | Checkpoint | Status |
| --- | --- | --- |
| 25–29 Nov | Data, fixed split, image sample, feature handoffs and B/C/D deliverables | Completed |
| 29 Nov | E model comparison and candidate forecasts merged | Completed |
| 30 Nov | C→D review, caption analysis, index, dashboard and supplementary checks merged | Completed |
| 30 Nov | Buyer-facing business interpretation and 14-slide presentation with speaker notes/PDF merged (PRs #15–16) | Approved for release; rendering checked |
| 27 Nov | B→C independent review | Completed (original report, commit fb186f2) |
| 2 Dec | C→E, C→A and D→B review reports merged (PRs #18–20) | Prior owner responses completed; later audit corrections approved |
| **5 Dec** | Review audit corrections and corresponding presentation/dashboard updates | Owner approved; release checks required |
| **6 Dec** | Final slide/figure checks, cover names, rehearsal, dashboard-demo check and video ready for group review | Local rendering checked; names, rehearsal and recording pending |
| **7 Dec** | Presentation video submission | Pending |
| **11 Dec** | Selected-group live presentation (10-minute presentation + 5-minute Q&A) | As applicable |
| **18 Dec** | Final IEEE report (maximum 4 A4 pages) | Pending |

The revised review checkpoints are internal coordination deadlines, not new lecturer requirements. The live presentation duration is not a confirmed video-duration requirement. As a practical target, prepare a roughly 9–10 minute recording using the same presentation materials, unless the lecturer supplies a different video limit. All members retain responsibility for their own evidence, review resolutions and group deliverables.

## 6. Coding-agent workflow for final verification

Read README.md, AGENTS.md and the relevant workstream report. All analysis is frozen unless a material issue is found. Use a fresh AI session (preferably a different model from the original implementation session) to review the assigned workstream, not to implement it again.

Suggested instruction:

~~~text
Read README.md and AGENTS.md. I am Member [A/B/C/D/E]. My current task is the assigned independent review or final presentation/report contribution, not a new modelling experiment.

Inspect the actual committed inputs, scripts and outputs; identify the exact commit reviewed. Independently reproduce relevant numerical checks, inspect time availability, joins, model/feature definitions, missingness, claims and limitations. Use small independent inference checks where feasible. Do not alter the frozen dataset, target, split, feature extraction, model results or index protocol unless a material issue is identified and agreed with its owner. Record actual findings, commands, evidence, limitations and any requested fixes. Save the assigned review under reviews/ using Section 7's filenames, and submit via a pull request. Do not fabricate results or sign off unseen work.
~~~

Each member remains responsible for their own code and claims. Keep reproducibility evidence and accurate AI-use descriptions; session transcripts and conversation links are not required final-project submissions under the owner's clarification.

## 7. Common quality requirements

- Keep reproducible scripts/notebooks, package requirements and exact model checkpoints.
- Preserve raw inputs. Do not manually edit results to make metrics look better.
- Split chronologically **before** fitting preprocessing, feature selection, normalisation, PCA or predictive models. During B/E tuning, enforce the **purged month-grouped expanding-window CV** specified in Section 4; random brand-month K-fold is not allowed.
- Fix a random seed where applicable and report sample counts by brand/month.
- Do not train on target values **unavailable at the validation/test forecast time**; enforce the three-month target-label availability rule and origin-month purges. Train/test fairness matters more than fitting a convenient number of rows.
- If image features fail to improve the baseline, **report that result honestly** and investigate errors.
- Independently verify a sample of image-model outputs and regenerate numerical tables from code. Follow the formal cross-review assignments below.
- Work on a separate branch and open a pull request, so other members can review the changes.
- Do not commit copyrighted raw Instagram images, personal data, tokens, passwords or oversized files. Keep large datasets in the group-shared Drive.
- Keep verification notes and accurate descriptions of AI assistance. AI session transcripts and conversation links are not required submissions for this final project.

### Mandatory independent cross-checks

The lecturer requires verification of coding-agent output. **Do not use the original implementation chat as the review.** Use a fresh session, ideally a different LLM, independently inspect committed code, methods, actual outputs and selected numerical results, and document evidence and limits. Reviewers flag issues; the original owner resolves them. Prior PR checks do not automatically replace a formal independent review.

**Actual allocation and status (updated 3 Dec):** B reviewed C; C reviewed D, E and A; D reviewed B instead of the previously scheduled C→B. All five independent review records are committed. Numerical/structural checks passed within their stated scope; the current correction status is in AUDIT_RESOLUTION.md. D's B review reused a session previously used for D's OCR work, without B's implementation conversation; do not describe every historical review as a fresh-session review. These records do not establish unrestricted inference sign-off.

| Reviewer | Workstream | Evidence file | Status |
| --- | --- | --- | --- |
| B | C — frozen sample, CLIP/YOLO and coverage | [B_reviews_C.md](reviews/B_reviews_C.md) | Completed 27 Nov; committed-file checks pass, raw-image/inference limitations |
| C | D — OCR, monthly integration and activity | [C_reviews_D.md](reviews/C_reviews_D.md) | Completed (PR #9); hash convention follow-up resolved ([note](outputs/images/hash_conventions.md)) |
| D | B — Trends, target/split, baselines, Chronos, HK and descriptive shifts | [D_reviews_B.md](reviews/D_reviews_B.md) | Completed (PR #20); B's B-01–B-05 documentation actions resolved (PR #22); presentation wording corrected and approved |
| C | E — preprocessing/CV, test metrics, bootstrap, forecasts and candidate evaluation | [C_reviews_E.md](reviews/C_reviews_E.md) | Completed (PR #18); E-01–03 resolved in PR #23 |
| C | A — candidate handoffs, caption audit, index, supplements, dashboard and interpretation | [C_reviews_A.md](reviews/C_reviews_A.md) | Completed (PR #19); P2/P3 response merged (PR #21), cautions verified in audit; broader wording corrected and approved |

See [reviews/README.md](reviews/README.md) for the consolidated evidence index. The B→C report and independent script were originally committed under outputs/ on 27 Nov and are now stored under reviews/ with the historical review date and findings retained. No duplicate C→B review is required. Authors should address the listed findings and document resolutions; verify changes without rerunning frozen analyses unnecessarily. Report unavailable raw inputs, inference limitations and any remaining issues explicitly.

## 8. Final deliverables

**Completed analytical and presentation package:** dataset/provenance; matched and extended Trends baselines; pretrained Chronos benchmark; shared-test multimodal ablation; MAE/rank and uncertainty evaluation; visual/caption findings; forecast watchlist; candidate-brand evaluation; descriptive index; static dashboard and source code; [business recommendations](outputs/interpretation/business_interpretation.md); and the [14-slide deck, PDF and speaker notes](presentation/README.md).

**Remaining group submission:** fill member names when requested, rehearse, record/submit the presentation video and complete the final IEEE report (maximum 4 A4 pages). Session transcripts and conversation links are not required submissions. The report must include Introduction, Data Processing, Data Analytics and Algorithms, Experimental Results, Business Value and Conclusion. The master presentation sources are under `presentation/`; rebuild the combined HTML and PDF together after edits. Verify the dashboard link/demo before recording. Use the existing figures and tables. Prioritise the frozen core evaluation; report the additional experiments as supplementary or post-hoc where appropriate. Do not claim that the PCA index predicts demand, that a sampling interval is calibrated, or that topic/query discrepancies establish real sales changes.

The video is due 7 Dec; the recorded video's exact duration and format are not established in this README. The live presentation on 11 Dec is 10 minutes plus 5 minutes of Q&A for selected groups. The final report is due 18 Dec.
