"""Part E — score candidate brands that are not in the training data.

The four candidate brands (Owala, BAGGU, Our Place, Dusen Dusen) never enter
training, tuning or the backtest. This script loads the declared production
specification, refits it on the existing 30 brands only, and applies it to the
new brands' own Trends series.

Usage
    python src/models/predict_new_brands.py
    python src/models/predict_new_brands.py --origins 2026-05,2026-06,2026-07,2026-10

Inputs
    new_brands.csv                              brand registry (slug, trends_file)
    Google Trends New Brands.zip                one monthly series per brand
    outputs/models/panel.parquet                training rows, existing brands only

Output
    outputs/models/new_brand_predictions.csv

Scope note
    The production specification is Trends-only, so no image features are needed
    here. If a future specification uses image features, pass --image-features
    with a monthly table keyed by slug and month; the script will refuse to run
    rather than silently ignore it.
"""

import argparse
import io
import os
import zipfile

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from e_common import TREND_COLS, shift, trend_features

OUT = "outputs/models"
PANEL = f"{OUT}/panel.parquet"
BRANDS = "new_brands.csv"
TRENDS_ZIP = "Google Trends New Brands.zip"
PRODUCTION_MODEL = "trends_only"
ALPHA = 100.0
DEFAULT_ORIGINS = ["2026-05", "2026-06", "2026-07", "2026-10"]


def plus_months(m: str, k: int) -> str:
    y, mo = int(m[:4]), int(m[5:])
    mo += k
    y += (mo - 1) // 12
    mo = (mo - 1) % 12 + 1
    return f"{y:04d}-{mo:02d}"


def load_new_brand_series(slug: str, member: str) -> pd.Series:
    """Monthly Trends series for a candidate brand, indexed by YYYY-MM."""
    with zipfile.ZipFile(TRENDS_ZIP) as z:
        raw = z.read(member)
    d = pd.read_csv(io.BytesIO(raw))
    d["month"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m")
    return d.set_index("month")["value"].sort_index().astype(float)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--origins", default=",".join(DEFAULT_ORIGINS))
    ap.add_argument("--image-features", default=None,
                    help="not used by the Trends-only production model")
    ap.add_argument("--out", default=f"{OUT}/new_brand_predictions.csv")
    args = ap.parse_args()

    if args.image_features:
        raise SystemExit(
            "The declared production model is Trends-only. Scoring image features "
            "would require the image-based specification; refusing to silently ignore them."
        )

    origins = [o.strip() for o in args.origins.split(",") if o.strip()]
    panel = pd.read_parquet(PANEL)
    new = pd.read_csv(BRANDS)

    known = set(panel["slug"])
    assert not (set(new["slug"]) & known), "candidate brand already in the panel"

    rows = []
    for origin in origins:
        # Refit per origin on existing brands only, using labels observable by then.
        train = panel[panel["origin_month"].astype(str).apply(
            lambda u: plus_months(u, 3) <= origin)]
        assert set(train["slug"]) <= known, "training set must not include new brands"

        pipe = Pipeline([("impute", SimpleImputer(strategy="median")),
                         ("scale", StandardScaler()),
                         ("ridge", Ridge(alpha=ALPHA))])
        pipe.fit(train[TREND_COLS], train["target_growth"])

        for _, b in new.iterrows():
            series = load_new_brand_series(b["slug"], str(b["trends_file"]))
            wide = series.to_frame().T            # trend_features expects slug x month
            wide.index = [b["slug"]]
            f = trend_features(wide, b["slug"], origin)
            missing = [c for c in TREND_COLS if not np.isfinite(f[c])]
            if missing:
                rows.append({"slug": b["slug"], "brand_name": b["brand_name"],
                             "forecast_origin": origin, "predicted_growth": np.nan,
                             "model": PRODUCTION_MODEL, "n_train_rows": len(train),
                             "status": "insufficient_trends_history: " + ",".join(missing)})
                continue
            pred = float(pipe.predict(pd.DataFrame([f]))[0])
            rows.append({"slug": b["slug"], "brand_name": b["brand_name"],
                         "forecast_origin": origin, "predicted_growth": pred,
                         "model": PRODUCTION_MODEL, "n_train_rows": len(train),
                         "status": "scored"})

    out = pd.DataFrame(rows)

    # Observed targets for origins whose three future months are all available.
    # Part B's formula: arithmetic mean before log1p.
    def observed_target(slug: str, t: str, member: str):
        ser = load_new_brand_series(slug, member)
        need = [shift(t, -2), shift(t, -1), t, shift(t, 1), shift(t, 2), shift(t, 3)]
        miss = [m for m in need if m not in ser.index or not np.isfinite(ser.get(m, np.nan))]
        if miss:
            return np.nan, "missing months: " + ",".join(miss)
        return float(np.log1p(np.mean([ser[m] for m in need[3:]]))
                     - np.log1p(np.mean([ser[m] for m in need[:3]]))), "observed"

    members = dict(zip(new["slug"], new["trends_file"].astype(str)))
    out["y_true"] = [
        observed_target(r.slug, r.forecast_origin, members[r.slug])[0]
        if r.status == "scored" else np.nan
        for r in out.itertuples(index=False)]
    out["target_status"] = [
        observed_target(r.slug, r.forecast_origin, members[r.slug])[1]
        if r.status == "scored" else "not scored"
        for r in out.itertuples(index=False)]
    out["abs_error"] = (out["y_true"] - out["predicted_growth"]).abs()

    out.to_csv(args.out, index=False)

    bt = out[out["target_status"] == "observed"].copy()
    bt[["slug", "brand_name", "forecast_origin", "y_true", "predicted_growth",
        "abs_error", "model", "target_status", "n_train_rows"]].rename(
        columns={"predicted_growth": "y_pred"}).to_csv(
        f"{OUT}/new_brand_backtest.csv", index=False)
    if len(bt):
        m = (bt.groupby("brand_name")
             .agg(n=("abs_error", "size"), mae=("abs_error", "mean")).reset_index())
        m.to_csv(f"{OUT}/new_brand_backtest_metrics.csv", index=False)
        print(m.round(4).to_string(index=False))
        print(f"pooled MAE over {len(bt)} rows: {bt.abs_error.mean():.4f}")
    print(out.to_string(index=False))
    print(f"\nwritten {args.out}")
    print("New brands were never used for training, tuning or the backtest.")


if __name__ == "__main__":
    main()
