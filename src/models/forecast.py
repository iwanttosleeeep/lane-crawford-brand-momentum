"""Part E — refit the production specification and produce future forecasts.

Fixed production specification (simple operational baseline):

    Trends-only Ridge (alpha = 100)

Why this specification and not the one with the lowest test error:
  * it is the simplest specification in the ladder;
  * it reproduces Part B's matched-history baseline exactly, so the two
    workstreams produce the same numbers on the same rows;
  * it depends only on Google Trends, which every brand has, whereas the image
    arms need the full CLIP/YOLO/OCR pipeline and would leave new brands
    unscored.
The locked 2026-05..07 rows are NOT used to choose it. They are only scored once,
in fit_models.py, for reporting.

Refitting rule for forecasts. For a forecast origin t, the model is fitted on
every origin u whose three-month label is observable by the end of month t,
i.e. u + 3 <= t. That includes origins that were purged or held out in the
backtest, because their labels are known by then. The backtest itself is never
re-run here, so the locked evaluation is unchanged.

Outputs
  outputs/models/future_forecasts.csv
  outputs/models/watchlist.csv
  outputs/models/all_predictions.csv   (out-of-fold, test and future)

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

from e_common import TREND_COLS, load_trends, trend_features

OUT = "outputs/models"
TRENDS = "outputs/trends/trends_monthly.csv"
FORECAST_ORIGINS = ["2026-08", "2026-09", "2026-10"]
PRODUCTION_MODEL = "trends_only"
ALPHA = 100.0             # chosen by the purged CV inside fit_models.py
SEED = 2026

panel = pd.read_parquet(f"{OUT}/panel.parquet")
origin = panel["origin_month"].astype(str)


def plus_months(m: str, k: int) -> str:
    y, mo = int(m[:4]), int(m[5:])
    mo += k
    y += (mo - 1) // 12
    mo = (mo - 1) % 12 + 1
    return f"{y:04d}-{mo:02d}"


def fit_pipeline(rows: pd.DataFrame) -> Pipeline:
    pipe = Pipeline([("impute", SimpleImputer(strategy="median")),
                     ("scale", StandardScaler()),
                     ("ridge", Ridge(alpha=ALPHA))])
    pipe.fit(rows[TREND_COLS], rows["target_growth"])
    return pipe


# ------------------------------------------------ forecasts, one fit per origin --
wide = load_trends(TRENDS)
brands = sorted(panel["slug"].unique())
rows = []
for t in FORECAST_ORIGINS:
    # Labels observable by the end of t: origin u needs months u+1..u+3, so u+3 <= t.
    train = panel[origin.apply(lambda u: plus_months(u, 3) <= t)]
    pipe = fit_pipeline(train)
    for slug in brands:
        f = trend_features(wide, slug, t)
        if not np.isfinite([f[c] for c in TREND_COLS]).all():
            continue
        rows.append({"slug": slug, "forecast_origin": t,
                     "predicted_growth": float(pipe.predict(pd.DataFrame([f]))[0]),
                     "model": PRODUCTION_MODEL, "n_train_rows": len(train)})

fc = pd.DataFrame(rows)
fc.to_csv(f"{OUT}/future_forecasts.csv", index=False)

latest = fc[fc.forecast_origin == fc.forecast_origin.max()].sort_values("predicted_growth")
watch = pd.concat([latest.tail(10).iloc[::-1].assign(rank_side="rising"),
                   latest.head(10).assign(rank_side="declining")])
watch.to_csv(f"{OUT}/watchlist.csv", index=False)

# ------------------------------------------------------- all_predictions.csv ----
test = pd.read_csv(f"{OUT}/test_predictions.csv")
test = test[test.model == PRODUCTION_MODEL].copy()
test["split"] = "test"

# Rolling historical predictions for every training origin that has at least one
# earlier origin whose three-month label is already observed.
#
# These are RETROSPECTIVE rolling-fit predictions: the model form and the
# hyperparameter (alpha = 100) are the globally fixed production choices, so the
# early rows were not produced by a nested, past-only model-selection rule. They
# must not be described as leakage-free real-time out-of-fold predictions.
ROLL_START, ROLL_END = "2025-04", "2026-02"
roll_rows = []
for v in sorted(set(origin[panel.split == "train"])):
    if not (ROLL_START <= v <= ROLL_END):
        continue
    tr = panel[(panel.split == "train") & (origin.apply(lambda u: plus_months(u, 3) <= v))]
    va = panel[(panel.split == "train") & (origin == v)]
    if len(tr) < 30 or len(va) == 0:
        continue
    pipe = fit_pipeline(tr)
    roll_rows.append(pd.DataFrame({
        "slug": va["slug"].values, "origin_month": va["origin_month"].astype(str).values,
        "y_true": va["target_growth"].values,
        "y_pred": pipe.predict(va[TREND_COLS]),
        "model": PRODUCTION_MODEL, "split": "rolling_retrospective",
        "n_train_rows": len(tr)}))
roll = pd.concat(roll_rows) if roll_rows else pd.DataFrame()

# Designated validation-month predictions. These use
# the same fixed alpha; they are included because the CV reports on them.
VAL_ORIGINS = ["2025-10", "2025-12", "2026-02"]
oof_rows = []
for v in VAL_ORIGINS:
    tr = panel[(panel.split == "train") & (origin.apply(lambda u: plus_months(u, 3) <= v))]
    va = panel[origin == v]
    if len(va) == 0:
        continue
    pipe = fit_pipeline(tr)
    oof_rows.append(pd.DataFrame({
        "slug": va["slug"].values, "origin_month": va["origin_month"].astype(str).values,
        "y_true": va["target_growth"].values,
        "y_pred": pipe.predict(va[TREND_COLS]),
        "model": PRODUCTION_MODEL, "split": "out_of_fold",
        "n_train_rows": len(tr)}))
oof = pd.concat(oof_rows)

# Validation months also occur in rolling history with identical predictions.
# Retain the validation-labelled rows and drop the rolling duplicates so A's
# index has one observation per (slug, month, model).
assert not oof.duplicated(["slug", "origin_month", "model"]).any()
roll = roll[~roll["origin_month"].isin(VAL_ORIGINS)].copy()

fut = fc.rename(columns={"forecast_origin": "origin_month"})[
    ["slug", "origin_month", "predicted_growth", "model"]].copy()
fut["y_true"] = np.nan
fut["y_pred"] = fut.pop("predicted_growth")
fut["split"] = "future"
fut["n_train_rows"] = fc["n_train_rows"].values

allp = pd.concat([roll, oof, test, fut], ignore_index=True)[
    ["slug", "origin_month", "y_true", "y_pred", "model", "split", "n_train_rows"]]
assert not allp.duplicated(["slug", "origin_month", "model"]).any(), "duplicated brand-origin predictions"
assert len(allp) == 510, len(allp)  # 240 historical + 90 validation + 90 test + 90 future
allp.to_csv(f"{OUT}/all_predictions.csv", index=False)

# Coverage note, so that missing out-of-fold rows are explicit rather than implied.
roll_n = (allp.split == "rolling_retrospective").sum()
cover = pd.DataFrame([{
    "split": "rolling_retrospective", "rows": int(roll_n),
    "origins": f"{ROLL_START}..{ROLL_END}",
    "note": "Retrospective rolling fits with fixed alpha; validation months are excluded here and listed as out_of_fold. n_train_rows recorded per row."},
    {"split": "out_of_fold", "rows": int((allp.split == "out_of_fold").sum()),
     "origins": ", ".join(VAL_ORIGINS),
     "note": "The three designated validation months, same fixed alpha."},
    {"split": "test", "rows": int((allp.split == "test").sum()),
     "origins": "2026-05..2026-07", "note": "Locked backtest, scored once."},
    {"split": "future", "rows": int((allp.split == "future").sum()),
     "origins": ", ".join(FORECAST_ORIGINS), "note": "No observed target yet."}])
cover.to_csv(f"{OUT}/all_predictions_coverage.csv", index=False)

print(f"production model {PRODUCTION_MODEL}, alpha={ALPHA}")
print(f"forecasts: {len(fc)} rows | all_predictions: {len(allp)} rows")
print(cover.to_string(index=False))
json.dump({"model": PRODUCTION_MODEL, "alpha": ALPHA, "origins": FORECAST_ORIGINS,
           "selection_rule": "fixed production choice: simplest specification, reproduces Part B exactly, Trends-only coverage for new brands; not the CV-optimal arm and not chosen on the locked test"},
          open(f"{OUT}/forecast_meta.json", "w"), indent=2)
