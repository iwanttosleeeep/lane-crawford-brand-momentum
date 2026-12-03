# Brand Momentum: Business Interpretation

Group 14 · Interpretation revised 3 December 2026 · Workstream A

Buyer-facing reading of the frozen results. All numbers come from committed outputs in `outputs/models/`, `outputs/index/` and `outputs/new_brands/`; nothing here re-runs or changes a model.

## Summary for buyers

On the fixed Worldwide test with May–July 2026 forecast origins, Trends Ridge forecasts had pooled Spearman +0.47 with subsequent three-month search growth. The exploratory PCA index correlated −0.38, while search versus last year correlated −0.23 with an interval including zero. Growth continuation performed poorly, with MAE 0.404 and **mean monthly** Spearman −0.45. These observations do not establish a general rule that current buzz predicts decline or that avoiding apparent peaks improves buying outcomes.

For November 2026 to January 2027, the frozen watchlist places 4 brands in Sustained, 11 in Peak risk, 8 in Rebound candidate and 7 in Cooling. These labels organize questions for buyer review. They are not validated buy/sell classifications or evidence for order quantities. Check local sell-through, stock and lead times before considering an action.

The tested official-account image features showed **no demonstrated forecast improvement** over the matched Trends reference. Captions were examined for descriptive signals and label quality, but were not included in E's forecasting ladder. Their incremental forecast contribution remains untested.

## What the evidence supports

The core comparisons use the same 90 held-out brand-months. Extended-history Ridge and Chronos use longer histories and are separate benchmarks, not matched-data image ablations.

| Claim | Evidence | Use it for |
| --- | --- | --- |
| Continuation and the exploratory index failed as positive predictors on this test | Continuation MAE 0.404, mean monthly Spearman −0.45; PCA pooled Spearman −0.38 (95% interval −0.63 to −0.09); search YoY −0.23 (−0.53 to +0.10) | Report the negative findings and examine components separately |
| Trends forecasts provide a monitoring reference | Matched Ridge MAE 0.204, pooled Spearman +0.47 (0.19 to 0.67); Chronos point MAE 0.192 | Compare forecast direction with observed search and local business evidence |
| Tested image features showed no demonstrated gain | CLIP MAE difference +0.001 (interval includes zero); CLIP+YOLO difference +0.036 (interval just excludes zero) | Describe this specification and sample, not all social signals |
| Seasonal extrapolation is uncertain | Seasonal Ridge MAE 0.247; its October direction reverses for 6 brands | Flag disagreement rather than select a new winner |
| Chronos intervals under-cover | 44/90 outcomes inside nominal 80% intervals | Exploratory width caution, not calibrated Ridge confidence |

Matched Ridge versus zero growth and Chronos versus matched Ridge have MAE-difference intervals containing zero. Extended-history Ridge's difference from matched Ridge is −0.0146, interval [−0.0285, −0.0013]. Failure to show a difference is not equivalence. Brand resampling preserves within-brand dependence but does not establish future-season or HK performance from three adjacent, overlapping test origins.

Continuation and the target share the current three-month level with opposite signs. For consecutive block log-levels A, B and C they are B−A and C−B. Independent equal-variance levels would already imply Pearson correlation −0.5. This algebraic illustration is not a fitted Spearman null, but shows why negative association alone cannot validate a peak-avoidance strategy.

The PCA index combines search YoY, forecast, posting change and announcement share. Its forecast loading is negative (−0.264), and PC1 explains 31.6% of variance. Its post-hoc protocol and negative test association do not validate it as current heat or future demand. The two-axis watchlist is a separate descriptive display. No sales, content causality, buying-policy utility or HK forecast performance was tested.

## The watchlist, November 2026 to January 2027

Each brand is placed by two readings at the end of October 2026: search interest versus the same three months last year, and the Trends forecast for the next three months. Groups split at zero, so brands close to a line are listed separately. Even cases farther from the axes are hypotheses requiring buyer validation. The label Peak risk names a combination of readings, not a verified peak.

