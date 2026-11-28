"""Join frozen-sample CLIP, YOLO and OCR per-image features and aggregate to slug x month.

Workstream D. The frozen sample manifest is the only image list. Each per-image
feature table is left-joined one-to-one on ``image_id``; a missing model result
stays missing (NaN) and is never converted into a zero. Monthly rows cover the
complete slug x month grid in C's coverage table, so brand-months without any
sampled image remain explicit rows with ``n_images = 0`` and NaN features.

No PCA, scaling, imputation or any other fitted transform is applied here.

Example (30-brand core run, from the repository root)::

    python src/images/build_monthly_features.py

Example (A's new-brand rerun)::

    python src/images/build_monthly_features.py \
        --input-dir outputs/new_brands/images --output-dir outputs/new_brands/images \
        --brands new_brands.csv
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SAMPLE_COLUMNS = ["image_id", "file", "handle", "slug", "shortCode", "slide", "timestamp", "month"]
OCR_REQUIRED = ["ocr_has_text", "ocr_n_regions", "ocr_n_chars", "ocr_has_brand_mention"]
MODELS = ("clip", "yolo", "ocr")
# Origins used by the locked B/E protocol; only used for the availability report.
DEFAULT_ORIGINS = ("2025-01", "2026-07")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while chunk := stream.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def fail(message):
    raise SystemExit(f"INTEGRATION CHECK FAILED: {message}")


def month_range(start, end):
    return [str(p) for p in pd.period_range(start, end, freq="M")]


def load_sample(path, brands):
    sample = pd.read_csv(path, dtype=str, keep_default_na=False)
    if sample.columns.tolist() != SAMPLE_COLUMNS:
        fail(f"sample columns {sample.columns.tolist()} != {SAMPLE_COLUMNS}")
    if sample.empty or sample["image_id"].duplicated().any():
        fail("sample image_id values must be non-empty and unique")
    if not sample["image_id"].equals(sample["file"]):
        fail("image_id must equal file for every sample row")
    if sample.duplicated(["slug", "month", "shortCode"]).any():
        fail("a post appears more than once within a brand-month")
    handle_of = dict(zip(brands["slug"], brands["instagram_handle"]))
    unknown = sorted(set(sample["slug"]) - set(handle_of))
    if unknown:
        fail(f"sample slugs not in brands file: {unknown}")
    wrong_handle = sample[sample["handle"] != sample["slug"].map(handle_of)]
    if len(wrong_handle):
        fail(f"{len(wrong_handle)} rows have a handle that does not match brands file")
    stamps = pd.to_datetime(sample["timestamp"], utc=True, errors="coerce")
    if stamps.isna().any():
        fail("unparseable timestamps in sample")
    derived = stamps.dt.tz_localize(None).dt.to_period("M").astype(str)
    if not derived.equals(sample["month"]):
        fail("sample month differs from UTC month of timestamp")
    sample["_ts"] = stamps
    return sample


def load_features(path, name, sample_ids):
    table = pd.read_parquet(path)
    if "image_id" not in table.columns:
        fail(f"{name}: no image_id column")
    if table["image_id"].duplicated().any():
        fail(f"{name}: duplicated image_id values")
    ids = set(table["image_id"])
    extra = ids - sample_ids
    if extra:
        fail(f"{name}: {len(extra)} image_ids are not in the frozen sample")
    numeric = table.drop(columns="image_id")
    non_numeric = [c for c in numeric.columns if not pd.api.types.is_numeric_dtype(numeric[c])]
    if non_numeric:
        fail(f"{name}: non-numeric feature columns {non_numeric}")
    if not np.isfinite(numeric.to_numpy(dtype=float)).all():
        fail(f"{name}: non-finite feature values")
    return table, sorted(sample_ids - ids)


def build(args):
    brands = pd.read_csv(args.brands, dtype=str, keep_default_na=False)
    brand_name = dict(zip(brands["slug"], brands["brand_name"]))
    sample = load_sample(args.input_dir / "sample_manifest.csv", brands)
    coverage = pd.read_csv(args.input_dir / "sample_coverage.csv", dtype={"slug": str, "month": str})
    sample_ids = set(sample["image_id"])

    tables, missing_ids, feature_cols = {}, {}, {}
    paths = {"clip": args.input_dir / "clip_features.parquet",
             "yolo": args.input_dir / "yolo_features.parquet",
             "ocr": args.ocr if args.ocr else args.output_dir / "ocr_features.parquet"}
    for name in MODELS:
        tables[name], missing_ids[name] = load_features(paths[name], name, sample_ids)
        feature_cols[name] = [c for c in tables[name].columns if c != "image_id"]
    clip_dims = [c for c in feature_cols["clip"] if c.startswith("clip_") and not c.startswith("clip_sem_")]
    clip_sem = [c for c in feature_cols["clip"] if c.startswith("clip_sem_")]
    if len(clip_dims) != 512 or len(clip_sem) != 8:
        fail(f"expected 512 CLIP dims and 8 clip_sem_* fields, got {len(clip_dims)} and {len(clip_sem)}")
    if not all(c.startswith("yolo_") for c in feature_cols["yolo"]) or "yolo_n_detections" not in feature_cols["yolo"]:
        fail("unexpected YOLO columns")
    absent = [c for c in OCR_REQUIRED if c not in feature_cols["ocr"]]
    if absent:
        fail(f"OCR table lacks required columns {absent}")
    overlap = set(feature_cols["clip"]) & set(feature_cols["yolo"]) | \
        (set(feature_cols["clip"]) | set(feature_cols["yolo"])) & set(feature_cols["ocr"])
    if overlap:
        fail(f"feature column names collide across models: {sorted(overlap)}")

    # One-to-one left joins from the frozen sample; indicator columns mark model availability.
    merged = sample.copy()
    for name in MODELS:
        flagged = tables[name].assign(**{f"_{name}_ok": 1})
        merged = merged.merge(flagged, on="image_id", how="left", validate="one_to_one")
        merged[f"_{name}_ok"] = merged[f"_{name}_ok"].fillna(0).astype(int)
        # Aggregate in float64 so means are not rounded to the float32 storage precision.
        merged[feature_cols[name]] = merged[feature_cols[name]].astype(np.float64)
    if len(merged) != len(sample) or merged["image_id"].duplicated().any():
        fail("join changed the number of image rows")
    for name in MODELS:
        ok = merged[f"_{name}_ok"] == 1
        if merged.loc[ok, feature_cols[name]].isna().any().any():
            fail(f"{name}: NaN inside a joined row")
        if merged.loc[~ok, feature_cols[name]].notna().any().any():
            fail(f"{name}: values present on an unjoined row")

    # Full brand-month grid taken from C's coverage table; must be complete and contiguous.
    grid = coverage[["slug", "month"]].copy()
    if grid.duplicated().any():
        fail("coverage grid has duplicate slug-month rows")
    months = month_range(grid["month"].min(), grid["month"].max())
    expected = pd.MultiIndex.from_product([sorted(grid["slug"].unique()), months], names=["slug", "month"])
    if set(map(tuple, grid.to_numpy())) != set(expected):
        fail("coverage grid is not the complete slug x month product")
    if set(grid["slug"]) != set(sample["slug"]) or not set(sample["slug"]) <= set(brand_name):
        fail("coverage slugs differ from sample slugs")
    keys = ["slug", "month"]
    if not set(map(tuple, sample[keys].drop_duplicates().to_numpy())) <= set(expected):
        fail("sample contains months outside the coverage grid")

    grouped = merged.groupby(keys, sort=True)
    monthly = pd.DataFrame(index=expected).reset_index()
    counts = grouped.agg(n_images=("image_id", "size"), n_posts=("shortCode", "nunique"),
                         first_image_timestamp=("_ts", "min"), last_image_timestamp=("_ts", "max"),
                         **{f"n_images_{name}": (f"_{name}_ok", "sum") for name in MODELS}).reset_index()
    monthly = monthly.merge(counts, on=keys, how="left", validate="one_to_one")
    for col in ["n_images", "n_posts", *[f"n_images_{name}" for name in MODELS]]:
        monthly[col] = monthly[col].fillna(0).astype(np.int32)
    if not (monthly["n_images"] == monthly["n_posts"]).all():
        fail("n_images differs from the number of distinct posts in some brand-month")
    monthly["image_data_available"] = (monthly["n_images"] > 0).astype(np.int8)
    for name in MODELS:
        monthly[f"{name}_available"] = (monthly[f"n_images_{name}"] > 0).astype(np.int8)
    monthly["month_is_partial"] = monthly["month"].isin(args.partial_month).astype(np.int8)
    source = coverage.rename(columns={"valid_images": "source_valid_images",
                                      "eligible_posts": "source_eligible_posts"})
    monthly = monthly.merge(source[keys + ["source_valid_images", "source_eligible_posts"]],
                            on=keys, how="left", validate="one_to_one")

    # Means over valid images only (pandas mean skips the NaN of a missing model result).
    for name in MODELS:
        cols = feature_cols[name]
        means = merged[merged[f"_{name}_ok"] == 1].groupby(keys)[cols].mean().reset_index()
        monthly = monthly.merge(means, on=keys, how="left", validate="one_to_one")
    monthly = monthly.drop(columns=["n_posts"])

    meta_cols = ["slug", "month", "n_images", "n_images_clip", "n_images_yolo", "n_images_ocr",
                 "image_data_available", "clip_available", "yolo_available", "ocr_available",
                 "month_is_partial", "source_valid_images", "source_eligible_posts",
                 "first_image_timestamp", "last_image_timestamp"]
    all_features = [c for name in MODELS for c in feature_cols[name]]
    monthly = monthly[meta_cols + all_features].sort_values(keys).reset_index(drop=True)
    for col in ["first_image_timestamp", "last_image_timestamp"]:
        monthly[col] = monthly[col].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return dict(brands=brands, sample=sample, coverage=coverage, merged=merged, monthly=monthly,
                tables=tables, missing_ids=missing_ids, feature_cols=feature_cols, months=months,
                clip_dims=clip_dims, clip_sem=clip_sem, paths=paths)


def verify(state, args):
    """Post-build checks; every failure aborts before any output is written."""
    s, merged, monthly, coverage = state["sample"], state["merged"], state["monthly"], state["coverage"]
    fc = state["feature_cols"]
    keys = ["slug", "month"]
    checks = {}
    checks["sample_rows"] = len(s)
    checks["sample_brands"] = int(s["slug"].nunique())
    checks["grid_rows"] = len(monthly)
    checks["grid_months"] = f"{state['months'][0]} to {state['months'][-1]} ({len(state['months'])})"
    if monthly.duplicated(keys).any():
        fail("duplicate slug-month rows in output")
    if int(monthly["n_images"].sum()) != len(s):
        fail("sum of n_images differs from sample rows")
    checks["sum_n_images"] = int(monthly["n_images"].sum())
    for name in MODELS:
        checks[f"{name}_rows"] = len(state["tables"][name])
        checks[f"{name}_missing_image_ids"] = len(state["missing_ids"][name])
        checks[f"{name}_feature_columns"] = len(fc[name])

    cov = coverage.merge(monthly[keys + ["n_images"]], on=keys, validate="one_to_one")
    if not (cov["selected_images"] == cov["n_images"]).all():
        fail("n_images differs from C's coverage selected_images")
    if not ((cov["missing_month"] == 1) == (cov["n_images"] == 0)).all():
        fail("missing months differ from C's coverage table")
    missing = monthly.loc[monthly["n_images"] == 0, keys]
    checks["missing_brand_months"] = len(missing)
    checks["missing_brand_month_list"] = {slug: g["month"].tolist() for slug, g in missing.groupby("slug")}

    for name in MODELS:
        has = monthly[f"n_images_{name}"] > 0
        block = monthly[fc[name]]
        if block[has].isna().any().any() or block[~has].notna().any().any():
            fail(f"{name}: NaN pattern does not match availability")
    checks["nan_only_where_no_valid_images"] = True

    # Point-in-time validity: every aggregated image was published inside its own month,
    # so a feature for month m uses only images published by the end of m.
    start = pd.to_datetime(merged["month"] + "-01", utc=True)
    end = start + pd.offsets.MonthBegin(1)
    if not ((merged["_ts"] >= start) & (merged["_ts"] < end)).all():
        fail("an image timestamp lies outside its assigned month")
    checks["all_images_within_assigned_month"] = True
    checks["latest_image_timestamp"] = merged["_ts"].max().strftime("%Y-%m-%dT%H:%M:%SZ")

    # Origin-window availability report for t-2..t (images all published by end of t).
    first, last = args.origins
    origin_rows = []
    by_key = monthly.set_index(keys)
    for slug in sorted(monthly["slug"].unique()):
        for origin in month_range(first, last):
            window = month_range(str(pd.Period(origin) - 2), origin)
            window = [m for m in window if (slug, m) in by_key.index]
            if len(window) < 3:
                continue
            rows = by_key.loc[[(slug, m) for m in window]]
            last_ts = pd.to_datetime(rows["last_image_timestamp"], utc=True).max()
            origin_end = pd.Timestamp(origin + "-01", tz="UTC") + pd.offsets.MonthBegin(1)
            origin_rows.append(dict(slug=slug, origin_month=origin,
                                    current_month_available=int(rows["n_images"].iloc[-1] > 0),
                                    months_with_images_t2_t=int((rows["n_images"] > 0).sum()),
                                    n_images_t2_t=int(rows["n_images"].sum()),
                                    latest_image_timestamp_t2_t=None if pd.isna(last_ts)
                                    else last_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                    all_images_published_by_origin_end=bool(pd.isna(last_ts) or last_ts < origin_end)))
    origins = pd.DataFrame(origin_rows)
    if len(origins) and not origins["all_images_published_by_origin_end"].all():
        fail("an origin window contains an image published after the origin month")
    checks["origin_rows"] = len(origins)
    if len(origins):
        checks["origin_rows_full_3_month_window"] = int((origins["months_with_images_t2_t"] == 3).sum())
        checks["origin_rows_current_month_missing"] = int((origins["current_month_available"] == 0).sum())
        checks["origin_rows_no_images_in_window"] = int((origins["months_with_images_t2_t"] == 0).sum())
        incomplete = origins[origins["months_with_images_t2_t"] < 3]
        checks["origin_rows_incomplete_window_list"] = [
            f"{r.slug} {r.origin_month} ({r.months_with_images_t2_t}/3 months)" for r in incomplete.itertuples()]

    # Independent recomputation: per-image tables (not the merged frame) -> numpy mean.
    rng = np.random.default_rng(42)
    available = monthly[monthly["n_images"] > 0].reset_index(drop=True)
    picks = available.iloc[rng.choice(len(available), size=min(25, len(available)), replace=False)]
    max_err = 0.0
    for row in picks.itertuples(index=False):
        ids = s.loc[(s["slug"] == row.slug) & (s["month"] == row.month), "image_id"]
        target = monthly[(monthly["slug"] == row.slug) & (monthly["month"] == row.month)]
        for name in MODELS:
            table = state["tables"][name].set_index("image_id")
            vals = table.loc[table.index.intersection(ids), fc[name]].to_numpy(dtype=np.float64)
            err = np.abs(vals.mean(axis=0) - target[fc[name]].to_numpy(dtype=np.float64)[0]).max()
            max_err = max(max_err, float(err))
    if max_err > 1e-9:
        fail(f"recomputed means differ from output by {max_err}")
    checks["recompute_brand_months"] = len(picks)
    checks["recompute_max_abs_error"] = max_err

    feature_block = monthly[[c for name in MODELS for c in fc[name]]]
    vals = feature_block.to_numpy(dtype=float)
    if not np.isfinite(vals[~np.isnan(vals)]).all():
        fail("non-finite monthly feature values")
    ocr_rate = monthly[["ocr_has_text", "ocr_has_brand_mention"]]
    if ((ocr_rate < 0) | (ocr_rate > 1)).any().any():
        fail("OCR rate features outside [0, 1]")
    checks["output_columns"] = monthly.shape[1]
    checks["partial_months_flagged"] = sorted(monthly.loc[monthly["month_is_partial"] == 1, "month"].unique().tolist())
    return checks, origins


def write_markdown(path, checks, state, args, digests):
    lines = ["# D — integration checks (generated)", "",
             "Generated by `src/images/build_monthly_features.py`; do not edit by hand. "
             "Every check below is an assertion: the script aborts without writing outputs if any fails.", "",
             "## Inputs", "", "| Input | Path | SHA-256 |", "| --- | --- | --- |"]
    for label, p in digests["inputs"].items():
        lines.append(f"| {label} | `{p[0]}` | `{p[1]}` |")
    lines += ["", "## Results", "", "| Check | Result |", "| --- | --- |"]
    rows = [
        ("Frozen sample rows (images = distinct posts)", checks["sample_rows"]),
        ("Brands", checks["sample_brands"]),
        ("CLIP / YOLO / OCR per-image rows", f"{checks['clip_rows']} / {checks['yolo_rows']} / {checks['ocr_rows']}"),
        ("Sample images missing a CLIP / YOLO / OCR result",
         f"{checks['clip_missing_image_ids']} / {checks['yolo_missing_image_ids']} / {checks['ocr_missing_image_ids']}"),
        ("Feature table image_ids not in the sample", "0 (asserted)"),
        ("Duplicate image_id in any table", "0 (asserted)"),
        ("Join type", "left join from sample, `validate='one_to_one'`, row count unchanged"),
        ("Monthly grid", f"{checks['grid_rows']} rows; months {checks['grid_months']}"),
        ("Duplicate slug-month rows", "0 (asserted)"),
        ("Sum of `n_images` over grid", checks["sum_n_images"]),
        ("`n_images` equals C's `selected_images` for every brand-month", "yes (asserted)"),
        ("Brand-months with no sampled image (kept as rows, features NaN)", checks["missing_brand_months"]),
        ("Feature NaN exactly where a model has no valid image", "yes (asserted)"),
        ("Every image timestamp inside its assigned UTC month", "yes (asserted)"),
        ("Latest aggregated image timestamp", checks["latest_image_timestamp"]),
        ("Partial months flagged `month_is_partial = 1`", ", ".join(checks["partial_months_flagged"]) or "none"),
        ("Brand-months independently recomputed (numpy, from per-image tables)", checks["recompute_brand_months"]),
        ("Max abs error of recomputed means", f"{checks['recompute_max_abs_error']:.3g}"),
        ("Output columns", checks["output_columns"]),
    ]
    lines += [f"| {k} | {v} |" for k, v in rows]
    lines += ["", "## Missing brand-months", "", "| slug | months without a sampled image |", "| --- | --- |"]
    for slug, months in checks["missing_brand_month_list"].items():
        lines.append(f"| {slug} | {', '.join(months)} |")
    if checks.get("origin_rows"):
        lines += ["", f"## Forecast-origin image availability ({args.origins[0]} to {args.origins[1]})", "",
                  "`origin_image_availability.csv` lists, for each slug and origin month t, how many of the "
                  "three months t-2..t have sampled images and the latest image timestamp in that window. "
                  "All images in every window were published before the end of t (asserted). "
                  "This is a reporting aid only: E decides missing-window handling inside its own folds.", "",
                  "| Check | Result |", "| --- | --- |",
                  f"| Brand-origin rows | {checks['origin_rows']} |",
                  f"| Rows with images in all of t-2, t-1, t | {checks['origin_rows_full_3_month_window']} |",
                  f"| Rows whose origin month t itself has no image | {checks['origin_rows_current_month_missing']} |",
                  f"| Rows with no image in t-2..t | {checks['origin_rows_no_images_in_window']} |", "",
                  "Rows with an incomplete t-2..t window: " +
                  ("; ".join(checks["origin_rows_incomplete_window_list"]) or "none") + "."]
    lines += ["", "## Outputs", "", "| Output | SHA-256 |", "| --- | --- |"]
    for p, h in digests["outputs"].items():
        lines.append(f"| `{p}` | `{h}` |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_dictionary(path, state, ocr_run):
    fc = state["feature_cols"]
    yolo_classes = [c for c in fc["yolo"] if c != "yolo_n_detections"]
    ocr_desc = {
        "ocr_has_text": "1 if at least one retained OCR region, else 0",
        "ocr_n_regions": "number of retained OCR text regions",
        "ocr_n_chars": "non-whitespace characters across retained regions",
        "ocr_has_brand_mention": "1 if the normalised brand_name occurs as a whole-word phrase in the "
                                 "normalised, space-joined retained text, else 0",
        "ocr_n_regions_all": "number of OCR regions before the confidence/alphanumeric filter (sensitivity only)",
        "ocr_text_area_share": "sum of retained-region quadrilateral areas / image area, clipped to [0, 1]",
    }
    min_conf = ocr_run.get("min_confidence", "see ocr_notes.md")
    lines = [
        "# D — feature dictionary", "",
        "Generated by `src/images/build_monthly_features.py` from the actual output columns.", "",
        "## 1. Per-image OCR table — `ocr_features.parquet`", "",
        "One row per `image_id` of the frozen `sample_manifest.csv`, same row order. "
        f"A region is **retained** when its EasyOCR recognition confidence is >= {min_conf} and its text "
        "contains at least one letter or digit. No transcribed text is stored in this table.", "",
        "| Column | Type | Definition |", "| --- | --- | --- |",
        "| `image_id` | string | equals the sample manifest `file` path (join key) |"]
    for col in fc["ocr"]:
        dtype = str(state["tables"]["ocr"][col].dtype)
        lines.append(f"| `{col}` | {dtype} | {ocr_desc.get(col, '')} |")
    lines += [
        "", "Brand normalisation: Unicode NFKD, accents dropped, case-folded, every non-alphanumeric "
        "character (including `&`) replaced by a space, whitespace collapsed; e.g. `Bang & Olufsen` -> "
        "`bang olufsen`. Matching uses the full `brand_name` from the brands file of the run.", "",
        "## 2. Monthly table — `monthly_image_features.parquet`", "",
        "One row per `slug` x `month` over C's full coverage grid "
        f"({len(state['monthly'])} rows). Features are **arithmetic means over the valid sampled images of "
        "that brand-month** (the per-image values above and C's per-image CLIP/YOLO values). "
        "Brand-months with no valid image keep the row with **NaN features**; they are not zero. "
        "No PCA, scaling or imputation has been fitted.", "",
        "| Column(s) | Type | Definition |", "| --- | --- | --- |",
        "| `slug` | string | brand key from the brands file |",
        "| `month` | string | UTC calendar month `YYYY-MM` of the post timestamp |",
        "| `n_images` | int32 | sampled images (= distinct posts, one first slide each, at most 10) |",
        "| `n_images_clip`, `n_images_yolo`, `n_images_ocr` | int32 | images with a valid result from each model |",
        "| `image_data_available` | int8 | 1 if `n_images > 0`; 0 means missing month (not zero content) |",
        "| `clip_available`, `yolo_available`, `ocr_available` | int8 | 1 if that model has >= 1 valid image |",
        "| `month_is_partial` | int8 | 1 for an incomplete collection month (2026-11 snapshot); do not treat as a complete month |",
        "| `source_valid_images` | int | all readable images of the brand-month in A's download (from C's coverage) |",
        "| `source_eligible_posts` | int | distinct posts with an eligible image before the 10-post cap (from C's coverage) |",
        "| `first_image_timestamp`, `last_image_timestamp` | string (UTC ISO) | publication-time range of the sampled images |",
        f"| `clip_000` ... `clip_511` | float64 | mean of the {len(state['clip_dims'])} raw (un-normalised) CLIP ViT-B/32 projected image-embedding dimensions |",
    ]
    for col in state["clip_sem"]:
        lines.append(f"| `{col}` | float64 | mean CLIP image-text cosine similarity for C's fixed prompt (not a probability) |")
    lines += [
        "| `yolo_n_detections` | float64 | mean number of YOLO11n detections per image (conf 0.25) |",
        f"| `yolo_<class>_count` ({len(yolo_classes)} COCO classes) | float64 | mean detections of that class per image; "
        f"classes: {', '.join(c[5:-6] for c in yolo_classes)} |",
        "| `ocr_has_text` | float64 | share of images with retained text |",
        "| `ocr_has_brand_mention` | float64 | share of images whose OCR text contains the brand name |",
        "| `ocr_n_regions`, `ocr_n_chars`, `ocr_n_regions_all`, `ocr_text_area_share` | float64 | mean of the per-image value |",
        "", "## 3. Use in forecasting (E)", "",
        "- At origin t use months <= t only; the default history is t-2..t. `origin_image_availability.csv` "
        "reports which windows are complete.",
        "- Weight or summarise the t-2..t window explicitly when months are missing; impute, scale or fit PCA "
        "**inside each training fold only**.",
        "- `clip_visual_change` (E) should use the raw `clip_000..clip_511` monthly means, L2-normalised for the cosine.",
        "- These values describe the capped sample of official-account images, not all Instagram content.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input-dir", type=Path, default=Path("outputs/images"),
                        help="folder with sample_manifest.csv, sample_coverage.csv, clip/yolo_features.parquet")
    parser.add_argument("--ocr", type=Path, help="OCR table (default: <output-dir>/ocr_features.parquet)")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/images"))
    parser.add_argument("--brands", type=Path, default=Path("brands.csv"))
    parser.add_argument("--partial-month", nargs="*", default=["2026-11"],
                        help="months flagged month_is_partial=1 (incomplete collection snapshot)")
    parser.add_argument("--origins", nargs=2, default=list(DEFAULT_ORIGINS), metavar=("FIRST", "LAST"),
                        help="origin months for the availability report")
    args = parser.parse_args()

    state = build(args)
    checks, origins = verify(state, args)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_monthly = args.output_dir / "monthly_image_features.parquet"
    tmp = out_monthly.with_suffix(".tmp.parquet")
    state["monthly"].to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(out_monthly)
    out_origins = args.output_dir / "origin_image_availability.csv"
    origins.to_csv(out_origins, index=False, lineterminator="\n")

    ocr_run_path = state["paths"]["ocr"].parent / "ocr_run.json"
    ocr_run = json.loads(ocr_run_path.read_text(encoding="utf-8")) if ocr_run_path.exists() else {}
    input_paths = {"sample_manifest.csv": args.input_dir / "sample_manifest.csv",
                   "sample_coverage.csv": args.input_dir / "sample_coverage.csv",
                   "clip_features.parquet": state["paths"]["clip"],
                   "yolo_features.parquet": state["paths"]["yolo"],
                   "ocr_features.parquet": state["paths"]["ocr"],
                   "brands": args.brands}
    digests = {"inputs": {k: (Path(v).as_posix(), sha256(v)) for k, v in input_paths.items()},
               "outputs": {p.as_posix(): sha256(p) for p in [out_monthly, out_origins]}}
    write_dictionary(args.output_dir / "feature_dictionary.md", state, ocr_run)
    write_markdown(args.output_dir / "integration_checks.md", checks, state, args, digests)
    report = dict(checks=checks, inputs={k: v[1] for k, v in digests["inputs"].items()},
                  outputs=digests["outputs"], python=sys.version.split()[0],
                  pandas=pd.__version__, numpy=np.__version__)
    (args.output_dir / "integration_checks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in checks.items() if not k.endswith("_list")}, indent=2))


if __name__ == "__main__":
    main()
