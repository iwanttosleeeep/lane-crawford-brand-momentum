# Brand Momentum: Business Interpretation

Group 14 · 30 November 2026 · Workstream A

Buyer-facing reading of the frozen results. All numbers come from committed outputs in `outputs/models/`, `outputs/index/` and `outputs/new_brands/`; nothing here re-runs or changes a model.

## Summary for buyers

Current buzz on its own is not a reliable guide to the next three months, so Lane Crawford should read it together with a forecast of direction. On the May–July 2026 test, a Trends-based forecast ranked brands in the right direction (Spearman +0.47). Signals built from current activity did not: simply extending each brand's recent growth ranked brands the wrong way round (−0.45), an exploratory composite index of current signals did the same (−0.38), and search versus last year on its own leaned the same way, but weakly (−0.23, with an interval that includes zero).

For November 2026 to January 2027, the watchlist puts 4 brands in Sustained, 11 in Peak risk, 8 in Rebound candidate and 7 in Cooling. The practical ask: avoid deep reorders on Peak-risk brands at the height of their buzz, and watch Rebound candidates for an early move.

Official Instagram images and captions did not improve the forecast. They describe how brands present themselves, which is useful context for merchandising, but they are not a demand signal on their own.

## What the evidence supports

Only the Trends forecast has shown predictive value; everything else is context. All results below are on the same locked test of 90 brand-months (30 brands, forecast origins May–July 2026).

| Claim | Evidence | Use it for |
| --- | --- | --- |
| Extending current momentum points the wrong way | Growth continuation scored test MAE 0.404 (worst of all models) with mean rank correlation −0.45; the exploratory momentum index correlated −0.38 (95% interval −0.63 to −0.09) with what followed; search vs last year alone −0.23 (−0.53 to +0.10, includes zero) | Treat high current buzz as a caution, not a buy signal |
| A Trends-only forecast points the right way | Ridge on Trends history: MAE 0.204, rank correlation +0.47 (0.19 to 0.67); Chronos, used without training: MAE 0.192 | Direction for the next three months |
| Instagram images add nothing to the forecast | Adding CLIP changed MAE by +0.001 (interval includes zero); adding YOLO raised it to 0.240 (interval excludes zero) | Content profiles, not forecasting |
| Seasonality is uncertain for gifting brands | A seasonal model was worse on the summer test (MAE 0.247) and reverses direction for 6 brands in the holiday window | A caution flag on those 6 brands |
| Forecast intervals are too narrow | 44 of 90 outcomes fell inside nominal 80% Chronos intervals | Rank brands by uncertainty, not as probabilities |

What the analysis does not show: sales, causal effects of content, or results for Hong Kong specifically. Every statement here is an association in public search data. The momentum index is a descriptive composite (search vs last year, forecast, posting change and announcement share); its protocol was written after the forecasting test results were known, so its validation is post-hoc and it is not a validated measure of current heat.

## The watchlist, November 2026 to January 2027

Each brand is placed by two readings at the end of October 2026: search interest versus the same three months last year, and the Trends forecast for the next three months. Groups split at zero, so brands close to a line are listed separately; only the clear cases should drive action.

| Group | Reading | Clear cases (search vs last year / forecast) | Near a line | Suggested buyer action |
| --- | --- | --- | --- | --- |
| Sustained (4) | Hot now, forecast up | Fortnum & Mason\* (+0.80 / +0.46), Artemide‡ (+1.47 / +0.10) | Sennheiser, Louis Poulsen | Keep stock depth and visibility through the holiday window |
| Peak risk (11) | Hot now, forecast down | Trudon (+0.39 / −0.26), Oura† (+0.22 / −0.13), Jo Malone London†‡ (+1.70 / −0.09), Buccellati\* (+0.18 / −0.08) | Anya Hindmarch, Nothing\*, Kodak†, Marshall, Frette, Knoll, Vitra | Sell through current stock; avoid deep reorders placed at the peak |
| Rebound candidate (8) | Below last year, forecast up | Aesop\*‡ (−1.89 / +0.14), Polaroid\* (−0.24 / +0.14), Tom Dixon (−0.61 / +0.12), Herman Miller\* (−0.22 / +0.10), Bang & Olufsen\*† (−0.87 / +0.10), Flos (−0.23 / +0.09) | Teenage Engineering, LEGO | Hold range, watch the next two months of search before adding depth |
| Cooling (7) | Below last year, forecast down | Christofle (−0.11 / −0.13) | Assouline\*, Jellycat†, Stanley\*, Baccarat\*†, Astier de Villatte, Noritake | Review range depth; check sell-through before the next order |

\* wide forecast interval (among the widest third). † a seasonal model reverses the forecast direction. ‡ the shift behind this reading is not confirmed by plain-name searches; do not act on it (see Brand notes). Values are log changes: +0.10 is roughly 10% higher. "Near a line" means search vs last year within ±0.10 or forecast within ±0.05.

Most brands sit near the centre: their next three months look much like the last three. The forecast is a direction, not a size, and these are search trends, not sales.

## Brand notes

Three of the strongest readings come from sudden, lasting shifts in the Google Trends topic data that plain searches for the brand name do not show, so they should not drive action. A fresh pull on 30 November 2026 reproduced each shift in the topic series, while the plain-name searches stayed flat.

