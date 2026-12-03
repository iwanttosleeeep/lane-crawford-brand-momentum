# Audit resolution — 3 December 2026

**Status: corrections approved by the project owner for final release on 3 December 2026. Quantitative analysis: FROZEN.** No model rerun is required. No data were recollected, no models retrained and no optional improvements O01–O06 implemented. The frozen negative findings are retained.

Base: latest `main`, **`054714dd89a3ef2b7f19adcbcbfdfc7d7a9ce670`**, verified against GitHub again after implementation. The approved release is prepared on `codex/audit-corrections` in the isolated `final-project-audit-corrections` checkout. The original Assignment 4 checkout and its unrelated local changes were left untouched. The release PR records the actual merge SHA and post-merge/Pages verification; this document does not predeclare a successful deployment. The original `FULL_INDEPENDENT_PROJECT_AUDIT.md` remains a historical audit; this record supersedes its clarified requirements and correction statuses.

## Corrections and ownership

All rows below are implemented within the requested scope. Changes to slide sources are propagated to combined HTML, PDF, speaker notes and the DOCX script.

| Finding | Owner | Resolution and principal files |
| --- | --- | --- |
| M01 / M02 | A / B | Worldwide data and purposive selection are accepted scope under the owner's clarification. Retained the actual selection and rationale; explicitly limited HK and catalogue-wide generalization. `README.md`, `PROJECT_SCOPE_AND_REPRODUCIBILITY.md`, `presentation/slides/data.html`, `limits.html`, dashboard and business note. |
| M03 | A / E | Removed demonstrated peak-avoidance and reorder-benefit claims. Explained shared-level dependence, the PCA's negative forecast loading and failed positive predictive validation. Buyer actions require local sales, stock and lead-time evidence. `outputs/interpretation/business_interpretation.md`, `docs/dashboard/index.html`, slides `reversion.html`, `watchlist.html`, `close.html`. |
| M04 | All | Removed transcripts/conversation links from outstanding submission requirements. Accurate AI-use descriptions remain. `README.md`, `AGENTS.md`, scope note and presentation README. |
| M05 | A / C / D | Documented collection/export records, private media, numeric public handoffs, identifiers, reported raw-export deletion and local OCR caches. Distinguished TA scope acceptance from platform permission; no compliance, access-control or deletion certification invented. Scope note and `src/collection/README.md`. |
| m01 | B / E / A | Replaced no-effect claims with “no demonstrated improvement on this test.” Distinguished uncertain Chronos–Ridge and Ridge–zero-growth differences from the extended-history Ridge improvement and borderline YOLO deterioration. Models/business notes, dashboard, `slides/results.html`, script and B/E response records. |
| m02 | A | Identified LLM reviewers, 55/60 consensus cases and keyword precision 10/13 with a broad approximate 95% Wilson interval. Caption forecast contribution remains untested. Business note, `slides/checks.html`, `models.html`, dashboard and script. |
| m03 | All | Disclosed D's reused OCR session without B's implementation conversation; removed universal fresh-session claims. Review index, root README, `slides/pipeline.html` and script. |
| m04 | A / B | Distinguished 12,167 returned items from 12,164 valid posts. Clarified end-May label availability and June–August first outcomes; retained partial-first-month and Nothing-validity caveats. Scope/business notes, slides `data.html`, `target.html` and script. |
| m05 | B / A | Labelled continuation as mean-monthly Spearman versus pooled forecast/index Spearman. HK 0.39–0.92 is Pearson for seven illustrated brands, not a proven eligibility rule. Business/scope notes and `slides/reversion.html`. |
| m06 | B / A | Labelled Chronos width as an exploratory relative caution, with 44/90 coverage for nominal 80% intervals; no calibrated Ridge confidence or confidence guarantee for unfaded dots. Business note, dashboard labels/tooltips, checks slide and notes. |
| m07 | A | Described the static October snapshot and saved-output republishing; no automated monthly service. Qualified US$1–2 as incremental scrape usage excluding plan, compute and staff costs. Business note, dashboard README, slides `dashboard.html`, `close.html`. |
| m08 | B / A | Explained `exp(y)` as the ratio of one plus window means, not raw Trends percentage or sales growth. Scope/business notes, dashboard definitions, target/watchlist notes. |
| m09 | A / presentation | Refreshed the dashboard screenshot and regenerated deliverables; reconciled historical versus locally corrected review statuses. Member placeholders deliberately unchanged as requested. Root/presentation/review READMEs and A/B/E follow-ups. |
| m10 | A–E | Added the reproduction map with exact metadata/requirements locations, private-input boundaries, absent selection code, missing topic-model revision and historical report generators. `PROJECT_SCOPE_AND_REPRODUCIBILITY.md`. No historical records were fabricated or analysis scripts changed. |

## Verification

Run `python reviews/verify_audit_corrections.py` from this checkout. The checker reads immutable Git blobs at the base SHA and does not import analytical modules.

- **357 baseline files checked: 31 presentation/documentation files changed; 326 unchanged.** All 325 files outside the explicit correction allowance match SHA-256. This includes all frozen analytical figures, protocols and output artifacts.
- **227 data/archive/JSON files, all 39 analysis Python files and `docs/dashboard/data.js` are byte-identical.** Scores, predictions, metrics, rankings, datasets, model specifications and evaluation protocols are preserved. All **18** recorded index-input digests still match.
- All 14 source notes match the combined HTML and synchronized script. DOCX styles, paragraph/run/table/section formatting properties and member placeholders are preserved. Python syntax and `git diff --check` pass.
- Rendered and visually checked **14 PDF slides and six DOCX pages**. The refreshed screenshot includes the current cautions. Isolated headless Chrome confirmed the 4/11/8/7 counts, Aesop warning, Chronos-width wording and expanded growth definitions; both presentation font families loaded. Script timing is an **8:59 estimate**, including a 40-second demo, not a rehearsal result.

Protected-manifest SHA-256 (sorted `hash␠␠path\n` entries, as generated by the checker): `4b8f5307e0924906d86e95ceaf3ec20ee69e2808894e9fa6cc6210734b02a935`.

Release preflight reviewed all 36 changed/added files. No raw exports, private inputs, credentials or unrelated local files are included. Targeted credential/private-link/local-path scans found no matches; the PDF has no embedded files and the DOCX has no embedded objects or macros. The preservation checker also guards staged/committed additions so it can verify the merged tree.

These are preservation, consistency and rendering checks of the corrections, not a new independent model evaluation.

## Quantitative freeze

The analytical baseline remains `054714dd89a3ef2b7f19adcbcbfdfc7d7a9ce670`, with the protected-manifest digest above. Datasets, feature extraction, targets, splits, selected models, evaluation protocols, forecasts, metrics, index scores and rankings are frozen. Further submission work is presentation/report preparation; no additional experiment, model retraining or numerical revision is authorized by this release.

## Remaining work and limits

The owner has approved commit, push, PR and merge conditional on passing checks and no conflicts. Member names remain placeholders by request. The group still needs rehearsal/readability and camera checks, recording and video submission **7 December**, presentation **11 December**, and the maximum-four-A4-page IEEE report **18 December** with the six required sections. Verify the deployed dashboard after merge; preserve the final SHA and deployment evidence in the release PR. AI transcripts and conversation links are not submission blockers.

Private input access, historical selection code, the unpinned caption-topic revision and some external review-provider/retention practices remain unverifiable. HK transfer, sales outcomes, buying-policy utility and holiday performance remain unvalidated; retrospective normalization and overlapping test origins remain limitations. These are documented boundaries, not silently repaired claims or reasons to change the frozen experiment.
