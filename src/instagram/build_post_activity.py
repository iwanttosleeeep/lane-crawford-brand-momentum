"""Optional D supplement: monthly official-account post activity from A's numeric post export.

Builds one row per slug x month from ``data/instagram/post_engagement.csv`` (full
scraped-post export, not C's capped image sample). Months with no post in the
export are kept as explicit rows with NA activity, because an absent month is
not verified zero activity. Engagement counts (likes/comments/plays) are
cumulative values observed at the Nov-2026 scrape, so they are flagged
descriptive-only and must not enter the historical backtest as predictors.

    python src/instagram/build_post_activity.py

New-brand variant (kept separate from the 30-brand scope)::

    python src/instagram/build_post_activity.py --posts data/instagram/post_engagement_new_brands.csv \
        --brands new_brands.csv --output-dir outputs/new_brands/instagram --snapshot-date 2026-11-24
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = ["handle", "shortCode", "timestamp", "month", "type", "is_collab", "likes", "comments",
           "video_views", "video_plays", "n_hashtags", "n_mentions", "caption_chars", "source_export"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fail(message):
    raise SystemExit(f"POST-ACTIVITY CHECK FAILED: {message}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--posts", type=Path, default=Path("data/instagram/post_engagement.csv"))
    p.add_argument("--brands", type=Path, default=Path("brands.csv"))
    p.add_argument("--output-dir", type=Path, default=Path("outputs/instagram"))
    p.add_argument("--first-month", default="2024-11")
    p.add_argument("--last-month", default="2026-11")
    p.add_argument("--snapshot-date", default="2026-11-22", help="A's Apify snapshot date (UTC)")
    args = p.parse_args()

    brands = pd.read_csv(args.brands, dtype=str, keep_default_na=False)
    slug_of = dict(zip(brands["instagram_handle"], brands["slug"]))
    raw = pd.read_csv(args.posts, dtype={"handle": str, "shortCode": str, "timestamp": str,
                                         "month": str, "type": str, "source_export": str})
    if raw.columns.tolist() != COLUMNS:
        fail(f"unexpected columns {raw.columns.tolist()}")
    checks = dict(input_rows=len(raw))
    unknown = sorted(set(raw["handle"]) - set(slug_of))
    if unknown:
        fail(f"handles outside the brands file: {unknown}")
    raw["slug"] = raw["handle"].map(slug_of)
    ts = pd.to_datetime(raw["timestamp"], utc=True, errors="coerce")
    if ts.isna().any():
        fail("unparseable timestamps")
    derived = ts.dt.tz_localize(None).dt.to_period("M").astype(str)
    checks["month_mismatches_vs_timestamp"] = int((derived != raw["month"]).sum())
    if checks["month_mismatches_vs_timestamp"]:
        fail("month column differs from UTC month of timestamp")
    raw["_ts"] = ts
    snapshot = pd.Timestamp(args.snapshot_date, tz="UTC") + pd.Timedelta(days=1)
    checks["posts_after_snapshot"] = int((ts >= snapshot).sum())
    if checks["posts_after_snapshot"]:
        fail("posts timestamped after the snapshot date")
    if not raw["type"].isin(["Image", "Sidecar", "Video"]).all():
        fail("unexpected post type")
    for col in ["likes", "comments", "video_plays"]:
        if (raw[col].dropna() < 0).any() or not np.allclose(raw[col].dropna() % 1, 0):
            fail(f"{col} must be non-negative integers")

    # Deduplicate by slug x shortCode; any conflicting duplicate metadata aborts.
    dup = raw.duplicated(["slug", "shortCode"], keep=False)
    checks["duplicate_post_rows"] = int(dup.sum())
    meta = ["timestamp", "type", "likes", "comments", "video_plays"]
    conflicts = raw[dup].groupby(["slug", "shortCode"])[meta].nunique(dropna=False).gt(1).any(axis=1).sum()
    checks["conflicting_duplicates"] = int(conflicts)
    if conflicts:
        fail("duplicate posts with conflicting metadata")
    posts = raw.drop_duplicates(["slug", "shortCode"]).copy()
    checks["unique_posts"] = len(posts)
    checks["video_views_non_missing"] = int(posts["video_views"].notna().sum())

    posts["is_video"] = (posts["type"] == "Video").astype(int)
    posts["log1p_likes"] = np.log1p(posts["likes"])
    g = posts.groupby(["slug", "month"])
    monthly = g.agg(
        n_posts_full=("shortCode", "size"),
        n_video_posts=("is_video", "sum"),
        n_collab_posts=("is_collab", "sum"),
        n_posts_like_observed=("likes", "count"),
        n_posts_comment_observed=("comments", "count"),
        mean_likes_observed=("likes", "mean"),
        median_likes_observed=("likes", "median"),
        mean_log1p_likes_observed=("log1p_likes", "mean"),
        mean_comments_observed=("comments", "mean"),
        median_comments_observed=("comments", "median"),
        first_post_timestamp=("_ts", "min"),
        last_post_timestamp=("_ts", "max"),
    ).reset_index()
    monthly["share_video_posts"] = monthly["n_video_posts"] / monthly["n_posts_full"]
    monthly["mean_hashtags"] = g["n_hashtags"].mean().to_numpy()

    months = [str(m) for m in pd.period_range(args.first_month, args.last_month, freq="M")]
    outside = sorted(set(posts["month"]) - set(months))
    if outside:
        fail(f"posts outside {args.first_month}..{args.last_month}: {outside}")
    grid = pd.MultiIndex.from_product([sorted(brands["slug"]), months], names=["slug", "month"]).to_frame(index=False)
    out = grid.merge(monthly, on=["slug", "month"], how="left", validate="one_to_one")
    first_seen = posts.groupby("slug")["month"].min()
    out["month_is_partial"] = (out["month"] == args.last_month).astype(np.int8)
    has = out["n_posts_full"].notna()
    out["coverage_status"] = np.select(
        [has & (out["month_is_partial"] == 1), has,
         out["month"] < out["slug"].map(first_seen).fillna("9999-99")],
        ["observed_partial_month", "observed", "before_first_observed_post"],
        default="no_post_in_export_unverified")
    for col in ["n_posts_full", "n_video_posts", "n_collab_posts", "n_posts_like_observed", "n_posts_comment_observed"]:
        out[col] = out[col].astype("Int32")  # NA (not 0) where the export has no post
    for col in ["first_post_timestamp", "last_post_timestamp"]:
        out[col] = out[col].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    order = ["slug", "month", "coverage_status", "month_is_partial", "n_posts_full", "n_video_posts",
             "share_video_posts", "n_collab_posts", "mean_hashtags", "n_posts_like_observed",
             "mean_likes_observed", "median_likes_observed", "mean_log1p_likes_observed",
             "n_posts_comment_observed", "mean_comments_observed", "median_comments_observed",
             "first_post_timestamp", "last_post_timestamp"]
    out = out[order].sort_values(["slug", "month"]).reset_index(drop=True)

    # Checks
    if out.duplicated(["slug", "month"]).any():
        fail("duplicate slug-month rows")
    if int(out["n_posts_full"].sum()) != len(posts):
        fail("monthly post counts do not sum to unique posts")
    if (out["n_posts_like_observed"] > out["n_posts_full"]).any():
        fail("like coverage exceeds post count")
    checks.update(
        output_rows=len(out), brands=int(out["slug"].nunique()), months=f"{months[0]} to {months[-1]}",
        sum_n_posts_full=int(out["n_posts_full"].sum()),
        posts_missing_likes=int(posts["likes"].isna().sum()),
        video_posts=int(posts["is_video"].sum()),
        video_posts_with_plays=int(posts.loc[posts["is_video"] == 1, "video_plays"].notna().sum()),
        coverage_status_counts=out["coverage_status"].value_counts().to_dict(),
        months_without_posts={s: g["month"].tolist() for s, g in
                              out[out["n_posts_full"].isna()].groupby("slug")},
        latest_post_timestamp=posts["_ts"].max().strftime("%Y-%m-%dT%H:%M:%SZ"),
        snapshot_date=args.snapshot_date,
    )

    # Cross-check against C's image coverage: sampled-image posts are a subset of export posts.
    cov_path = Path("outputs/images/sample_coverage.csv")
    if args.posts.name == "post_engagement.csv" and cov_path.exists():
        cov = pd.read_csv(cov_path, dtype={"slug": str, "month": str})
        both = cov.merge(out[["slug", "month", "n_posts_full"]], on=["slug", "month"])
        exceed = both[both["eligible_posts"] > both["n_posts_full"].fillna(0)]
        checks["brand_months_where_image_posts_exceed_export_posts"] = len(exceed)
        checks["image_eligible_posts_total"] = int(cov["eligible_posts"].sum())
        sample = pd.read_csv("outputs/images/sample_manifest.csv", dtype=str)
        key = set(zip(posts["slug"], posts["shortCode"]))
        checks["sampled_posts_found_in_export"] = int(sum((s, c) in key for s, c in zip(sample["slug"], sample["shortCode"])))
        checks["sampled_posts_total"] = len(sample)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.output_dir / "monthly_post_activity.csv"
    out.to_csv(csv_path, index=False, lineterminator="\n", float_format="%.6g")
    checks["output_sha256"] = sha256(csv_path)
    checks["input_sha256"] = sha256(args.posts)
    (args.output_dir / "post_activity_checks.json").write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
