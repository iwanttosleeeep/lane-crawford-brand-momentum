# C reviews A — independent evidence and outstanding owner actions

Reviewer: Member C, fresh independent Codex review session, 2 December 2026.
Reviewed commit: `26f1b22e6bfcf40f7b51778c1c784bae76d40d41`.
The original A implementation conversation was not supplied or used. No frozen
implementation, input, result or index protocol was changed. Reviewer findings
require resolution by the original owner; this file does not self-authorise fixes.

## Scope and review boundaries

Read repository README/AGENTS, original Apify configuration/run ledger and
collection documentation; candidate image handoff; caption classifier/audit code
and supplied discrete audits; index protocol, source, metadata and outputs;
dashboard builder, data bundle and HTML. Independently rebuilt arithmetic from
committed inputs using `reviews/check_A.py`, rather than importing production
index/model code. This supplements C→B/C→E and B→C: it does not certify C's own
original image inference or repeat C→D. Coordinating review evidence for business
interpretation, numerical supplements and the live dashboard is recorded below.

## Executable verification

Run from repository root:

```powershell
& 'C:/Users/Lenovo/Documents/ChatGPT/lane-crawford-brand-momentum/project-final-c/.venv-c/Scripts/python.exe' -B reviews/check_A.py
```

Outputs: `reviews/C_reviews_A_checks.json`, with actual runtime versions and
numerical errors. The checker writes review evidence only, requires
numpy/pandas/scipy/pyarrow, and uses independent numpy SVD, SciPy rank arithmetic,
source joins and explicit calendar windows. Exact historical production package
versions are not installed or claimed; the independent results agree within the
declared numerical tolerances. No pretrained model was rerun.

Verified independently:

- Existing 660-row grid (30 × 22), 89 complete training fit rows: 29 in October
  2025, 30 in December 2025, 30 in February 2026. All use out-of-fold forecasts;
  candidate slugs never enter fit membership; purge scores remain missing.
- All four index components across all 660 existing rows and four October
  candidate rows reconstructed from original committed Trends/post/keyword
  sources, respecting valid-from, exact calendar windows and coverage missingness.
  Caption and numeric-post identifiers/months agree one to one.
- Training means/population scales, full-SVD PC1 orientation/loadings and explained
  variance; same-row three-component fit; all existing and candidate scores from
  frozen transforms; equal-weight scores. No target, engagement or candidate
  observation enters the reproduced PCA fit.
- Full-universe rank/colour rules and candidate absence of portfolio ranks/labels.
  Chronos widest-third flags and October union seasonal flags are checked against
  their committed source tables; these flags do not alter score/rank.
- All 20 monthly/pooled validation correlations and both ordinary and paired
  percentile intervals from 1,000 identical brand-cluster draws (seed 2026),
  preserving repeated brand rows. All 90 test targets match source. The pooled
  index rho −0.3835 versus forecast +0.4687 and difference interval
  [−1.2735, −0.3584] support the documented negative result.
- Binary caption audit: 55/60 reviewer agreements; LLM TP/FP/FN/TN = 7/3/6/39,
  keyword = 10/3/3/39. Keyword accuracy 49/55 and precision 10/13 meet the stated
  point-estimate rule; the Wilson precision interval is about 49.74–91.82% and
  does not establish general precision ≥75%. Topic agreement and seeded audit
  membership are independently checked. References are supplied LLM decisions,
  never human truth; the selection audit is not untouched validation.
- Candidate manifest: 280 distinct posts/images, at most ten per brand-month;
  feature tables have identical sample identifiers, 100 unique monthly rows.
  Monthly numeric feature means are checked independently against per-image
  values. This checks integration arithmetic, not classifier correctness.
- Static `data.js` equals all committed dashboard JSON row arrays. Every watchlist
  numeric component matches the source October index table to displayed rounding.
  Dashboard intentionally uses the seasonal Ridge sign flag while retaining the
  broader frozen index flag separately; source code documents this distinction.
- All 18 index metadata source-file SHA256 values match committed Git blobs.
  Windows checkout converts many text files to CRLF; working inputs agree after
  newline normalisation, rather than byte-for-byte historical working-file hashes.

## Findings requiring A's resolution

### P2 — buyer dashboard omits the topic/query reliability exceptions