| Group | Reading | Clear cases (search vs last year / forecast) | Near a line | Question for buyer review |
| --- | --- | --- | --- | --- |
| Sustained (4) | Hot now, forecast up | Fortnum & Mason\* (+0.80 / +0.46), Artemide‡ (+1.47 / +0.10) | Sennheiser, Louis Poulsen | Check whether local sell-through and available stock support maintaining depth |
| Peak risk (11) | Hot now, forecast down | Trudon (+0.39 / −0.26), Oura† (+0.22 / −0.13), Jo Malone London†‡ (+1.70 / −0.09), Buccellati\* (+0.18 / −0.08) | Anya Hindmarch, Nothing\*, Kodak†, Marshall, Frette, Knoll, Vitra | Check stock cover and sell-through before considering any reorder change |
| Rebound candidate (8) | Below last year, forecast up | Aesop\*‡ (−1.89 / +0.14), Polaroid\* (−0.24 / +0.14), Tom Dixon (−0.61 / +0.12), Herman Miller\* (−0.22 / +0.10), Bang & Olufsen\*† (−0.87 / +0.10), Flos (−0.23 / +0.09) | Teenage Engineering, LEGO | Monitor search and local sell-through before considering more depth |
| Cooling (7) | Below last year, forecast down | Christofle (−0.11 / −0.13) | Assouline\*, Jellycat†, Stanley\*, Baccarat\*†, Astier de Villatte, Noritake | Review local sell-through and range performance before the next order |

\* Chronos sampling-interval width among the widest third; an exploratory caution, not a calibrated Ridge interval. † a seasonal model reverses the forecast direction. ‡ the shift behind this reading is not confirmed by plain-name searches; do not act on it (see Brand notes). Values are log changes: +0.10 means about 10.5% higher **one plus the window mean**. It is not exactly raw Trends percentage growth, especially near zero, and is never sales growth. "Near a line" means search vs last year within ±0.10 or forecast within ±0.05.

Many point forecasts are close to zero. Neither proximity to zero nor a narrow Chronos interval establishes certainty. These are predicted search-index changes with no sales conversion.

## Brand notes

Three of the strongest readings come from sudden, lasting shifts in the Google Trends topic data that plain searches for the brand name do not show, so they should not drive action. A fresh pull on 30 November 2026 reproduced each shift in the topic series, while the plain-name searches stayed flat.

- **Fortnum & Mason (Sustained).** The clearest positive case: search is up +0.80 on last year and the forecast is the highest of all 30 brands (+0.46). Its Instagram leans most heavily on gift packaging (+2.0 standard deviations above the 30-brand average). Its Chronos width flag is wide. Treat the forecast as a monitoring example and check local sell-through before considering holiday depth.
- **Jo Malone London (Peak risk, seasonal caution).** Search is up +1.70, but that reflects a higher level all year: August–October 2026 sat at 36–44 on the Trends scale against 6–7 a year earlier. The Ridge and Chronos forecasts both point down; a seasonal model points up for the holiday window. Plain searches for "Jo Malone" were flat over the same window (−0.02 on last year), so the jump is not confirmed outside the topic series. Rely on sell-through, not this reading.
- **Aesop (Rebound candidate).** Search is down −1.89 on last year, the largest fall in the set, because its series dropped from 55 in February 2026 to 8 in April and stayed there. Plain searches for "Aesop" were roughly flat (−0.11 on last year), so the drop is not confirmed outside the topic series; the plain term also catches Aesop's Fables. Treat Aesop's group as unknown.
- **Artemide (Sustained).** Search is up +1.47 after a jump from 15 to 70 in November 2025 that the plain search for "Artemide" does not show (−0.16 on last year). Treat its Sustained placement as unconfirmed.
- **Stanley (Cooling, near the line).** Search and forecast are both close to flat (−0.03 each), while the brand posted fewer times on Instagram (47 posts in the last three months against 69 before). Owala, the closest new-brand comparison, is up +0.22 on last year over the same window; this is an association worth watching, not evidence of switching.
- **Bang & Olufsen (Rebound candidate, both flags).** Forecast up (+0.10) from a low base (−0.87), with a wide Chronos sampling interval and a seasonal reversal. It is a tentative monitoring signal.

## How the groups present themselves on Instagram

The groups show descriptive differences in what they post. This comparison does not explain the image models' forecast performance. Themes come from CLIP image–text scores over each brand's last 12 months, averaged within the group and shown relative to the 30-brand average (in standard deviations). Groups hold 4 to 11 brands, so these are profiles, not tested differences.

| Group | Leans toward | Leans away from | Posts announcing something new | Posting vs prior 3 months |
| --- | --- | --- | --- | --- |
| Sustained | Product groups (+0.58), styled interiors (+0.32) | Text graphics (−0.92), people using it (−0.46) | 35% | −0.04 |
| Peak risk | People using it (+0.43), outdoor/travel (+0.33) | — | 24% | +0.06 |
| Rebound candidate | Text graphics (+0.41) | Gift packaging (−0.39), product close-ups (−0.24) | 32% | −0.03 |
| Cooling | Gift packaging (+0.48), product close-ups (+0.19) | People using it (−0.51), outdoor/travel (−0.49) | 20% | −0.13 |

