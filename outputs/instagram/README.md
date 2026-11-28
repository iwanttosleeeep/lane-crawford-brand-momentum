# D supplement — monthly official-account post activity

Optional, separate data stream (README §3 "D supplement"). It does **not** change
`outputs/images/monthly_image_features.parquet`, its schema or E's primary features.

- **Source:** A's numeric export `data/instagram/post_engagement.csv` (12,164 posts, 30 official
  accounts, Apify snapshot **2026-11-22**). This is the full retained export, not C's capped image sample.
- **Code:** `src/instagram/build_post_activity.py` (pandas only; no fitted transforms).
- **Run:** `python src/instagram/build_post_activity.py`
- **New-brand variant (kept separate, never pooled):**
  `python src/instagram/build_post_activity.py --posts data/instagram/post_engagement_new_brands.csv --brands new_brands.csv --output-dir outputs/new_brands/instagram --snapshot-date 2026-11-24`
- **Checks:** [post_activity_checks.md](post_activity_checks.md) and the generated `post_activity_checks.json`.

## Point-in-time rule (read before modelling)

| Column group | Built from | Usable as a historical predictor at origin t? |
| --- | --- | --- |
| `n_posts_full`, `n_video_posts`, `share_video_posts`, `n_collab_posts`, `mean_hashtags` | post publication timestamp / post type / caption metadata of posts published in the month | **Candidate activity proxy** for months <= t, subject to export completeness and E's agreement |
| `*_likes_*`, `*_comments_*` | cumulative interaction counts **as observed at the Nov-2026 scrape** | **No — descriptive only.** Lagging by a month does not fix the look-ahead |

`mean_hashtags` and `n_collab_posts` come from the post as captured in Nov 2026; captions can be
edited after publication, so treat them as weaker proxies than post counts.

## Data dictionary — `monthly_post_activity.csv`

One row per `slug` x `month`, 30 brands x 25 months (2024-11 .. 2026-11) = 750 rows.

| Column | Type | Definition |
| --- | --- | --- |
| `slug` | string | brand key (`brands.csv`, mapped from `handle`) |
| `month` | string | UTC calendar month of the post publication timestamp |
| `coverage_status` | string | `observed`; `observed_partial_month` (2026-11 snapshot); `before_first_observed_post` (month earlier than the account's first post in the export); `no_post_in_export_unverified` (gap inside the observed history) |
| `month_is_partial` | 0/1 | 1 for 2026-11 (collection stopped 2026-11-22) |
| `n_posts_full` | Int | unique posts (`slug` x `shortCode`) in the export; **NA, not 0, when the export has no post** |
| `n_video_posts` | Int | posts with `type == Video` |
| `share_video_posts` | float | `n_video_posts / n_posts_full` |
| `n_collab_posts` | Int | posts with `is_collab == 1` (export-derived account/owner mismatch, not proof of paid endorsement) |
| `mean_hashtags` | float | mean `n_hashtags` per post |
| `n_posts_like_observed` | Int | posts with a non-missing `likes` count (denominator for the like statistics) |
| `mean_likes_observed`, `median_likes_observed` | float | mean / median `likes` over posts with an observed count (missing likes are excluded, never 0) |
| `mean_log1p_likes_observed` | float | mean of `log1p(likes)` per post, over observed counts (transform **then** average) |
| `n_posts_comment_observed` | Int | posts with a non-missing `comments` count |
| `mean_comments_observed`, `median_comments_observed` | float | mean / median `comments` over observed counts |
| `first_post_timestamp`, `last_post_timestamp` | string (UTC ISO) | publication-time range of the month's posts |

Not derived on purpose: follower growth, saves, shares, `video_views` (empty in every row),
third-party mentions (the caption `n_mentions` field counts @-mentions **inside the brand's own captions**).
