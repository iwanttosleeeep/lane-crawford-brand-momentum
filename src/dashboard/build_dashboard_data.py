"""Build the JSON files behind the Brand Momentum Watchlist dashboard.

Reads only committed outputs and writes outputs/dashboard/*.json, each as
{"rows": [...], "meta": [...]} with this script's text in meta, so the dashboard
shows how every number was produced. No model is fitted here.

It also writes docs/dashboard/data.js (the same rows as one script file) for the
static GitHub Pages version in docs/dashboard/index.html, which works offline too.

Run from the repository root:  python src/dashboard/build_dashboard_data.py
"""
import csv
import io
import json
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(".")
OUT = ROOT / "outputs" / "dashboard"
SCRIPT = Path(__file__).read_text(encoding="utf-8")
ORIGIN = "2026-10"
LAST_FULL_MONTH = "2026-10"
THEMES = {
    "clip_sem_product_closeup": "Product close-up",
    "clip_sem_styled_interior": "Styled interior",
    "clip_sem_person_using": "Person using it",
    "clip_sem_outdoor_travel": "Outdoor / travel",
    "clip_sem_gift_packaging": "Gift packaging",
    "clip_sem_text_graphic": "Text graphic",
    "clip_sem_material_detail": "Material detail",
    "clip_sem_product_group": "Product group",
}
NEW_BRAND_PAIRS = {"owala": "stanley", "baggu": "anya-hindmarch",
                   "our-place": "noritake", "dusen-dusen": "frette"}


PAGES = ROOT / "docs" / "dashboard"
BUNDLE = {}


def write(name, rows, inputs):
    OUT.mkdir(parents=True, exist_ok=True)
    BUNDLE[name] = rows
    meta = [{"label": "build_dashboard_data.py", "value": SCRIPT, "type": "code", "lang": "python"},
            {"label": "Inputs", "value": ", ".join(inputs)}]
    text = json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False, allow_nan=False)
    (OUT / f"{name}.json").write_text(text + "\n", encoding="utf-8")
    print(f"{name}.json: {len(rows)} rows")


def num(x, digits=4):
    return None if pd.isna(x) else round(float(x), digits)


brands = pd.read_csv("brands.csv")
cat = dict(zip(brands.slug, brands.category))
names = dict(zip(brands.slug, brands.brand_name))

# 1. Watchlist at the latest origin, with the two-axis reading.
w = pd.read_csv("outputs/index/watchlist_2026-10.csv")
# Seasonal caution here = the seasonal Ridge (trends_seasonal) reverses the forecast sign.
# The index's own flag also counts the seasonal-naive benchmark, which was far less accurate.
sea = pd.read_csv("outputs/models/seasonal/watchlist_comparison_2026-10.csv")
sea_flag = dict(zip(sea.slug, sea.trends_seasonal_sign_differs_from_e.astype(str).str.lower() == "true"))
# Topic/query check (outputs/trends/level_shift_check): brands whose sudden Trends topic shift is not
# confirmed by plain-name searches. Their readings should not drive action (C->A review, P2).
lsc = pd.read_csv("outputs/trends/level_shift_check/verdicts.csv")
unconfirmed = set(lsc.loc[lsc.verdict.str.contains("not confirmed"), "slug"])
rows = []
for r in w.itertuples():
    hot = r.search_yoy > 0
    up = r.model_forecast > 0
    quadrant = {(True, True): "Sustained", (True, False): "Peak risk",
                (False, True): "Rebound candidate", (False, False): "Cooling"}[(hot, up)]
    rows.append({"slug": r.slug, "brand": r.brand_name, "category": cat.get(r.slug, ""),
                 "search_yoy": num(r.search_yoy), "model_forecast": num(r.model_forecast),
                 "quadrant": quadrant, "index_pca": num(r.index_pca),
                 "protocol_label": r.label if isinstance(r.label, str) else None,
                 "uncertain": bool(r.uncertain), "seasonal_caution": bool(sea_flag[r.slug]), "index_seasonal_flag": bool(r.seasonal_caution),
                 "topic_shift_unconfirmed": r.slug in unconfirmed,
                 "interval_width": num(r.interval_width), "posting_change": num(r.posting_change),
                 "announcement_share": num(r.announcement_share)})
