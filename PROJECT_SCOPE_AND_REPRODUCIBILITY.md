# Project scope, collection practices and reproduction limits

Updated 3 December 2026. This note documents the existing study and the project owner's clarification. It changes no data, model, target, evaluation protocol or numerical output.

## Accepted scope and rationale

Worldwide data and purposive brand selection are acceptable for this project under the owner's clarification. The study retains Jellycat and Stanley and 28 other existing Lane Crawford Home & Lifestyle brands. The recorded procedure ranked 407 brands by Wikipedia pageviews, screened retailer availability and usable official Instagram/Google Trends coverage, and capped categories at four brands. Restricted alcohol/Riedel accounts were excluded. This gives coverage and category breadth for a feasible 30-brand portfolio study. It is not random sampling, and results do not estimate performance across the full retailer catalogue.

The main search target uses Worldwide Trends and Instagram content from global official accounts. Worldwide series support the common 30-brand historical comparison. The separate HK collection is sparse: 1,084 of 1,800 recorded months are zero, and 15 brands have at least 54 zero months. A low-volume zero does not prove absent interest. Worldwide/HK correlations for seven illustrated brands range from 0.39 to 0.92 (Pearson), but no documented threshold establishes that exactly seven brands are eligible. Those descriptive correlations are not a transfer-performance test. No HK sales, audience location or local forecast validity is established.

## What the collection evidence establishes

- The original Apify actor inputs and `src/collection/APIFY_RUNS.md` identify the probe, depth test and final batches. Portfolio image data use runs 2–4. Their 12,167 returned items comprise 12,164 valid posts and three restricted-page error items.
- Collection was reported as logged-out access to official brand accounts. The team reported TA acceptance of official-account scope. That statement is not evidence of platform permission, a legal assessment or an independent compliance certification.
- `download_images.py` reads exported JSON, samples Image/Sidecar posts, downloads/resizes images and writes a manifest. The ledger records 22,850 saved images. The image ZIP/manifest is privately shared through the group Drive, not committed to GitHub. The caption handoff reports deletion of its raw Apify exports after processing (`data/instagram/caption_news/README.md`). That is a reported practice, not an independent certification of deletion of every historical copy or of Drive access controls.
- Committed post-level handoffs contain identifiers, timestamps and numeric summaries. Caption outputs contain identifiers, labels and model scores. Raw caption text, media URLs and raw Apify exports are excluded from the intended repository handoff. Public post codes/official handles remain identifiers; “numeric handoff” does not mean fully anonymous data.
- Caption scripts clean text in memory, use pretrained models locally in the documented Colab workflow and write labels/scores rather than captions. Supplied audit files identify LLM reviewers. The repository does not establish every external review-provider processing/retention arrangement. Do not invent a permission record or assert that no raw text ever existed in a source export or private review session.
- Raw OCR text/regions are cached locally under a git-ignored path; published OCR tables are numerical summaries. Keep credentials, raw exports, private media and caches outside public Git.

These are evidence-bounded descriptions of practices. No new permission, retention policy, access-control attestation or deletion certificate is claimed. Existing private records may provide further evidence, but are not fabricated here.

## Interpretation and timing

The target is `log1p(mean next-three-month Trends) - log1p(mean last-three-month Trends)`. Thus `exp(y)` is a ratio of **one plus window means**, not exactly the percentage change in raw Trends, and never sales growth. The forecast at end-May may use training labels ending in May; its first outcomes are June–August. The two purged origin months prevent unavailable labels entering training. All learned preprocessing is fitted within training folds.

The Worldwide analysis window has 60 monthly slots through October 2026, with 57 valid months for Nothing. Its initial November 2021 value averages only two weekly observations; it remains unflagged in the frozen data and never enters a target window. Incomplete November 2026 is excluded. See `outputs/trends/trends_step1_report.md` for the precise historical uses of that first value.

Source data were collected retrospectively. Full-window Trends normalization can reflect later peaks, and log1p is not scale-invariant near zero. Surviving posts and November cumulative engagement are not historical snapshots. Instagram month assignment uses UTC. These source limitations persist despite correct downstream chronological splits.

