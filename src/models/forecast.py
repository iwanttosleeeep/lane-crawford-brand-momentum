"""Part E — refit the chosen specification and produce future forecasts.

The locked test set selects Trends-only Ridge. It is refitted here on every
eligible training origin (2025-01..2026-02) and then applied to origins after
the test window, using only information available at each origin.

Outputs
  outputs/models/future_forecasts.csv
  outputs/models/watchlist.csv

Run after fit_models.py:

    python src/models/forecast.py
"""

import json
import os

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from e_common import TREND_COLS, load_trends, shift, trend_features

TRENDS = "outputs/trends/trends_monthly.csv"
OUT = "outputs/models"
FORECAST_ORIGINS = ["2026-08", "2026-09", "2026-10"]

panel = pd.read_parquet(f"{OUT}/panel.parquet")
chosen = pd.read_csv(f"{OUT}/model_comparison.csv").iloc[0]
if chosen["model"] != "trends_only":
    raise SystemExit(f"chosen model is {chosen['model']}; update forecast.py accordingly")
alpha = float(chosen["alpha"])

train = panel[panel.split == "train"]
pipe = Pipeline([("impute", SimpleImputer(strategy="median")),
                 ("scale", StandardScaler()),
                 ("ridge", Ridge(alpha=alpha))])
pipe.fit(train[TREND_COLS], train["target_growth"])

wide = load_trends(TRENDS)
brands = sorted(panel["slug"].unique())

rows = []
for t in FORECAST_ORIGINS:
    for slug in brands:
        f = trend_features(wide, slug, t)
        if not np.isfinite([f[c] for c in TREND_COLS]).all():
            continue
        rows.append({"slug": slug, "forecast_origin": t,
                     "predicted_growth": float(pipe.predict(pd.DataFrame([f]))[0]),
                     "model": "trends_only"})

fc = pd.DataFrame(rows)
fc.to_csv(f"{OUT}/future_forecasts.csv", index=False)

latest = fc[fc.forecast_origin == fc.forecast_origin.max()].sort_values("predicted_growth")
watch = pd.concat([latest.tail(10).iloc[::-1].assign(rank_side="rising"),
                   latest.head(10).assign(rank_side="declining")])
watch.to_csv(f"{OUT}/watchlist.csv", index=False)

print(f"refit alpha={alpha}, forecasts for {len(fc)} brand-origin rows")
print("\nRising (latest origin, predicted growth):")
print(watch[watch.rank_side == "rising"][["slug", "predicted_growth"]].to_string(index=False))
print("\nDeclining:")
print(watch[watch.rank_side == "declining"][["slug", "predicted_growth"]].to_string(index=False))
json.dump({"alpha": alpha, "origins": FORECAST_ORIGINS, "model": "trends_only"},
          open(f"{OUT}/forecast_meta.json", "w"), indent=2)