rows.sort(key=lambda d: -d["model_forecast"])
write("watchlist", rows, ["outputs/index/watchlist_2026-10.csv", "outputs/models/seasonal/watchlist_comparison_2026-10.csv",
                          "outputs/trends/level_shift_check/verdicts.csv", "brands.csv"])

# 2. Monthly Google Trends, 30 brands plus the four new brands (complete months only).
t = pd.read_csv("outputs/trends/trends_monthly.csv")
t = t[t.month <= LAST_FULL_MONTH]
trend_rows = [{"slug": s, "month": m, "value": num(v, 2), "group": "portfolio"}
              for s, m, v in zip(t.slug, t.month, t.trend_value)]
with zipfile.ZipFile("Google Trends New Brands.zip") as z:
    for slug in NEW_BRAND_PAIRS:
        member = next(n for n in z.namelist() if n.endswith(f"/{slug}.csv") or n == f"{slug}.csv")
        nb = pd.read_csv(io.BytesIO(z.read(member)))
        nb["month"] = nb.date.str[:7]
        nb = nb[nb.month <= LAST_FULL_MONTH]
        trend_rows += [{"slug": slug, "month": m, "value": num(v, 2), "group": "new"}
                       for m, v in zip(nb.month, nb.value)]
write("trends", trend_rows, ["outputs/trends/trends_monthly.csv", "Google Trends New Brands.zip"])

# 3. Locked-test model comparison (90 rows, May-Jul 2026 origins).
mc = pd.read_csv("outputs/models/model_comparison_with_benchmarks.csv").set_index("model")
bl = pd.read_csv("outputs/trends/baseline_metrics.csv")
boot = pd.read_csv("outputs/models/mae_difference_bootstrap.csv").set_index("model")
labels = [("B_chronos_t5_small", "Chronos (pretrained, no training)", "Trends"),
          ("trends_only", "Ridge, Trends only (reference)", "Trends"),
          ("trends_clip", "+ CLIP embeddings", "Trends + images"),
          ("trends_semantic", "+ CLIP semantic scores", "Trends + images"),
          ("trends_clip_yolo", "+ CLIP + YOLO", "Trends + images"),
          ("trends_clip_yolo_ocr", "+ CLIP + YOLO + OCR", "Trends + images"),
          ("image_only", "Images only", "Images"),
          ("mean_only", "Predict the training mean", "Naive"),
          ("B_growth_continuation", "Growth continuation", "Naive")]
mrows = []
for key, label, family in labels:
    r = mc.loc[key]
    sp = [r["spearman_2026-05"], r["spearman_2026-06"], r["spearman_2026-07"]]
    sp = [x for x in sp if not pd.isna(x)]
    b = boot.loc[key] if key in boot.index else None
    mrows.append({"model": key, "label": label, "family": family, "test_mae": num(r.test_mae),
                  "mean_spearman": num(sum(sp) / len(sp)) if sp else None,
                  "mae_diff_vs_ref": None if b is None or key == "trends_only" else num(b.observed_mae_difference),
                  "diff_ci_low": None if b is None or key == "trends_only" else num(b.boot_ci_low),
                  "diff_ci_high": None if b is None or key == "trends_only" else num(b.boot_ci_high)})
ext = bl[(bl.model == "ridge") & (bl.training_window == "extended_history")].iloc[0]
per = bl[bl.model == "persistence"].iloc[0]
mrows.insert(1, {"model": "ridge_extended", "label": "Ridge, Trends only, full history", "family": "Trends",
                 "test_mae": num(ext.MAE), "mean_spearman": num((ext["spearman_2026-05"] + ext["spearman_2026-06"] + ext["spearman_2026-07"]) / 3),
                 "mae_diff_vs_ref": None, "diff_ci_low": None, "diff_ci_high": None})
