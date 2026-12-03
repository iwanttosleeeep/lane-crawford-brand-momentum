# E response to C — resolution check

Original review: [C_reviews_E.md](C_reviews_E.md). Owner response: [PR #23](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/pull/23), original head `a5c2c39ea30276bd80aad36ede157e44f4872ae5`.

This follow-up checks the submitted changes; it is not a fresh model run or a sign-off attributed to C. Original review evidence remains unchanged.

| Finding | Resolution evidence | Status |
| --- | --- | --- |
| E-01 | [Plot source](../src/models/make_figures.py) and [updated PNG](../outputs/models/figures/fig2_predictions_vs_actual.png): common limits cover observed and predicted values in both panels, plus 5% padding. Recomputed from all 180 plotted rows: data range [-1.696044223, 0.8637525454], limits [-1.82403406142, 0.99174238382], zero rows outside the limits. | Resolved at source/data level; PNG updated by owner, not independently rendered |
| E-02 | [Model README](../outputs/models/README.md) explicitly states that bootstrap intervals including zero do not establish equivalence. | Resolved |
| E-03 | Model README limits boundary-optimum claims to the tested features/grid and removes the unsupported rank-instability interpretation. | Resolved |
| Chronos transcription (D→B observation) | Model README May Spearman corrected from 0.176 to 0.175, matching the benchmark CSV and original value 0.1746384872. | Resolved |

The submitted figure and plotting code are preserved; no prediction, metric CSV, model fit, data, or original reviewer evidence is changed. The final presentation should use the corrected figure if a scatter is included. The separate B-02 presentation wording follow-up remains.

## 3 December audit follow-up

The approved presentation, dashboard and business wording corrections are recorded in [AUDIT_RESOLUTION.md](../AUDIT_RESOLUTION.md). This follow-up preserves the original review and response as historical evidence; it changes no frozen numerical results and does not claim a new independent inference review. The owner approved release on 3 December; the release PR records merge and deployment verification.