- **Fortnum & Mason (Sustained).** The clearest positive case: search is up +0.80 on last year and the forecast is the highest of all 30 brands (+0.46). Its Instagram leans most heavily on gift packaging (+2.0 standard deviations above the 30-brand average). The forecast interval is wide, so plan holiday depth with a fallback.
- **Jo Malone London (Peak risk, seasonal caution).** Search is up +1.70, but that reflects a higher level all year: August–October 2026 sat at 36–44 on the Trends scale against 6–7 a year earlier. The Ridge and Chronos forecasts both point down; a seasonal model points up for the holiday window. Plain searches for "Jo Malone" were flat over the same window (−0.02 on last year), so the jump is not confirmed outside the topic series. Rely on sell-through, not this reading.
- **Aesop (Rebound candidate).** Search is down −1.89 on last year, the largest fall in the set, because its series dropped from 55 in February 2026 to 8 in April and stayed there. Plain searches for "Aesop" were roughly flat (−0.11 on last year), so the drop is not confirmed outside the topic series; the plain term also catches Aesop's Fables. Treat Aesop's group as unknown.
- **Artemide (Sustained).** Search is up +1.47 after a jump from 15 to 70 in November 2025 that the plain search for "Artemide" does not show (−0.16 on last year). Treat its Sustained placement as unconfirmed.
- **Stanley (Cooling, near the line).** Search and forecast are both close to flat (−0.03 each), while the brand posted fewer times on Instagram (47 posts in the last three months against 69 before). Owala, the closest new-brand comparison, is up +0.22 on last year over the same window; this is an association worth watching, not evidence of switching.
- **Bang & Olufsen (Rebound candidate, both flags).** Forecast up (+0.10) from a low base (−0.87), but with a wide interval and a seasonal reversal. A weak signal at best.

## How the groups present themselves on Instagram

The groups differ only modestly in what they post, which fits the finding that images do not forecast search. Themes come from CLIP image–text scores over each brand's last 12 months, averaged within the group and shown relative to the 30-brand average (in standard deviations). Groups hold 4 to 11 brands, so these are profiles, not tested differences.

| Group | Leans toward | Leans away from | Posts announcing something new | Posting vs prior 3 months |
| --- | --- | --- | --- | --- |
| Sustained | Product groups (+0.58), styled interiors (+0.32) | Text graphics (−0.92), people using it (−0.46) | 35% | −0.04 |
| Peak risk | People using it (+0.43), outdoor/travel (+0.33) | — | 24% | +0.06 |
| Rebound candidate | Text graphics (+0.41) | Gift packaging (−0.39), product close-ups (−0.24) | 32% | −0.03 |
| Cooling | Gift packaging (+0.48), product close-ups (+0.19) | People using it (−0.51), outdoor/travel (−0.49) | 20% | −0.13 |

Announcement share is the share of a brand's last three months of captions that a keyword rule marks as announcing something new (89% accurate against two independent LLM reviews of 55 posts), averaged across the group's brands. The Cooling group posts least about new things and has cut posting the most, which is consistent with, but does not prove, a lighter marketing push.

For merchandising, the useful reading is per brand: the close-up view in the dashboard shows each brand's own theme profile, for example to align in-store displays with how the brand already shows itself.

## Four brands Lane Crawford does not carry

The model cannot yet tell Lane Crawford which new brand to add: on the May–July backtest it did no better than predicting no change for these four. Their search readings are still useful facts for a scouting list.

| Brand | Compare with | Search vs last year | Forecast, next 3 months | Backtest error | Error if predicting 0 |
| --- | --- | --- | --- | --- | --- |
| Owala | Stanley | +0.22 | −0.24 | 0.264 | 0.264 |
| BAGGU | Anya Hindmarch | +0.18 | −0.18 | 0.149 | 0.075 |
| Our Place | Noritake | +0.01 | +0.10 | 0.122 | 0.074 |
| Dusen Dusen | Frette | −0.15 | +0.01 | 0.208 | 0.211 |

Owala and BAGGU are both more searched than a year ago, while their closest Lane Crawford comparisons are flat (Stanley −0.03) or only mildly up (Anya Hindmarch +0.25). For these four, a decision to trial should rest on range fit and supplier terms, with this search data as supporting evidence only. The model was never trained on these brands, and each has just three test months.

## Using it each month

The watchlist is cheap enough to refresh monthly, and its value would rise most by adding Lane Crawford's own sales data. A monthly cycle could run like this:

1. At month end, pull the latest Google Trends series (free, rate-limited) and the month's official Instagram posts.
2. Rerun the pipeline in the repository: forecast, groups, flags and dashboard.
3. Buyers review the clear cases in each group, plus any brand whose group changed since last month.
4. Before acting on a brand with a sudden jump or drop in search, check it against the plain search term.

Cost: collecting two years of posts for 30 brands came to about US$31 in Apify fees including test runs, for the 12,167 posts kept. One month for the same brands is roughly 500 posts, about US$1–2 in usage at the paid rate of US$2.30 per 1,000 results, plus the plan's monthly fee.

The biggest improvement would be to test the forecast against Lane Crawford's sell-through by brand, which this project did not have. That would show whether a search forecast also predicts what sells in store, and would let the groups use sales, not search, as the outcome.

## Limits a buyer should know

The forecast is a direction from public search data, tested on only three months, so it should support a buyer's judgement rather than replace it.

- **Search is not sales.** All outcomes are Google Trends; no Lane Crawford sales data was used.
- **Worldwide, not Hong Kong.** Only 7 of the 30 brands have enough Hong Kong search volume to analyse (B&O, Jellycat, Kodak, LEGO, Sennheiser, Nothing, Oura); for those, Hong Kong and worldwide series correlate 0.39 to 0.92.
- **Short test.** The forecast was tested on May–July 2026 only, a period with little holiday seasonality; the November–January forecast covers a window the test did not.
- **Relative scale.** Each brand's Trends series is scaled to its own peak, so readings compare a brand with its own past, not brands with each other.
- **Official accounts only.** Instagram data covers what brands post, not what customers post about them.
- **Choices made after seeing results.** The two-axis reading of the watchlist, the seasonal flag and the keyword announcement rule were adopted after the test results were known, and are labelled as such in the repository.