mrows.append({"model": "persistence", "label": "No change (predict 0)", "family": "Naive",
              "test_mae": num(per.MAE), "mean_spearman": None,
              "mae_diff_vs_ref": None, "diff_ci_low": None, "diff_ci_high": None})
mrows.sort(key=lambda d: d["test_mae"])
write("models", mrows, ["outputs/models/model_comparison_with_benchmarks.csv",
                        "outputs/trends/baseline_metrics.csv", "outputs/models/mae_difference_bootstrap.csv"])

# 4. Does the index or the forecast line up with what happened next? (pooled test, 90 rows)
v = pd.read_csv("outputs/index/validation.csv")
v = v[v.scope == "pooled"]
vl = {"model_forecast": "Model forecast", "search_yoy": "Search vs last year",
      "index_pca": "Momentum index (PCA)", "index_equal_weight": "Momentum index (equal weight)",
      "index_pca_without_announcement": "Index without announcements"}
write("validation", [{"method": m, "label": vl[m], "spearman": num(r.spearman), "ci_low": num(r.ci_low),
                      "ci_high": num(r.ci_high)} for m, r in zip(v.method, v.itertuples())],
      ["outputs/index/validation.csv"])

# 5. New brands: latest reading and the unseen-brand backtest.
nb = pd.read_csv("outputs/index/new_brands_2026-10.csv")
bt = pd.read_csv("outputs/models/new_brand_backtest_metrics.csv").set_index("brand_name")
pred = pd.read_csv("outputs/models/new_brand_predictions.csv")
zero = pred[pred.target_status == "observed"].assign(z=lambda d: d.y_true.abs()).groupby("slug").z.mean()
nrows = []
for r in nb.itertuples():
    nrows.append({"slug": r.slug, "brand": r.brand_name, "compare_to": names[NEW_BRAND_PAIRS[r.slug]],
                  "compare_slug": NEW_BRAND_PAIRS[r.slug], "search_yoy": num(r.search_yoy),
                  "model_forecast": num(r.model_forecast), "posting_change": num(r.posting_change),
                  "announcement_share": num(r.announcement_share),
                  "backtest_mae": num(bt.loc[r.brand_name, "mae"]), "zero_growth_mae": num(zero[r.slug])})
write("new_brands", nrows, ["outputs/index/new_brands_2026-10.csv", "outputs/models/new_brand_backtest_metrics.csv",
                            "outputs/models/new_brand_predictions.csv", "brands.csv"])

# 6. Visual themes: each brand's average CLIP semantic score over its last 12 months,
#    as a z-score against the 30-brand average for that theme.
img = pd.read_parquet("outputs/images/monthly_image_features.parquet")
img = img[(img.month >= "2025-11") & (img.month <= LAST_FULL_MONTH)]
cols = list(THEMES)
means = img.groupby("slug")[cols].mean()
z = (means - means.mean()) / means.std(ddof=0)
trows = []
for slug, r in z.iterrows():
    top = r.sort_values(ascending=False)
    trows.append({"slug": slug, "brand": names.get(slug, slug), "top_theme": THEMES[top.index[0]],
                  "second_theme": THEMES[top.index[1]],
                  **{THEMES[c]: num(r[c], 3) for c in cols}})
write("themes", trows, ["outputs/images/monthly_image_features.parquet"])

PAGES.mkdir(parents=True, exist_ok=True)
(PAGES / "data.js").write_text(
    "// Generated by src/dashboard/build_dashboard_data.py. Do not edit by hand.\n"
    "window.BM_DATA = " + json.dumps(BUNDLE, ensure_ascii=False, allow_nan=False) + ";\n",
    encoding="utf-8")
print(f"docs/dashboard/data.js: {', '.join(BUNDLE)}")
