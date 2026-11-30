# Google Trends topic level-shift check

## Verdict rule — specified before collection and before results

For each brand, **shift confirmed** if at least one unambiguous query has an
October-2026 search-vs-last-year reading with the same nonzero sign as the
fresh topic, and at least half its absolute magnitude. Otherwise, **shift not
confirmed in query data**. A missing topic or missing eligible query prevents a
complete verdict and is reported as **unavailable**, never as negative evidence.
The reading is exactly:

`log1p(mean GT[2026-08..2026-10]) - log1p(mean GT[2025-08..2025-10])`.

**Aesop skincare** counts for Aesop; **Aesop** alone is ambiguous (including
Aesop's Fables), is reported, and **does not count**. Artemide, Jo Malone London
perfume and Jo Malone are the other requested query checks. A zero topic
reading does not establish a directional shift. No keywords or thresholds are
changed in response to the data. This rule checks the October year-on-year
signal; it does not by itself establish the exact timing of a February–April
or October–November discontinuity.

Before/after level windows (arithmetic means of complete monthly values):

| Brand | Before | After | Additional persistence window |
| --- | --- | --- | --- |
| Aesop | 2026-02 | 2026-04 | 2026-04..2026-10 |
| Artemide | 2025-10 | 2025-11 | 2025-11..2026-10 |
| Jo Malone London | 2025-08..2025-10 | 2026-08..2026-10 | 2026-08..2026-10 |

For a separate **fresh-versus-stored topic** persistence diagnostic, the shift
is still present if the fresh before/after change has the same direction as
the stored change and `abs(log(after / before))` is at least half the stored
absolute log ratio. This ratio criterion is invariant to multiplicative
normalisation, unlike the requested log1p reading. All four window means must
be positive; otherwise this diagnostic is unavailable. This is separate from
the query-based verdict and is descriptive, not a significance test.

## Collection and interpretation

One run, one joint comparison payload **per brand**: that brand's topic ID from
brands.csv plus its requested query strings. No independent topic/query pulls,
no alternative sample selection and no new suggestion lookup. The original
fetch_google_trends.py functions are reused: fetch_interest, TopicTrendReq,
monthly_series, is_429 and its argument defaults. A small in-memory subclass
adapts its single-keyword wrapper to one multi-series payload and restores
column labels before pytrends parses the response. The source file is unchanged.

Settings: Worldwide `geo=""`, Web Search `gprop=""`, category 0,
`timeframe="today 5-y"`, `hl="en-US"`, `tz=0`, timeout `(10,30)`.
Between brand requests: 10 seconds plus U(0,3) seconds; HTTP 429: at most
3 retries after the initial attempt, with backoff 60*2^retry + U(0,10) seconds.
On persistent 429 the run stops, preserving partial results. Other errors are
recorded and the run continues to the next requested brand. The run lock
prevents a second fetch; --analyse-only never contacts Google.

All weekly points, including partial flags, are retained. Each series is
aggregated with the original monthly_series function: arithmetic mean of
weekly values assigned by the weekly timestamp's calendar month, not a
day-weighted average. Save the returned boundary months, but use only complete
months through **2026-10** for correlation and readings: exclude the first
boundary month, current/future months and any month containing a partial point.
Do not fill missing observations with zero. Every level/reading window requires
all its months. Pearson correlations use pairwise complete months and report n;
undefined correlations remain missing. The stored topic is an additional row,
correlated with the fresh topic on their common complete-month overlap.

Joint responses share the comparison request and normalisation context; Google
does not expose sample IDs, so an identical underlying sample cannot be
independently verified. Do not compare absolute values across separate brand
requests or directly equate jointly normalised fresh levels with stored
single-series levels. Integer rounding and low-volume queries can yield zeros;
log1p growth is not scale invariant. Topics include related searches across
languages, while these query strings have narrower coverage. A disagreement is
consistent with classification/coverage differences but **does not prove a
classification artefact**, nor does confirmation prove real-world demand or
sales. One run cannot estimate repeated-sampling variability. Compare fresh
versus stored topic shape to distinguish a persistent topic/query disagreement
from a change in the sampled topic itself; causes remain observational.

Official references: [Google's topics/search-term definitions](https://support.google.com/trends/answer/4359550)
and [sampling/normalisation FAQ](https://support.google.com/trends/answer/4365533).

## Run commands

From the repository root, with pytrends 4.9.2, pandas, numpy and requests:

```bash
python -m pip install pytrends==4.9.2 pandas numpy requests
python -u -B src/trends/level_shift_check.py --fetch
# Recompute tables from this saved run, without another Google request:
python -B src/trends/level_shift_check.py --analyse-only
```

Actual versions, timestamps, topic IDs, request groups, hashes and failures are
recorded in run.json. No original Trends observation, model result, index or
training/test split is modified.

## Results

Run status: **complete**. Started 2026-11-30T12:10:15+00:00; finished 2026-11-30T12:10:53+00:00.

| slug | series | term | pearson_vs_fresh_topic | n_complete_pairs | search_vs_last_year_2026_10 | mean_before | mean_after | mean_persistence_window |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aesop | topic | /m/0j_3lkw | 1.0000 | 59 | -1.8883 | 55.0000 | 8.0000 | 9.1000 |
| aesop | query_1 | Aesop skincare | -0.2424 | 59 | 0.2624 | 0.2500 | 0.2500 | 0.1929 |
| aesop | query_2 | Aesop | 0.5378 | 59 | -0.1078 | 47.7500 | 51.7500 | 46.4786 |
| aesop | stored_topic | stored topic (frozen) | 0.9990 | 59 | -1.8932 | 55.2500 | 8.2500 | 9.2000 |
| artemide | topic | /m/026p2z5 | 1.0000 | 59 | 1.3584 | 6.0000 | 27.6000 | 17.6583 |
| artemide | query_1 | Artemide | 0.5196 | 59 | -0.1633 | 87.7500 | 86.6000 | 66.4333 |
| artemide | stored_topic | stored topic (frozen) | 0.9997 | 59 | 1.4707 | 15.0000 | 70.2000 | 44.5167 |
| jo-malone-london | topic | /g/11b6s_y1x9 | 1.0000 | 59 | 1.6342 | 4.1833 | 25.5667 | 25.5667 |
| jo-malone-london | query_1 | Jo Malone London perfume | 0.7031 | 59 | 0.2624 | 0.0000 | 0.3000 | 0.3000 |
| jo-malone-london | query_2 | Jo Malone | 0.4986 | 59 | -0.0220 | 51.1500 | 50.0167 | 50.0167 |
| jo-malone-london | stored_topic | stored topic (frozen) | 0.9988 | 59 | 1.6966 | 6.4333 | 39.5500 | 39.5500 |

### Query-based verdicts

| slug | verdict | confirming_queries | fresh_topic_reading | required_query_magnitude |
| --- | --- | --- | --- | --- |
| aesop | shift not confirmed in query data |  | -1.8883 | 0.9441 |
| artemide | shift not confirmed in query data |  | 1.3584 | 0.6792 |
| jo-malone-london | shift not confirmed in query data |  | 1.6342 | 0.8171 |

### Fresh versus frozen topic

| slug | pearson_fresh_vs_stored | n_complete_pairs | stored_after_before_ratio | fresh_after_before_ratio | shift_still_present | stored_search_vs_last_year | fresh_search_vs_last_year |
| --- | --- | --- | --- | --- | --- | --- | --- |
| aesop | 0.9990 | 59 | 0.1493 | 0.1455 | True | -1.8932 | -1.8883 |
| artemide | 0.9997 | 59 | 4.6800 | 4.6000 | True | 1.4707 | 1.3584 |
| jo-malone-london | 0.9988 | 59 | 6.1477 | 6.1116 | True | 1.6966 | 1.6342 |

- **aesop**: The topic discontinuity persists under the fresh/stored diagnostic, but the unambiguous query does not meet the specified confirmation rule. This is consistent with a topic/query coverage or classification issue; it does not establish its cause.
- **artemide**: The topic discontinuity persists under the fresh/stored diagnostic, but the unambiguous query does not meet the specified confirmation rule. This is consistent with a topic/query coverage or classification issue; it does not establish its cause.
- **jo-malone-london**: The topic discontinuity persists under the fresh/stored diagnostic, but the unambiguous query does not meet the specified confirmation rule. This is consistent with a topic/query coverage or classification issue; it does not establish its cause.

### Files and provenance

weekly/ retains the joint returned points; series/ saves each fresh monthly series including completeness flags. results.csv contains the printed table, verdicts.csv the literal rule outcome, fresh_vs_stored.csv the separate persistence check. run.json and fetch_log.txt preserve the single run and failures. Stored-topic rows are read-only references; no baseline, forecast or index is recomputed.

| package | version |
| --- | --- |
| python | 3.14.6 |
| pytrends | 4.9.2 |
| pandas | 3.0.6 |
| numpy | 2.5.3 |
| requests | 2.34.2 |
