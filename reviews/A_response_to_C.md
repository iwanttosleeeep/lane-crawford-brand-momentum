# A responds to C's review of A

Response to `reviews/C_reviews_A.md` (reviewed commit `26f1b22`). Owner fixes only;
no frozen forecast, index score, validation result or diagnostic was changed.

## P2: dashboard omits the topic/query reliability exceptions — resolved

- `src/dashboard/build_dashboard_data.py` reads `outputs/trends/level_shift_check/verdicts.csv`
  and adds `topic_shift_unconfirmed` to every watchlist row (true for Aesop, Artemide,
  Jo Malone London). Rebuilt `outputs/dashboard/*.json` and `docs/dashboard/data.js`;
  all other row values are unchanged (checked by comparing parsed rows) (only `meta`, which embeds the
  script text, changed in the other files).
- `docs/dashboard/index.html`: ‡ marker on the scatter, in the tooltip, on the
  watchlist chips, in the legend and beside the group in the brand close-up, plus a
  caution box in the close-up ("treat its group as unknown and do not act on it").
  The Sustained advice now reads "keep stock and visibility up, except ‡ brands", and the
  watchlist note names the three brands. Checked in a local render with the committed
  data; the live Pages copy updates when this is merged.

## P3: dashboard overstates what index validation establishes — resolved

- Dashboard headline and lede no longer say hot brands cool or that the index measures
  current heat. The lede now reports the forecast (+0.47), the exploratory index (−0.38)
  and search vs last year alone (−0.23, interval includes zero) separately.
- "How to read these numbers" now calls the index an exploratory, descriptive composite,
  states that its protocol was written after the forecasting (E) test results had been
  examined, though before the index's own results, and that validation found a negative
  association, not a validated heat measure.
- `outputs/interpretation/business_interpretation.md` (and the shared Claude doc it
  mirrors): the −0.38 is attributed to the composite index, search_yoy is reported
  separately as −0.2256 [−0.526, 0.095], and the "current buzz points the wrong way"
  claim rests on growth continuation (test MAE 0.404, mean monthly Spearman −0.446, the
  frozen B baseline) together with the composite, not on the composite alone.
- Same wording carried into `presentation/` (slides 1, 9, 14, speaker notes, PDF,
  `index.html`) and the speaker script `presentation/Group14_Presentation_Script.docx`.

## Not changed

The Chronos interval qualification (44/90 coverage) and post-hoc labels were already
present and are kept. No new inference was run.

## 3 December audit follow-up

The approved presentation, dashboard and business wording corrections are recorded in [AUDIT_RESOLUTION.md](../AUDIT_RESOLUTION.md). This follow-up preserves the original review and response as historical evidence; it changes no frozen numerical results and does not claim a new independent inference review. The owner approved release on 3 December; the release PR records merge and deployment verification.
