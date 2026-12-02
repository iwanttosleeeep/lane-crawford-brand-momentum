# D → B independent review

**Reviewed commit:** `36e150e488ff81bf7860b31876404e1ebfef33bb` (main after PR #19; branch `review/D-reviews-B`).
B's reviewed files are unchanged since PR #4 (`4e30cc6`, 28 Nov). **Date:** 2 December 2026.
**Reviewer:** Member D, using Claude (Opus 5.5) in Claude Code. The session had previously been used for D's own OCR/integration work. It was **never given B's implementation conversation, prompts or intermediate files**, and every check below was written from scratch against committed inputs. B's implementation model is not recorded, so a different-LLM review cannot be established. This is an AI-assisted review, not human annotation.

**Assignment:** README Section 7 lists this review as C → B. It was carried out by D at the group's request, so C is not re-reviewing B. The Section 7 table should be updated to point to this file (see "Other observations").

**Disposition:** **Pass — no material issue.**
- Every frozen B number checked was reproduced independently from the raw `Google Trends.zip`, to within floating-point rounding: Trends cleaning, the target, the locked split, both Ridge baselines with their purged CV, persistence, the expanded alpha grid, growth continuation, the CUSUM notes and the HK supplement.
- A fresh rerun of zero-shot Chronos matched B's committed predictions (see section 4).
- No leakage was found.
- Three **P3** documentation/interpretation items and two **P4** minor items are requested below. None requires a rerun, and none changes a frozen file, the split, a target or a reported metric.

## Findings and requested owner actions

### B-01 — P3: the first month, 2021-11, is a partial (two-week) mean but is not flagged

Monthly values are means of integer weekly Trends values. Multiplying each monthly value by the smallest n that makes it an integer recovers how many weeks were averaged. This works for every one of the 1,830 brand-month cells:

| Month(s) | Weekly observations averaged |
| --- | --- |
| 2021-12 … 2026-10 | 4 or 5 in every month (39 months with 4, 20 with 5) |
| **2021-11** | **2 for every brand**: the five-year window starts mid-November 2021 |
| 2026-11 | 2 or 3, varying by brand (series were extracted on different days); already flagged |

B flags 2026-11 as incomplete but treats 2021-11 as a full month. The effect is small:
- 2021-11 is never inside a target window.
- It enters the frozen models only as the t−5 value in `roll6` for the 29 extended-history training rows at origin 2022-04.
- It is also the first point of each Chronos context and the first CUSUM step.
- Dropping those 29 training rows and re-running B's CV changes the extended-history test MAE from 0.18930 to 0.19093 (alpha re-selected 1 → 10). The matched-history results, all test targets and the split are unaffected.

**Requested action, B:** record in `trends_step1_report.md` (or `outputs/trends/README.md`) that 2021-11 averages only two weekly observations and is retained unflagged. No rerun is requested.

### B-02 — P3: baseline comparisons are reported as point estimates only

`outputs/trends/README.md` and `pretrained_ts_report.md` rank models on 90 test rows from 30 brands without uncertainty. I used a paired brand-cluster bootstrap: 10,000 resamples of brands, each brand carrying all three test origins, seed 6207, differences against B's matched Ridge.

| Comparison (MAE difference vs matched Ridge 0.2039) | Point | 95% interval | Brands better than matched |
| --- | ---: | --- | ---: |
| Extended-history Ridge | −0.0146 | [−0.0285, −0.0013] | 19 / 30 |
| Chronos-t5-small (zero-shot) | −0.0119 | [−0.0665, +0.0473] | 18 / 30 |
| Persistence (zero growth) | +0.0257 | [−0.0158, +0.0675] | 16 / 30 |

What these intervals mean:
- The extended-history improvement is supported on this test set.
- There is **no clear evidence** that Chronos differs from matched Ridge.
- There is **no clear evidence** that matched Ridge beats predicting zero growth on MAE.

The third point is useful context for E's main result. The image ablation is measured against a Trends-only reference whose own advantage over zero growth is not established here, and this is one locked split with 30 brands.

**Requested action, B:** add these intervals to the Trends README, or an equivalent statement, and describe Chronos vs Ridge and Ridge vs persistence as "no clear evidence of a difference" rather than as a ranking. Retain the point estimates.

**Downstream wording:** the presentation results speaker note says the best forecasts come from "Ridge with the full history, and Chronos with no training at all". That holds for the point estimates, but only the extended-history improvement over matched Ridge has an interval excluding zero. The presentation owner should qualify the Chronos part.

### B-03 — P3: two superseded B reports still state outdated provenance without a notice

Two files describe the situation before the 28 Nov restoration of the Worldwide collection scripts and the completed HK collection:
- `momentum_shift_notes.md` (Caveats, last bullet) still says HK data were unavailable and that the analysis "uses the existing provenance-unverified series".
- `hk_coverage_report.md` §1 says the geo of the existing exports "must not be assumed to be Worldwide".

The current position is that the frozen series are documented as Worldwide (`geo=""`, `src/trends/README.md`) and HK is complete (1,800 rows). `outputs/trends/README.md` explains that the HK report is historical, but the two files carry no notice themselves, so a reader who opens them directly gets the old position.

**Requested action, B:** add a one-line "superseded on 28 Nov; see `src/trends/README.md` and `hk_collection/README.md`" banner at the top of both files. Do not change their historical content.

### B-04 — P4: recorded input hashes depend on Windows line endings; run commands use a local path

`pretrained_ts_report.md` records SHA-256 values for `trends_monthly.csv`, `targets_and_split.csv` and `trends_monthly_flags.csv`. All three equal the hash of a **CRLF working copy** created by `core.autocrlf=true`. None equals the committed LF file, so on macOS or Linux the recorded hashes will not reproduce. Committed-content hashes are listed in `D_reviews_B_checks.json`.

The README and report run blocks also begin with `cd D:\lane-crawford-brand-momentum`.

**Requested action, B:** state the line-ending convention next to the hashes, or record the committed-content hashes, and write "from the repository root" in place of the local drive path.

### B-05 — P4: the Artemide peer comparison understates Louis Poulsen's earlier surge

`trends_step1_report.md` says Flos and Louis Poulsen "change only modestly".
- This is true for the 2025-10 → 2025-11 step: Louis Poulsen went from 49.0 to 52.0.
- But in the same table Louis Poulsen rose from 7.4 to 49.0 between 2025-08 and 2025-10, and B's own CUSUM flags it in 2025-09.

The conclusion that no lighting peer shows a comparable 2025-11 jump stands.

**Requested action, B (optional):** say "no comparable jump in 2025-11" and mention Louis Poulsen's earlier August–October rise.

## Scope and reproducible commands

**Read:** `README.md`, `AGENTS.md`, `outputs/trends/README.md`, `src/trends/README.md`, all B reports under `outputs/trends/` (Step 1, Step 2, pretrained, expanded alpha, extension, momentum, HK coverage) and `hk_collection/README.md`.

**Scripts inspected:** `clean_trends.py`, `build_targets_split.py`, `baseline_trends.py`, `ridge_expanded_alpha.py`, `growth_continuation_baseline.py`, `pretrained_ts_baseline.py`, `momentum_shift_notes.py`, `audit_hk_trends.py`, plus the aggregation step of `fetch_hk_trends_resumable.py`.

**Context only:** E's committed outputs were read to confirm that E's Trends-only arm reuses B's baseline. The Chronos quantile/interval supplement and the topic/query level-shift check are A's supplements, already reviewed in `C_reviews_A.md`, and were not re-reviewed.

Run from the repository root:

```powershell
python reviews/check_B.py
pip install chronos-forecasting==2.3.2
python reviews/check_B_chronos.py
```

`check_B.py` imports no `src/trends` code. It rebuilds the monthly table, targets, split, the eight features, the purged CV, both Ridge fits, all baselines, the CUSUM rule and the HK monthly means from raw inputs, then compares them with B's files. It wrote `D_reviews_B_checks.json` (21 assertions, 0 failed).

Environment: Python 3.10.11, pandas 2.2.3, NumPy 2.1.3, SciPy 1.15.3, scikit-learn 1.6.1. B used Python 3.11; its exact scikit-learn version is not recorded.

## 1. Trends provenance and cleaning

- `Google Trends.zip` holds 30 brand CSVs (`date,value,valid_from`) matching `brands.csv` `trends_file`, plus macOS junk that is correctly ignored.
- Every series spans 2021-11 … 2026-11 (61 months), and `valid_from` equals `brands.csv` for all 30 brands.
- `trends_monthly.csv` (1,827 rows) equals the ZIP values exactly once Nothing's three pre-validity months (2021-11 … 2022-01) are removed.
- 2026-11 is flagged incomplete for all 30 brands. No duplicates, gaps or non-numeric values.
- The provenance documentation (pytrends 4.9.2, `geo=""`, `today 5-y`, monthly averaging during fetching) is internally consistent with the data: weekly-integer arithmetic and complete 4/5-week months (B-01).
- The original 2026 extraction could not be re-queried, and Google Trends sampling means a rerun would not reproduce exact values; the README already discloses this. The level-shift check (A) re-fetched three topic series separately.

## 2. Target and locked split

- All **570** targets were recomputed from the raw ZIP as `log1p(mean t+1..t+3) − log1p(mean t−2..t)`, means taken before `log1p`. Maximum absolute difference 5.0e-11.
- Split by `origin_month` only: **420 train (2025-01 … 2026-02) / 60 purge (2026-03 … 04) / 90 test (2026-05 … 07)**. No exclusions.
- The latest month used by any training label is **2026-05**, so every training label is observable by the first test forecast at the end of May 2026.
- The latest test label month is 2026-10, so no label uses the incomplete 2026-11.
- This matches README Section 4 exactly.

## 3. Ridge baselines and purged CV

I rebuilt all eight predictors from past months only (`lag_0..2`, `roll3`, `roll6` and `growth_1..3`, with log1p differences).

**Panels:**
- Matched training panel: **420** rows.
- Extended panel: **1,407** rows, made of 987 prefix rows (origins 2022-04 … 2024-12) plus the 420 matched rows.
- Nothing starts at 2022-07, which respects `valid_from` + 5 months of history.
- Test: **90** rows.

**Leakage checks:**
- The CV uses calendar-month folds at validation origins 2025-10 / 2025-12 / 2026-02, training only on origins u with u + 3 ≤ v. This gives 210 / 270 / 330 matched training rows and 30 validation rows each.
- The median imputer, standard scaler and Ridge are refit inside every fold.
- There is no shuffled K-fold, no row-wise `TimeSeriesSplit`, and no use of purge or test rows in tuning.

**Reproduced results:**

| Check | Reproduced | Max abs difference vs B |
| --- | --- | --- |
| Matched CV table (5 alphas × 3 folds + mean) | alpha **100** chosen; mean val MAE 0.249619 | 2.0e-7 (README rounding) |
| Extended CV table | alpha **1** chosen; mean val MAE 0.238547 | 4.3e-7 (README rounding) |
| Matched Ridge test predictions (90) | MAE **0.2039143948**; Spearman 0.2182 / 0.5275 / 0.5737 | 4.8e-11 |
| Extended Ridge test predictions (90) | MAE **0.1892969159**; Spearman 0.2934 / 0.5444 / 0.6165 | 4.9e-11 |
| Expanded grid (adds 1,000 and 10,000) | alpha 100 still selected (mean 0.24962 vs 0.25318 / 0.26992) | — |
| Persistence (y = 0) | MAE **0.2295895371**; Spearman undefined (constant) | 0 |
| Growth continuation (training-free) | MAE **0.4042649191**; Spearman −0.528 / −0.662 / −0.147 | 4.9e-11 |
| E's `trends_only` test predictions vs B's matched Ridge | identical, as README Section 3 requires | 1.0e-11 |

**Extended-history design:**
- The extended baseline keeps the same validation dates and test rows, and its training labels end at 2026-05.
- Choosing a different alpha (1) from matched (100) is legitimate: each was selected on its own internal CV.
- README Section 4 describes it correctly as a separate benchmark, not a matched-data ablation.

## 4. Zero-shot Chronos benchmark

Static checks:
- `pretrained_ts_predictions.csv` covers the same **90** rows.
- Its `y_true` equals the locked targets (max difference 5.0e-11).
- MAE **0.191987**; monthly Spearman 0.1746 / 0.4189 / 0.6156.
- Back-transforming every `y_pred` gives an implied future three-month mean between 6.0 and 100.0, consistent with the predeclared clip to [0, 100].
- Contexts contain only months ≤ t of the brand's own series, and the target conversion uses means before `log1p`.

Independent inference rerun (`check_B_chronos.py`):
- Model: `amazon/chronos-t5-small`, revision `a971ba2…`, greedy decoding (`num_samples=1, top_k=1`).
- Environment: CPU, torch 2.14.0+cpu, transformers 5.20.2, chronos-forecasting 2.3.2. B used torch 2.14.1.
- Contexts were rebuilt independently, both batched (as B did) and one series at a time.
- Results are in `D_reviews_B_chronos_checks.json`:
  - All **90 / 90** predictions agree with B's within 1e-4. Maximum absolute difference is 2.4e-7 batched and 3.1e-7 one by one.
  - MAE **0.1919871** (B 0.1919871). Monthly Spearman is identical: 0.1746 / 0.4189 / 0.6156.
  - The raw unclipped range [5.9986, 125.85] and the context lengths 52–57 match B's report.
- The zero-shot benchmark is therefore reproduced by fresh inference, not only by reading saved files.

## 5. Descriptive momentum (CUSUM) notes

- Re-implemented the documented rule from the report text: z = Δlog1p / 0.25, drift 0.5, threshold 5, reset and 3-month cooldown, on the same series excluding 2026-11.
- It reproduces **all 24 detections in 11 brands**, with identical months and directions for every brand.
- The report already frames them as retrospective, descriptive and non-causal. See B-03 for the stale caveat and B-05 for Louis Poulsen.

## 6. HK supplement

The HK data are A's collection, and B's earlier audit is superseded, but both were checked offline as part of B's Trends scope:
- **Shape:** `hk_trends_monthly.csv` has **1,800** unique `(slug, month)` rows, 2021-11 … 2026-10, all with `geo=HK`, and all values in [0, 100].
- **Integrity:** the committed-content SHA-256 equals the documented `7fd119ee…`. All 30 raw/monthly checkpoint pairs match their metadata hashes.
- **Monthly means:** rebuilding each brand's means from the raw weekly checkpoint (weeks assigned by start date, window 2021-11 … 2026-10) reproduces both the per-brand monthly file and the combined CSV exactly.
- **Search terms:** 29 brands use the `brands.csv` term and source unchanged. Baccarat explicitly records topic `/g/1ymztwqsw`.
- **Zeros:** **1,084 / 1,800 (60.22%)**; **15** brands have at least 54 zero months; 1,081 zeros remain after removing Nothing's three pre-validity rows. All match the README.

## Other observations (outside B's ownership)

- **E:** `outputs/models/README.md` reports Chronos May-2026 Spearman as 0.176. B's file, E's own `model_comparison_with_benchmarks.csv` and this review all give 0.1746 (0.175). This is a transcription difference only.
- **Group:** README Section 7 still assigns B's review to C (`reviews/C_reviews_B.md`, pending). It should record that D completed it in this file.
- **D's own outputs (disclosed by the reviewer):** the same CRLF effect applies to two input hashes D recorded on a Windows working copy: `brands.csv` in `ocr_run.json`, and `sample_coverage.csv` and `brands.csv` in `integration_checks.md`. `sample_manifest.csv` is pinned to LF by `.gitattributes` and is unaffected. No value is affected; D will add the same convention note.

## Limits

- No new Google Trends extraction was made. Provenance before the ZIP (pytrends requests, topic resolution) was inspected from code and documentation only. The single-extraction sampling uncertainty and the full-window 0–100 scaling look-ahead remain the source limitations B already states.
- The bootstrap in B-02 is the reviewer's own uncertainty summary for one locked split with 30 brands. It is not a new model comparison, and no model was chosen with it.
- The Chronos rerun used a different torch patch version and processor from B, so tiny numerical differences in greedy decoding would not by themselves indicate an error.
- Chronos quantile intervals, the topic/query level-shift check, the index, the dashboard and the business interpretation are outside this review.

## Owner resolution record

| Item | Owner | Status |
| --- | --- | --- |
| B-01 partial 2021-11 note | B | Open |
| B-02 uncertainty wording (+ presentation note qualification) | B (+ presentation owner) | Open |
| B-03 superseded banners | B | Open |
| B-04 hash convention / run path | B | Open |
| B-05 Louis Poulsen wording (optional) | B | Open |
