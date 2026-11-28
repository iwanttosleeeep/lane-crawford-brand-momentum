# D supplement — post-activity checks

Numbers below are copied from `post_activity_checks.json`, written by
`python src/instagram/build_post_activity.py` on 28 Nov 2026 (pandas 2.2.3, Python 3.10.11).
Each structural check is an assertion; the script aborts if it fails.

## Provenance and keys

| Check | Result |
| --- | ---: |
| Input rows (`data/instagram/post_engagement.csv`) | 12,164 |
| Input SHA-256 | `98e502df7ef70bf5365d5eff1854964c1b73613576c26566c18582e5614141ee` |
| Handles outside `brands.csv` | 0 (asserted) |
| `month` differs from UTC month of `timestamp` | 0 |
| Posts timestamped after the 2026-11-22 snapshot | 0 |
| Duplicate `slug` x `shortCode` rows | 0 |
| Duplicates with conflicting metadata | 0 |
| Unique posts after dedup | 12,164 |
| Output rows (30 brands x 25 months) | 750 |
| Sum of `n_posts_full` | 12,164 (= unique posts) |
| Latest post timestamp | 2026-11-22T09:01:27Z |
| Output SHA-256 | `c8bc80b3294ea26d0d84d8119b3f9fee1ddc0dd0523b07f3cc4e3a4b24941461` |

## Interaction-field coverage

| Field | Coverage |
| --- | --- |
| `likes` | missing on 459 posts (96.2% observed overall); kept NA. **Bang & Olufsen exposes likes on only 5.5% of its posts**, Assouline 79.0%, Marshall 87.1% — their like statistics rest on few posts |
| `comments` | present on every post |
| `video_plays` | 4,411 of 4,416 Video posts (not aggregated; plays are not views) |
| `video_views` | empty in every row — not used |

## Coverage status of the 750 brand-months

| Status | Rows |
| --- | ---: |
| `observed` | 707 |
| `observed_partial_month` (2026-11) | 30 |
| `before_first_observed_post` | 10 — Bang & Olufsen 2024-11..2025-02, Marshall 2024-11..2025-02, Stanley 2024-11..2024-12 |
| `no_post_in_export_unverified` | 3 — Jo Malone London 2024-12, Teenage Engineering 2025-05, Trudon 2025-03 |

None of these 13 months is filled with zero: the export cannot distinguish "no posts" from
unavailable/archived history. Complete months (excl. 2026-11) have 1–75 posts, median 14.

## Cross-check with C's image sample

| Check | Result |
| --- | ---: |
| C's 5,863 sampled posts found in this export (`slug` x `shortCode`) | 5,863 / 5,863 |
| Brand-months where C's image-eligible posts exceed export posts | 0 |
| C's eligible image posts (all months) vs export posts | 7,002 vs 12,164 |

The gap between 7,002 and 12,164 is mostly Video posts (4,416), which have no downloaded still
image in A's image set. Two brand-months have posts here but **no image** in C's coverage:
Marshall 2025-03 (1 Sidecar post dated 2025-03-31 with no row in A's image download manifest)
and Nothing 2025-11 (1 Video post).
That is why the image table marks them missing while this table shows activity.

## Limitations

- `n_posts_full` is **observed export activity**, not guaranteed total Instagram activity; the
  scraper's historical depth and three restricted-page error items limit completeness.
- Likes/comments are cumulative as of Nov 2026 and favour older posts; they are descriptive only
  and must not enter E's locked 2025–2026 backtest as predictors (README §3 D supplement, point 4).
- Engagement is highly skewed; prefer the median or `mean_log1p_likes_observed` to the mean.
