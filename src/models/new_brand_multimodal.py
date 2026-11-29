"""Part E — out-of-brand generalisation on the four candidate brands.

This is a SEPARATE analysis from the 30-brand ablation ladder. Candidate brands
never enter training, tuning, PCA fitting or hyperparameter selection.

Design (per review, 29 Nov)
  * Features are built with the same definitions as the 30-brand panel, by
    importing the shared builder from e_common.
  * May–July 2026: every arm is fitted on the original matched-history training
    block (2025-01..2026-02, 420 rows) with its hyperparameters taken from the
    30-brand purged CV, then applied to the candidates. This keeps the
    comparison with the 30-brand locked test honest.
  * 2026-10: the forward target needs Nov 2026–Jan 2027, which is not observed,
    so every arm is refitted on all 30-brand labels observable by end-October
    (u + 3 <= 2026-10) and only predictions are published.
  * Observed candidate targets use Part B's frozen formula:
        log1p(mean(GT[t+1..t+3])) - log1p(mean(GT[t-2..t]))
    with the arithmetic mean taken before the log.

    python src/models/new_brand_multimodal.py
"""

import io
import os
import re
import zipfile

import numpy as np
import pandas as pd

from e_common import build_panel_rows, build_model_pipeline, load_trends, shift

OUT = "outputs/models"
PANEL = f"{OUT}/panel.parquet"
COMPARISON = f"{OUT}/model_comparison.csv"
BRANDS = "new_brands.csv"
TRENDS_ZIP = "Google Trends New Brands.zip"
NB_IMAGES = "outputs/new_brands/images/monthly_image_features.parquet"
TRAIN_TRENDS = "outputs/trends/trends_monthly.csv"

BACKTEST_ORIGINS = ["2026-05", "2026-06", "2026-07"]
LATEST_ORIGIN = "2026-10"
ORIGINS = BACKTEST_ORIGINS + [LATEST_ORIGIN]

# Arms to score. The hyperparameters come from the 30-brand CV, not from here.
ARM_BLOCKS = {
    "trends_only": ("trend",),
    "trends_clip": ("trend", "clip"),
    "trends_clip_yolo": ("trend", "clip", "yolo"),
    "trends_clip_yolo_ocr": ("trend", "clip", "yolo", "ocr"),
    "trends_semantic": ("trend", "sem", "change"),
    "image_only": ("clip", "yolo", "ocr"),
}

# ---------------------------------------------------------------- inputs ----
panel = pd.read_parquet(PANEL)
comp = pd.read_csv(COMPARISON).set_index("model")
new = pd.read_csv(BRANDS)
nb_images = pd.read_parquet(NB_IMAGES)
nb_images["month"] = nb_images["month"].astype(str)

CLIP = sorted(c for c in panel.columns if re.fullmatch(r"clip_\d{3}", c))
SEM = sorted(c for c in panel.columns if c.startswith("clip_sem_"))
YOLO = sorted(c for c in panel.columns if c.startswith("yolo_"))
OCR = sorted(c for c in panel.columns if c.startswith("ocr_"))
CHANGE = ["clip_visual_change"]
BLOCKS = {"clip": CLIP, "sem": SEM, "yolo": YOLO, "ocr": OCR}

KNOWN = set(panel["slug"])
assert not (set(new["slug"]) & KNOWN), "candidate brand found in training panel"

