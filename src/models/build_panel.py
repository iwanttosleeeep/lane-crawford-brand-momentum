"""Part E — assemble the modelling panel.

One row per (slug, origin_month). Every predictor at origin t uses information
available by the end of month t only:

  Trends features   lags, 3/6-month rolling means, log growth (same definitions
                    as Part B, so the Trends-only arm is a like-for-like baseline)
  Image features    monthly features averaged over t-2 .. t, plus the number of
                    months actually available in that window
  Visual change     1 - cosine(monthly CLIP mean at t, mean of t-1 and t-2)

Run from the repository root:

    python src/models/build_panel.py
"""

import json
import os

import numpy as np
import pandas as pd

from e_common import load_trends, shift, trend_features

TARGETS = "outputs/trends/targets_and_split.csv"
TRENDS = "outputs/trends/trends_monthly.csv"
IMAGES = "outputs/images/monthly_image_features.parquet"
OUT = "outputs/models"
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ inputs --
targets = pd.read_csv(TARGETS)
trends = pd.read_csv(TRENDS)
images = pd.read_parquet(IMAGES)

targets["origin_month"] = targets["origin_month"].astype(str)
trends["month"] = trends["month"].astype(str)
images["month"] = images["month"].astype(str)

trend_wide = load_trends(TRENDS)

# Image columns, grouped so every arm of the ladder is explicit.
CLIP = [c for c in images.columns
        if c.startswith("clip_") and not c.startswith("clip_sem_") and c != "clip_available"]
CLIP_SEM = sorted(c for c in images.columns if c.startswith("clip_sem_"))
YOLO = sorted(c for c in images.columns
              if c.startswith("yolo_") and c != "yolo_available")
OCR = sorted(c for c in images.columns
             if c.startswith("ocr_") and c != "ocr_available")
CLIP_DIM = pd.DataFrame(images[CLIP].to_numpy(float))
images[CLIP] = CLIP_DIM.to_numpy(float)


def image_window(slug: str, t: str) -> dict:
    """Average each image feature over t-2 .. t, and count available months."""
    months = [t, shift(t, -1), shift(t, -2)]
    sub = images[(images["slug"] == slug) & (images["month"].isin(months))]
    sub = sub.set_index("month").reindex(months)
    avail = sub["image_data_available"].fillna(0).astype(int).to_numpy()
    out = {"img_months_available": int(avail.sum())}
    if avail.sum() == 0:
        for c in CLIP + CLIP_SEM + YOLO + OCR:
            out[c] = np.nan
        return out
    use = sub.iloc[avail.astype(bool)]
    for c in CLIP + CLIP_SEM + YOLO + OCR:
        out[c] = float(np.nanmean(use[c].to_numpy(float))) if c in use.columns else np.nan
    return out


def visual_change(slug: str, t: str) -> float:
    """1 - cosine between the CLIP mean at t and the mean of t-1 and t-2."""
    months = [t, shift(t, -1), shift(t, -2)]
    sub = images[(images["slug"] == slug) & (images["month"].isin(months))]
    sub = sub.set_index("month").reindex(months)
    if not np.isfinite(sub.loc[t, "image_data_available"]) or sub.loc[t, "image_data_available"] != 1:
        return np.nan
    cur = sub.loc[t, CLIP].to_numpy(float)
    prior_rows = [sub.loc[m, CLIP].to_numpy(float) for m in months[1:]
                  if np.isfinite(sub.loc[m, "image_data_available"]) and sub.loc[m, "image_data_available"] == 1]
    if not prior_rows:
        return np.nan
    prior = np.nanmean(np.vstack(prior_rows), axis=0)
    cur, prior = np.nan_to_num(cur), np.nan_to_num(prior)
    denom = np.linalg.norm(cur) * np.linalg.norm(prior)
    if denom == 0:
        return np.nan
    return float(1 - np.dot(cur, prior) / denom)


rows = []
for _, r in targets.iterrows():
    slug, t = r["slug"], r["origin_month"]
    rec = {"slug": slug, "origin_month": t, "target_growth": r["target_growth"], "split": r["split"]}
    rec.update(trend_features(trend_wide, slug, t))
    rec.update(image_window(slug, t))
    rec["clip_visual_change"] = visual_change(slug, t)
    rows.append(rec)

panel = pd.DataFrame(rows)
panel.to_parquet(f"{OUT}/panel.parquet", index=False)

meta = {
    "rows": int(len(panel)),
    "brands": int(panel["slug"].nunique()),
    "clip_dims": len(CLIP), "clip_sem": len(CLIP_SEM),
    "yolo": len(YOLO), "ocr": len(OCR),
    "split_counts": panel["split"].value_counts().to_dict(),
    "img_months_available": panel["img_months_available"].value_counts().to_dict(),
    "visual_change_missing": int(panel["clip_visual_change"].isna().sum()),
}
json.dump(meta, open(f"{OUT}/panel_meta.json", "w"), indent=2)
print(json.dumps(meta, indent=2))
print("\npanel saved to", f"{OUT}/panel.parquet", panel.shape)