The continuation predictor and target share a three-month level with opposite signs: with block log-levels A, B, C they are B−A and C−B. Even independent equal-variance levels imply Pearson correlation −0.5. This illustration is not a fitted null or a Spearman significance test; it explains why the observed negative correlation does not establish an exploitable peak or procurement policy. The exploratory PCA also includes a negative forecast loading. Preserve its negative result rather than tuning or inverting it on the holdout.

## Reproduction map and boundaries

| Stage | Authoritative existing files | Boundary |
| --- | --- | --- |
| Collection | `src/collection/README.md`, `APIFY_RUNS.md`, actor inputs, `src/trends/README.md` | Original catalogue/brand-selection scripts not restored; private original media/exports needed for full collection reproduction. |
| CLIP/YOLO | `outputs/images/feature_run.json`, `clip_yolo_notes.md`, `src/images/requirements-features.txt`, frozen sample manifest | Run metadata records checkpoint/settings/versions; private images and model weights needed for inference. |
| OCR/integration | `outputs/images/ocr_run.json`, `ocr_notes.md`, `integration_checks.json`, `hash_conventions.md` | Raw OCR caches/private images are absent; historical CRLF input hashes differ from committed LF bytes without changing CSV values. |
| Caption models | `data/instagram/caption_topics/caption_topics_run.json`, `caption_news/caption_news_run.json`, `caption_audit_metrics.md` | Topic model name is recorded without a pinned revision; do not invent the missing historical revision. Qwen run metadata records its commit. LLM-reference agreement is not human ground truth. |
| Forecasting | `outputs/models/protocol.json`, `cv_grid.csv`, `forecast_meta.json`, `outputs/trends/pretrained_ts_report.md` | Frozen selected specifications and split are retained. Chronos uses its recorded environment; no new inference is part of this correction. |
| Sampling intervals | `outputs/trends/chronos_quantiles/metadata.json`, `requirements_runtime.txt`, `sample_paths.npz` | Nominal 80% intervals cover 49% on test; widths are exploratory Chronos warnings, not calibrated Ridge intervals. |
| Index | `outputs/index/PROTOCOL.md`, `metadata.json`, `pca_loadings.csv` | Frozen post-hoc protocol; 89 training rows; historical input digests must remain interpretable. |
| Presentation/dashboard | `presentation/slides/`, `deck.css`, `tools/`, `docs/dashboard/index.html` | Presentation-only rebuilding reads saved outputs. Dates are fixed at October 2026; no automated monthly collection/model service exists. |

`src/trends/audit_hk_trends.py` and `momentum_shift_notes.py` preserve historical report-generating text about earlier blocked HK access. Their historical outputs are superseded by `outputs/trends/hk_collection/README.md` and `src/trends/README.md`. Do not rerun those scripts to regenerate current status text over the corrected documentation. Other analysis scripts can write outputs on import; the correction task does not import or run them.

Recorded environment anchors include CLIP/YOLO CPU torch 2.8.0+cpu, transformers 4.57.1 and ultralytics 8.3.230; OCR Python 3.10.11 and EasyOCR 1.7.2; Chronos Python 3.11.8, torch 2.14.1+cpu, transformers 5.20.2 and chronos-forecasting 2.3.2. These are the committed run records, not newly installed or independently certified environments. The Chronos revision is `a971ba21945c4f1796b17a91fe69214b5f4ad472`; Qwen records `aa8e72537993ba99e69dfaafa59ed015b17504d1`; the caption-topic revision remains null. Complete package lists and settings stay in the mapped files rather than a synthetic combined environment.

Frozen checkpoint/settings/requirements files are the evidence of their original environments. This note does not claim a newly validated universal environment, restore unavailable data, or certify identical neural inference across platforms.

## AI use and submission

AI-assisted coding and reviews are described in the workstream notes and review records, with limitations retained. D's B review reused a session that had worked on D's OCR, without B's implementation conversation. Do not call every historical review a fresh-session or different-model review.

The project owner confirms that AI session transcripts and conversation links are not required final-project submissions. This supersedes the original audit's M04 outstanding-submission finding. Accurate descriptions of assistance, modifications and verification remain appropriate. Video/report completion, member names and rehearsal remain group tasks, separate from numerical validation.