# ---------------------------------------------- candidate trends and target --
def load_series(member: str) -> pd.Series:
    with zipfile.ZipFile(TRENDS_ZIP) as z:
        d = pd.read_csv(io.BytesIO(z.read(member)))
    d["month"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m")
    return d.set_index("month")["value"].sort_index().astype(float)


series = {r.slug: load_series(str(r.trends_file)) for r in new.itertuples(index=False)}
nb_wide = pd.DataFrame(series).T.sort_index()


def observed_target(slug: str, t: str):
    """Part B's target, or (nan, reason) when a required month is missing."""
    need = [shift(t, -2), shift(t, -1), t, shift(t, 1), shift(t, 2), shift(t, 3)]
    s = series[slug]
    missing = [m for m in need if m not in s.index or not np.isfinite(s.get(m, np.nan))]
    if missing:
        return np.nan, "missing months: " + ",".join(missing)
    past = np.mean([s[m] for m in need[:3]])
    future = np.mean([s[m] for m in need[3:]])
    return float(np.log1p(future) - np.log1p(past)), "observed"


targets = pd.DataFrame([{"slug": s, "origin_month": t, "target_growth": np.nan,
                         "split": "external"}
                        for s in new["slug"] for t in ORIGINS])

nb_panel = build_panel_rows(targets, nb_wide, nb_images, BLOCKS)
nb_panel["brand_name"] = nb_panel["slug"].map(dict(zip(new.slug, new.brand_name)))
assert len(nb_panel) == 16, len(nb_panel)

# ------------------------------------------------------------- prediction ---
train_matched = panel[panel.split == "train"]          # 420 rows, Jan 2025..Feb 2026
train_oct = panel[panel["origin_month"].astype(str).apply(
    lambda u: shift(u, 3) <= LATEST_ORIGIN)]           # every label observed by Oct

rows = []
for arm, groups in ARM_BLOCKS.items():
    if arm not in comp.index:
        continue
    n_pca = int(comp.loc[arm, "pca_components"]) if np.isfinite(comp.loc[arm, "pca_components"]) else 0
    alpha = float(comp.loc[arm, "alpha"])
    cols = []
    for g in groups:
        cols += {"trend": ["lag_0", "lag_1", "lag_2", "roll3", "roll6",
                           "growth_1", "growth_2", "growth_3"],
                 "change": CHANGE}.get(g, BLOCKS.get(g, []))
    pca_cols = CLIP if "clip" in groups else []

    for origin_set, train in (("matched_420", train_matched),
                              ("updated_oct", train_oct)):
        origins = BACKTEST_ORIGINS if origin_set == "matched_420" else [LATEST_ORIGIN]
        pipe = build_model_pipeline(cols, pca_cols, n_pca, alpha)
        pipe.fit(train[cols], train["target_growth"].astype(float))
        for o in origins:
            sub = nb_panel[nb_panel.origin_month == o]
            pred = pipe.predict(sub[cols])
            for (_, r), p in zip(sub.iterrows(), pred):
                y_true, status = (observed_target(r.slug, o)
                                  if origin_set == "matched_420" else (np.nan, "no observed future window"))
                rows.append({
                    "slug": r.slug, "brand_name": r.brand_name, "forecast_origin": o,
                    "model": arm, "fit": origin_set, "y_pred": float(p),
                    "y_true": y_true, "abs_error": abs(y_true - float(p)) if np.isfinite(y_true) else np.nan,
                    "status": status, "n_train_rows": int(len(train)),
                })

# No-training comparator: always predict zero future growth.
# This reference is separate from the six fitted image/Trends arms.
for _, r in nb_panel.iterrows():
    o = str(r["origin_month"])
    truth, status = (observed_target(r.slug, o) if o in BACKTEST_ORIGINS
                     else (np.nan, "no observed future window"))
    rows.append({
        "slug": r.slug, "brand_name": r.brand_name, "forecast_origin": o,
        "model": "zero_growth_baseline", "fit": "no_fit", "y_pred": 0.0,
        "y_true": truth, "abs_error": abs(truth) if np.isfinite(truth) else np.nan,
        "status": status, "n_train_rows": 0,
    })

pred = pd.DataFrame(rows)
assert not pred.duplicated(["slug", "forecast_origin", "model"]).any()
pred.to_csv(f"{OUT}/new_brand_multimodal_predictions.csv", index=False)

# ----------------------------------------------------------------- metrics --
bt = pred[pred.forecast_origin.isin(BACKTEST_ORIGINS) & pred.y_true.notna()]
per_brand = (bt.groupby(["model", "slug", "brand_name"])
             .agg(n=("abs_error", "size"), mae=("abs_error", "mean")).reset_index())
pooled = (bt.groupby("model")
          .agg(n_rows=("abs_error", "size"), mae=("abs_error", "mean"),
               n_brands=("slug", "nunique")).reset_index())
pooled["fit"] = "matched_420 (May–Jul backtest)"
pooled.loc[pooled.model == "zero_growth_baseline", "fit"] = "no_fit (May–Jul reference)"
pooled["note"] = "Candidate brands only; not comparable with the 30-brand MAE 0.2039."
per_brand.to_csv(f"{OUT}/new_brand_multimodal_metrics_by_brand.csv", index=False)
pooled.to_csv(f"{OUT}/new_brand_multimodal_metrics.csv", index=False)

oct_rows = pred[pred.forecast_origin == LATEST_ORIGIN]
coverage = pd.DataFrame([
    {"fit": "matched_420 + no_fit reference", "origins": "2026-05..2026-07", "rows": int(len(bt)),
     "note": "12 brand-origins per each of 6 fitted arms and the zero-growth reference."},
    {"fit": "updated_oct", "origins": LATEST_ORIGIN, "rows": int(len(oct_rows)),
     "note": "Predictions only for 6 arms plus the zero-growth reference; future target not observed."},
])
coverage.to_csv(f"{OUT}/new_brand_multimodal_coverage.csv", index=False)

print(pooled.round(4).to_string(index=False))
print("\nper-brand rows:", len(per_brand))
print("\nOctober predictions:", len(oct_rows), "rows,", oct_rows.model.nunique(), "arms")
print("\nsample of missing-target rows:")
print(pred[pred.y_true.isna() & (pred.forecast_origin != LATEST_ORIGIN)][
    ["slug", "forecast_origin", "status"]].drop_duplicates().to_string(index=False))
