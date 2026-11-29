"""Part E — separate sensitivity check: Trends + Instagram posting activity.

This is reported ALONGSIDE the image-feature ladder, never merged into it: it
uses a different data source (D's post-activity table) and answers a different
question (does how much a brand posts help, beyond the images themselves?).

Point-in-time rules
  * only months with coverage_status == "observed" are used; partial months and
    months before the first observed post are treated as unavailable;
  * only months <= the forecast origin are used, averaged over t-2..t;
  * likes and comments are excluded from the predictors. They are cumulative
    counts that change after posting, so they are descriptive only.

    python src/models/post_activity_sensitivity.py
"""

import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from e_common import TREND_COLS, shift

OUT = "outputs/models"
ACT = "outputs/instagram/monthly_post_activity.csv"
ALPHAS = [0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0]
VAL_ORIGINS = ["2025-10", "2025-12", "2026-02"]
SEED = 2026

PA_COLS = ["n_posts_full", "n_video_posts", "share_video_posts",
           "n_collab_posts", "mean_hashtags"]

panel = pd.read_parquet(f"{OUT}/panel.parquet")
act = pd.read_csv(ACT)
act["month"] = act["month"].astype(str)
act = act[act["coverage_status"] == "observed"]

lookup = {(r.slug, r.month): r for r in act.itertuples(index=False)}


def pa_features(slug: str, t: str) -> dict:
    months = [t, shift(t, -1), shift(t, -2)]
    rows = [lookup.get((slug, m)) for m in months]
    rows = [r for r in rows if r is not None]
    out = {"pa_months_available": len(rows)}
    for c in PA_COLS:
        vals = [float(getattr(r, c)) for r in rows if np.isfinite(getattr(r, c))]
        out[c] = float(np.mean(vals)) if vals else np.nan
    return out


pa = pd.DataFrame([{"slug": s, "origin_month": t, **pa_features(s, t)}
                   for s, t in zip(panel.slug, panel.origin_month.astype(str))])
df = panel.merge(pa, on=["slug", "origin_month"], how="left")

FEATS = TREND_COLS + PA_COLS
y = df["target_growth"].astype(float)
origin = df["origin_month"].astype(str)
split = df["split"].astype(str)


def plus_months(m, k):
    yy, mm = int(m[:4]), int(m[5:])
    mm += k
    yy += (mm - 1) // 12
    mm = (mm - 1) % 12 + 1
    return f"{yy:04d}-{mm:02d}"


def fit(alpha, cols, rows):
    pipe = Pipeline([("impute", SimpleImputer(strategy="median")),
                     ("scale", StandardScaler()),
                     ("ridge", Ridge(alpha=alpha))])
    pipe.fit(df.loc[rows, cols], y[rows])
    return pipe


best = None
grid = []
for a in ALPHAS:
    maes = []
    for v in VAL_ORIGINS:
        tr = (split == "train") & (origin.apply(lambda u: plus_months(u, 3) <= v))
        va = origin == v
        pipe = fit(a, FEATS, tr)
        maes.append(float(np.mean(np.abs(pipe.predict(df.loc[va, FEATS]) - y[va]))))
    cv = float(np.mean(maes))
    grid.append({"alpha": a, "cv_mae": round(cv, 4)})
    if best is None or cv < best[0]:
        best = (cv, a)

cv_mae, alpha = best
tr, te = split == "train", split == "test"
pipe = fit(alpha, FEATS, tr)
pred = pipe.predict(df.loc[te, FEATS])
sub = df.loc[te, ["slug", "origin_month", "target_growth"]]
sp = {m: float(spearmanr(g.target_growth, p).statistic)
      for m, g, p in [(m, g, pred[(sub.origin_month == m).to_numpy()])
                      for m, g in sub.groupby("origin_month")]}

out = pd.DataFrame([{
    "comparison": "Trends + Instagram post activity",
    "predictors": len(FEATS),
    "post_activity_cols": ", ".join(PA_COLS),
    "alpha": alpha, "cv_mae": round(cv_mae, 4),
    "test_mae": round(float(np.mean(np.abs(pred - sub.target_growth))), 4),
    "spearman_2026-05": round(sp.get("2026-05", np.nan), 3),
    "spearman_2026-06": round(sp.get("2026-06", np.nan), 3),
    "spearman_2026-07": round(sp.get("2026-07", np.nan), 3),
    "pred_sd": round(float(np.std(pred)), 4),
    "n_test": int(te.sum()),
    "note": "Reported alongside, not merged into, the image-feature ladder.",
}])
out.to_csv(f"{OUT}/post_activity_sensitivity.csv", index=False)
pd.DataFrame(grid).to_csv(f"{OUT}/post_activity_cv_grid.csv", index=False)

print(out.to_string(index=False))
print("\npath/feature coverage in the panel:")
print(df[["pa_months_available"]].value_counts().to_dict())
json.dump({"alpha": alpha, "cols": PA_COLS, "rule": "coverage_status == observed; months <= t"},
          open(f"{OUT}/post_activity_meta.json", "w"), indent=2)