Announcement share is the share of a brand's last three months of captions that a keyword rule marks as announcing something new (49/55 = 89% agreement with consensus labels from two LLM reviewers, not human ground truth), averaged across the group's brands. The keyword rule's precision is 10/13 = 77%, with a 95% Wilson interval of about 50–92%; it only passes the 75% gate by point estimate. Five of 60 reviewer disagreements were excluded. The Cooling group posts least about new things and has cut posting the most, which is consistent with, but does not prove, a lighter marketing push.

For merchandising, the useful reading is per brand: the close-up view in the dashboard shows each brand's own theme profile, for example to align in-store displays with how the brand already shows itself.

## Four brands Lane Crawford does not carry

The model cannot yet tell Lane Crawford which new brand to add: on the May–July backtest it did no better than predicting no change for these four. Their search readings provide descriptive context for a scouting list. The table uses rolling Trends fits with 420/450/480 training rows in May/June/July; the separate multimodal transfer table fixes all three months at 420. These protocols and errors should not be conflated.

| Brand | Compare with | Search vs last year | Forecast, next 3 months | Backtest error | Error if predicting 0 |
| --- | --- | --- | --- | --- | --- |
| Owala | Stanley | +0.22 | −0.24 | 0.264 | 0.264 |
| BAGGU | Anya Hindmarch | +0.18 | −0.18 | 0.149 | 0.075 |
| Our Place | Noritake | +0.01 | +0.10 | 0.122 | 0.074 |
| Dusen Dusen | Frette | −0.15 | +0.01 | 0.208 | 0.211 |

Owala and BAGGU are both more searched than a year ago, while their closest Lane Crawford comparisons are flat (Stanley −0.03) or only mildly up (Anya Hindmarch +0.25). For these four, a decision to trial should rest on range fit and supplier terms, with this search data as supporting evidence only. The model was never trained on these brands, and each has just three test months.

## Current prototype and possible monthly use

The current dashboard is a static October 2026 snapshot. One script republishes saved outputs; it does not collect new data, run inference or automatically update dated analysis settings. A future monthly workflow would require separately authorized maintenance. It could include:

1. At month end, pull the latest Google Trends series (free, rate-limited) and the month's official Instagram posts.
2. Update date settings and validate the authorized upstream outputs before rebuilding the dashboard.
3. Buyers review tentative cases against local sell-through and stock, including changes of group.
4. Before acting on a brand with a sudden jump or drop in search, check it against the plain search term.

Cost: collecting two years of posts for 30 brands came to about US$31 in Apify fees including test runs, for 12,167 returned items (12,164 valid posts). One month for the same brands is roughly 500 posts, about US$1–2 in usage at the paid rate of US$2.30 per 1,000 results, plus the plan's monthly fee. This is an estimate of incremental scraping usage, excluding model compute, storage and staff time, not an all-in service cost.

The biggest improvement would be to test the forecast against Lane Crawford's sell-through by brand, which this project did not have. That would show whether a search forecast also predicts what sells in store, and would let the groups use sales, not search, as the outcome.

## Limits a buyer should know

The forecast is a direction from public search data, tested on only three months, so it should support a buyer's judgement rather than replace it.

- **Search is not sales.** All outcomes are Google Trends; no Lane Crawford sales data was used.
- **Accepted Worldwide scope.** Worldwide data and purposive selection are acceptable for this project. HK has 1,084 zeros in 1,800 months. For seven illustrated brands (B&O, Jellycat, Kodak, LEGO, Sennheiser, Nothing, Oura), Pearson HK/Worldwide correlations range from 0.39 to 0.92. No recorded eligibility threshold supports claiming these are the only usable brands, and correlation does not validate forecast transfer.
- **Short test.** The forecast was tested on May–July 2026 only, with overlapping June–October outcomes. This does not validate the unobserved November–January forecast or establish general holiday performance.
- **Relative scale and source vintage.** Full-window normalization reflects later peaks in historical values. The log1p target is not exactly scale-invariant. Rankings compare normalized changes, not absolute popularity. Retrospective post collection and global official accounts limit historical and geographic interpretation.
- **Official accounts only.** Instagram data covers what brands post, not what customers post about them.
- **Choices made after seeing results.** The two-axis reading of the watchlist, the seasonal flag and the keyword announcement rule were adopted after the test results were known, and are labelled as such in the repository.