`docs/dashboard/index.html:159` encourages keeping stock/visibility up for the
Sustained group. Artemide belongs to this group, yet the dashboard watchlist
schema (`src/dashboard/build_dashboard_data.py:77`) carries no topic/query
diagnostic or exception, and the HTML contains no corresponding caution.
`outputs/interpretation/business_interpretation.md:46–50` explicitly says the
Aesop, Artemide and Jo Malone London shifts are unconfirmed outside topic series
and should not drive action; Aesop's group should be unknown. A buyer reading only
the dashboard receives advice without this material source qualification.
Owner action: carry the existing diagnostic exception into the dashboard and
brand detail, qualify affected quadrant advice, rebuild the bundle, and check the
live published demo. Preserve underlying frozen forecasts and diagnostics.
Status: outstanding; no owner fix reviewed.

### P3 — dashboard overstates what index validation establishes

`docs/dashboard/index.html:230` says validation showed the index “measures current
heat.” Validation tested association with future search growth, showing a
negative association and worse ranking than the forecast. That does not validate
a contemporaneous heat construct; PCA includes a forecast, posting and caption
components as well as search YoY. The same sentence's “before results were seen”
should specify *index results*: the protocol was explicitly written after E's
locked holdout had already been examined. Owner action: state the index is an
exploratory descriptive composite, preserve the negative validation finding and
make its post-hoc chronology explicit. Status: outstanding.

The business summary also attributes the composite's approximately −0.38 future
correlation to current search momentum. The actual `search_yoy` correlation is
−0.2256328 with interval [−0.526405, 0.095388], compared with the four-component
PCA index −0.383496 with interval [−0.63155, −0.09267]. Correct the attribution
and avoid asserting established heat measurement or mean reversion from this
composite result alone.

## Coordinating review: supplements, business and live dashboard

`reviews/check_A_supplements.py` independently executed and wrote
`reviews/C_reviews_A_supplement_checks.json`. It reconstructs 180 brand-origins
with 100 saved Chronos sample paths each (18,000 growth samples), verifies the
past-three-month means from raw Trends and last context month at/before origin,
and reconstructs quantiles/calibration without rerunning Chronos. Maximum growth
difference is 1.16e-7 (saved float precision), maximum quantile difference
4.999e-11; coverage is 44/90 = 48.8889%, q50 MAE 0.1827932. A must retain the
uncalibrated-interval qualification. No new calibrated probability is established.

The same checker recomputes topic/query October readings, before/after means,
persistence summaries and the declared eligible-query confirmation rule. All
three exceptional topic shifts remain unconfirmed. It checks the four watchlist
group counts 4/11/8/7 against saved data. These support the source qualifications
in the business interpretation and the dashboard omission finding above.

The supplement checker also reconstructs all 660 seasonal-proxy feature rows
from the historical Trends windows, and reproduces both saved 90-row seasonal
MAEs and brand-cluster bootstrap intervals. Seasonal naive MAE is 0.3826581;
seasonal Ridge MAE is 0.2465309. Their paired MAE-difference intervals versus
the frozen Trends-only model are [0.0916501, 0.2666336] and
[0.0157570, 0.0745971]. These are post-hoc summer-test comparisons, not evidence
of calibrated holiday-period performance. No seasonal or Chronos inference
was rerun.

The coordinating reviewer opened the published Pages dashboard via computer-use,
observed those counts, selected Fortnum & Mason → Artemide → Aesop, and expanded
the detail disclosure successfully. No topic/query reliability exception appeared
in the affected brand details. The attempted local `127.0.0.1:8765` preview timed
out; a local-browser pass is not claimed and its temporary server was stopped.
This verifies selected live interactions, not every device/browser or future
deployment. Full PDF page inspection and final slide QA were not performed in
this review; no visual presentation sign-off is claimed.

## Limitations and non-sign-offs

Original raw Apify exports/caption texts are not committed and were not supplied
to this review. Configurations/ledgers support provenance accounting but do not
independently establish every historical scraper count, keyword match, reviewer
judgment, caption edit history or source completeness. Caption metadata records
Qwen revision; the topic-model exact revision is unrecorded, already disclosed.
Yes-vs-No softmax is a restricted next-token score, not a calibrated probability.
No new caption inference or independent human annotation was performed.

The available original image folder is not proof of complete candidate source
coverage. Candidate frozen integration can be checked from supplied files;
1567 downloaded-image eligibility, seed-42 selection and first-available-slide
selection are not independently certified without the candidate full source
manifest. No CLIP/YOLO/OCR quality or inference sign-off is inferred from matching
tables. B remains responsible for reviewing C's original image work.

The review checks publication-month windows, not whether November snapshots were
historically accessible at those origins. Instagram missing history, cumulative
engagement, mutable captions and full-window independently normalised Trends
remain limitations, correctly discussed in the index notes. B/E own forecasting,
seasonal/Chronos computation and their formal cross-review; A remains responsible
for faithfully interpreting and presenting those results.
