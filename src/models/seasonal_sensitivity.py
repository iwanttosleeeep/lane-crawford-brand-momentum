"""Post-hoc seasonal sensitivity; leave E's locked outputs unchanged.

Run from the repository root:
    python -B src/models/seasonal_sensitivity.py

Only outputs/models/seasonal/ is writable by this analysis. The original E
entry points execute on import, so their constants and CV function definitions
are read through AST without running their top-level experiments.
"""

from __future__ import annotations

import ast
import csv
import functools
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
import pandas as pd
import scipy
import sklearn
from scipy.stats import spearmanr

from e_common import TREND_COLS, build_model_pipeline, load_trends, shift, trend_features


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/models/seasonal"
STATUS = "post-hoc"
KEYS = ["slug", "origin_month"]


def source_constants(filename: str, names: list[str]) -> dict:
    """Read literal constants without importing a write-on-import E script."""
    tree = ast.parse((ROOT / "src/models" / filename).read_text())
    values = {}

    def wanted(target):
        if isinstance(target, ast.Name):
            return target.id in names
        return isinstance(target, (ast.Tuple, ast.List)) and any(wanted(item) for item in target.elts)

    def bind(target, value):
        if isinstance(target, ast.Name):
            if target.id in names:
                values[target.id] = value
        else:
            for item, part in zip(target.elts, value, strict=True):
                bind(item, part)

    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if wanted(target):
                    bind(target, ast.literal_eval(node.value))
    if set(values) != set(names):
        raise ValueError(f"Missing literal constants in {filename}: {set(names) - set(values)}")
    return values


def original_cv(constants: dict):
    """Reuse fit_models.cv_mae and its month helper, not its experiment body."""
    path = ROOT / "src/models/fit_models.py"
    tree = ast.parse(path.read_text())
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in {"plus_months", "cv_mae"}]
    if {node.name for node in functions} != {"plus_months", "cv_mae"}:
        raise ValueError("Expected E's original CV function and month helper")
    namespace = {
        "np": np, "VAL_ORIGINS": constants["VAL_ORIGINS"],
        "build_model_pipeline": functools.partial(build_model_pipeline, seed=constants["SEED"]),
    }
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(path), "exec"), namespace)
    return namespace["cv_mae"]


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protected_snapshot() -> dict[str, str]:
    paths = []
    for folder in [ROOT / "src/models", ROOT / "outputs/models"]:
        paths.extend(p for p in folder.rglob("*") if p.is_file()
                     and OUT not in p.parents and "__pycache__" not in p.parts
                     and p.resolve() != Path(__file__).resolve())
    return {str(p.relative_to(ROOT)): file_hash(p) for p in sorted(paths)}


def seasonal_feature(wide: pd.DataFrame, slug: str, origin: str) -> dict:
    """Strict six-month availability: never average an incomplete window."""
    previous = [shift(origin, k) for k in (-14, -13, -12)]
    following = [shift(origin, k) for k in (-11, -10, -9)]
    months = previous + following
    assert max(months) == shift(origin, -9)
    row = wide.loc[slug] if slug in wide.index else pd.Series(dtype=float)
    values = np.asarray([row.get(month, np.nan) for month in months], dtype=float)
    invalid = [month for month, value in zip(months, values)
               if not np.isfinite(value) or value < 0]
    before = after = growth = np.nan
    if not invalid:
        before, after = float(values[:3].mean()), float(values[3:].mean())
        growth = float(np.log1p(after) - np.log1p(before))
    return {
        "slug": slug, "origin_month": origin,
        "seasonal_growth": growth,
        "previous_window_start": previous[0], "previous_window_end": previous[-1],
        "following_window_start": following[0], "following_window_end": following[-1],
        "latest_source_month": max(months),
        "previous_window_mean": before, "following_window_mean": after,
        "seasonal_available": not invalid,
        "unavailable_months": ";".join(invalid),
    }


def write_csv(frame: pd.DataFrame, filename: str) -> None:
    if Path(filename).name != filename or not filename.endswith(".csv"):
        raise ValueError("Outputs must be CSVs directly inside the seasonal directory")
    result = frame.copy()
    result["analysis_status"] = STATUS
    result.to_csv(OUT / filename, index=False)


def metrics(model: str, predictions: pd.DataFrame, alpha=np.nan, cv_mae=np.nan) -> dict:
    correlations = {
        month: float(spearmanr(group.y_true, group.y_pred).statistic)
        for month, group in predictions.groupby("origin_month")
    }
    return {
        "model": model, "n_predictors": 9 if model == "trends_seasonal" else 1,
        "pca_components": 0, "alpha": alpha,
        "cv_mae": round(float(cv_mae), 4),
        "test_mae": round(float(np.mean(np.abs(predictions.y_pred - predictions.y_true))), 4),
        **{f"spearman_{month}": round(value, 3) for month, value in correlations.items()},
        "n_test": len(predictions), "pred_sd": round(float(np.std(predictions.y_pred)), 4),
    }


def cluster_bootstrap(predictions: pd.DataFrame, reference: pd.DataFrame,
                      settings: dict) -> pd.DataFrame:
    """Same draws/percentile/roundoff rule as uncertainty.py; E is the reference."""
    baseline = reference[KEYS + ["y_pred"]].rename(columns={"y_pred": "y_base"})
    records = []
    for arm in sorted(predictions.model.unique()):
        mine = predictions[predictions.model == arm][KEYS + ["y_true", "y_pred"]]
        frame = mine.merge(baseline, on=KEYS, how="inner", validate="one_to_one")
        assert len(frame) == 90
        brands = np.sort(frame.slug.unique())
        assert len(brands) == 30
        rows_by_brand = {brand: frame[frame.slug == brand] for brand in brands}
        rng = np.random.default_rng(settings["SEED"])
        differences = np.empty(settings["N_BOOT"])
        for i in range(settings["N_BOOT"]):
            draw = brands[rng.integers(0, len(brands), len(brands))]
            sample = pd.concat([rows_by_brand[brand] for brand in draw])
            differences[i] = (np.mean(np.abs(sample.y_pred - sample.y_true))
                              - np.mean(np.abs(sample.y_base - sample.y_true)))
        identical = float(np.max(np.abs(frame.y_pred - frame.y_base))) < 1e-9
        if identical:
            differences[:] = 0.0
        observed = float(np.mean(np.abs(frame.y_pred - frame.y_true))
                         - np.mean(np.abs(frame.y_base - frame.y_true)))
        if identical:
            observed = 0.0
        low, high = np.percentile(differences, [settings["LO"], settings["HI"]])
        records.append({
            "model": arm, "reference": "trends_only",
            "observed_mae_difference": round(observed, 6),
            "boot_ci_low": round(float(low), 6), "boot_ci_high": round(float(high), 6),
            "share_draws_with_positive_difference": round(float(np.mean(differences > 0)), 3),
            "predictions_identical_to_baseline": identical,
            "n_brands": len(brands), "n_rows": len(frame),
            "n_boot": settings["N_BOOT"], "seed": settings["SEED"],
            "interval_contains_zero": bool(low <= 0 <= high),
        })
    return pd.DataFrame(records)


def markdown(frame: pd.DataFrame, columns: list[str]) -> str:
    def cell(value):
        if pd.isna(value):
            return "—"
        if isinstance(value, (float, np.floating)):
            return f"{value:.6f}"
        return str(value).replace("|", "\\|")
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    lines.extend("| " + " | ".join(cell(row[col]) for col in columns) + " |"
                 for _, row in frame.iterrows())
    return "\n".join(lines)


def conclusion(row: pd.Series) -> str:
    difference, low, high = (row.observed_mae_difference, row.boot_ci_low, row.boot_ci_high)
    if high < 0:
        verdict = "has lower test MAE than trends_only, and the exploratory bootstrap interval excludes zero"
    elif low > 0:
        verdict = "has higher test MAE than trends_only, and the exploratory bootstrap interval excludes zero"
    elif difference < 0:
        verdict = "has lower point-estimate test MAE, but does not show a clear improvement over trends_only because the bootstrap interval contains zero"
    else:
        verdict = "does not beat trends_only: its point-estimate test MAE is not lower and the bootstrap interval contains zero"
    return f"**{row.model} {verdict}** (difference {difference:+.6f}; 95% interval [{low:+.6f}, {high:+.6f}])."


def main() -> None:
    before = protected_snapshot()
    fit = source_constants("fit_models.py", ["TREND", "VAL_ORIGINS", "ALPHAS", "SEED"])
    forecast = source_constants("forecast.py", ["FORECAST_ORIGINS", "ALPHA", "SEED", "PRODUCTION_MODEL"])
    boot = source_constants("uncertainty.py", ["N_BOOT", "SEED", "LO", "HI"])
    assert fit["TREND"] == TREND_COLS
    assert fit["SEED"] == forecast["SEED"] == boot["SEED"] == 2026
    assert boot["N_BOOT"] == 1000
    assert forecast["PRODUCTION_MODEL"] == "trends_only"
    protocol = json.loads((ROOT / "outputs/models/protocol.json").read_text())
    assert protocol["val_origins"] == fit["VAL_ORIGINS"]
    assert protocol["grid"]["alpha"] == fit["ALPHAS"]
    cv_mae = original_cv(fit)

    panel = pd.read_parquet(ROOT / "outputs/models/panel.parquet")
    panel["origin_month"] = panel.origin_month.astype(str)
    assert not panel.duplicated(KEYS).any()
    assert panel.split.value_counts().to_dict() == {"train": 420, "test": 90, "purge": 60}
    targets = pd.read_csv(ROOT / "outputs/trends/targets_and_split.csv")
    target_check = panel[KEYS + ["target_growth", "split"]].merge(
        targets, on=KEYS, validate="one_to_one", suffixes=("_panel", "_source"))
    assert len(target_check) == len(panel)
    assert target_check.split_panel.equals(target_check.split_source)
    np.testing.assert_allclose(target_check.target_growth_panel, target_check.target_growth_source,
                               rtol=0, atol=1e-12)

    wide = load_trends(str(ROOT / "outputs/trends/trends_monthly.csv"))
    reconstructed = pd.DataFrame([trend_features(wide, row.slug, row.origin_month)
                                  for row in panel.itertuples()])
    np.testing.assert_allclose(panel[TREND_COLS], reconstructed[TREND_COLS],
                               rtol=0, atol=1e-12, equal_nan=True)
    brands = sorted(panel.slug.unique())
    features = pd.DataFrame([dict(seasonal_feature(wide, row.slug, row.origin_month), scope=row.split)
                             for row in panel.itertuples()]
                            + [dict(seasonal_feature(wide, slug, month), scope="future")
                               for month in forecast["FORECAST_ORIGINS"] for slug in brands])
    assert not features.duplicated(KEYS).any()
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(features, "seasonal_features.csv")
    missing = features[~features.seasonal_available].copy()
    write_csv(missing, "seasonal_missing.csv")
    augmented = panel.merge(features[KEYS + ["seasonal_growth"]], on=KEYS,
                            how="left", validate="one_to_one", sort=False)
    train, test = augmented.split == "train", augmented.split == "test"
    assert len(augmented) == len(panel) and train.sum() == 420 and test.sum() == 90
    if augmented.loc[test, "seasonal_growth"].isna().any():
        raise ValueError("Seasonal-naive cannot cover the exact 90 test rows; see seasonal_missing.csv")

    y = augmented.target_growth.astype(float)
    origin, split = augmented.origin_month.astype(str), augmented.split.astype(str)
    cols = fit["TREND"] + ["seasonal_growth"]
    X = augmented[cols].astype(float).replace([np.inf, -np.inf], np.nan)
    fold_rows = []
    for v in fit["VAL_ORIGINS"]:
        tr = (split == "train") & origin.apply(lambda u: shift(u, 3) <= v)
        va = origin == v
        assert tr.sum() >= 30 and va.sum() == 30
        assert origin[tr].max() <= shift(v, -3)
        fold_rows.append({"validation_origin": v, "latest_training_origin": origin[tr].max(),
                          "train_rows": int(tr.sum()), "validation_rows": int(va.sum())})
    folds = pd.DataFrame(fold_rows)
    write_csv(folds, "cv_folds.csv")
    grid, best = [], None
    for alpha in fit["ALPHAS"]:
        score = cv_mae(X, y, origin, split, None, 0, alpha)
        grid.append({"model": "trends_seasonal", "n_pca": 0, "alpha": alpha, "cv_mae": score})
        if np.isfinite(score) and (best is None or score < best[0]):
            best = (score, alpha)  # same ordered-grid tie rule as E
    if best is None:
        raise ValueError("No finite seasonal CV score")
    cv_score, alpha = best
    write_csv(pd.DataFrame(grid), "cv_grid.csv")
    pipeline = build_model_pipeline(cols, None, 0, alpha, seed=fit["SEED"])
    pipeline.fit(X[train], y[train])

    # One post-hoc evaluation per new arm; do not rerun E's existing arm.
    test_rows = augmented.loc[test, KEYS + ["target_growth"]].rename(columns={"target_growth": "y_true"})
    seasonal = test_rows.assign(y_pred=pipeline.predict(X[test]), model="trends_seasonal")
    naive = test_rows.assign(y_pred=X.loc[test, "seasonal_growth"].to_numpy(), model="seasonal_naive")
    predictions = pd.concat([naive, seasonal], ignore_index=True)
    existing = pd.read_csv(ROOT / "outputs/models/test_predictions.csv")
    reference = existing[existing.model == "trends_only"].copy()
    assert len(reference) == 90 and not reference.duplicated(KEYS).any()
    reference_check = test_rows.merge(reference, on=KEYS, validate="one_to_one",
                                     suffixes=("_panel", "_reference"))
    assert len(reference_check) == 90
    np.testing.assert_allclose(reference_check.y_true_panel, reference_check.y_true_reference,
                               rtol=0, atol=1e-12)
    for frame in [naive, seasonal]:
        assert set(map(tuple, frame[KEYS].to_numpy())) == set(map(tuple, reference[KEYS].to_numpy()))
    write_csv(predictions, "test_predictions_seasonal.csv")
    with (ROOT / "outputs/models/model_comparison.csv").open(newline="") as handle:
        reader = csv.DictReader(handle)
        metric_columns = reader.fieldnames
        reference_row = next(row for row in reader if row["model"] == "trends_only")
    comparisons = pd.DataFrame([reference_row, metrics("seasonal_naive", naive),
                                metrics("trends_seasonal", seasonal, alpha, cv_score)])[metric_columns]
    assert float(reference_row["alpha"]) == forecast["ALPHA"]
    write_csv(comparisons, "model_comparison.csv")
    bootstrap = cluster_bootstrap(predictions, reference, boot)
    write_csv(bootstrap, "mae_difference_bootstrap.csv")

    # Identical forecast eligibility to forecast.py, fixed seasonal CV alpha.
    future, forecast_fits = [], []
    for month in forecast["FORECAST_ORIGINS"]:
        eligible = origin.apply(lambda u: shift(u, 3) <= month)
        assert all(shift(u, 3) <= month for u in origin[eligible])
        fitted = build_model_pipeline(cols, None, 0, alpha, seed=fit["SEED"])
        fitted.fit(X[eligible], y[eligible])
        forecast_fits.append({"forecast_origin": month, "n_train_rows": int(eligible.sum()),
                              "latest_training_origin": origin[eligible].max(), "alpha": alpha})
        for slug in brands:
            current = trend_features(wide, slug, month)
            if not np.isfinite([current[c] for c in TREND_COLS]).all():
                continue  # same Trends availability rule as forecast.py
            value = seasonal_feature(wide, slug, month)["seasonal_growth"]
            current["seasonal_growth"] = value
            value_ridge = float(fitted.predict(pd.DataFrame([current])[cols])[0])
            future.append({"slug": slug, "forecast_origin": month, "predicted_growth": value_ridge,
                           "model": "trends_seasonal", "n_train_rows": int(eligible.sum())})
            future.append({"slug": slug, "forecast_origin": month, "predicted_growth": value,
                           "model": "seasonal_naive", "n_train_rows": 0})
    future = pd.DataFrame(future)
    assert len(future) == len(brands) * len(forecast["FORECAST_ORIGINS"]) * 2
    write_csv(future, "future_forecasts_seasonal.csv")
    write_csv(pd.DataFrame(forecast_fits), "forecast_fits.csv")

    latest = max(forecast["FORECAST_ORIGINS"])
    if latest != "2026-10":
        raise ValueError("This requested comparison is fixed at origin 2026-10")
    e_forecasts = pd.read_csv(ROOT / "outputs/models/future_forecasts.csv")
    e_latest = e_forecasts[(e_forecasts.forecast_origin == latest) & (e_forecasts.model == "trends_only")]
    assert len(e_latest) == 30 and e_latest.slug.is_unique
    watchlist = pd.read_csv(ROOT / "outputs/models/watchlist.csv")
    watchlist = watchlist[watchlist.forecast_origin == latest]
    match = watchlist.merge(e_latest, on=["slug", "forecast_origin"], validate="one_to_one",
                            suffixes=("_watch", "_full"))
    assert len(match) == len(watchlist)
    np.testing.assert_allclose(match.predicted_growth_watch, match.predicted_growth_full,
                               rtol=0, atol=1e-12)
    comparison = e_latest[["slug", "forecast_origin", "predicted_growth"]].rename(
        columns={"predicted_growth": "e_predicted_growth"})
    pivot = future[future.forecast_origin == latest].pivot(
        index="slug", columns="model", values="predicted_growth").reset_index()
    comparison = comparison.merge(pivot, on="slug", validate="one_to_one")
    comparison = comparison.merge(watchlist[["slug", "rank_side"]], on="slug", how="left",
                                   validate="one_to_one")
    comparison["in_e_watchlist"] = comparison.rank_side.notna()
    comparison["rank_side"] = comparison.rank_side.fillna("not_listed")
    for arm in ["seasonal_naive", "trends_seasonal"]:
        flag = pd.Series(pd.NA, index=comparison.index, dtype="boolean")
        valid = np.isfinite(comparison[arm]) & np.isfinite(comparison.e_predicted_growth)
        flag.loc[valid] = (np.sign(comparison.loc[valid, arm]) !=
                           np.sign(comparison.loc[valid, "e_predicted_growth"]))
        comparison[f"{arm}_sign_differs_from_e"] = flag
    comparison["any_sign_disagreement"] = comparison[
        ["seasonal_naive_sign_differs_from_e", "trends_seasonal_sign_differs_from_e"]].any(axis=1)
    comparison = comparison.sort_values("slug").reset_index(drop=True)
    disagreements = comparison[comparison.any_sign_disagreement].copy()
    write_csv(comparison, "watchlist_comparison_2026-10.csv")
    write_csv(disagreements, "sign_disagreements_2026-10.csv")

    after = protected_snapshot()
    assert before == after, "An existing source/output file changed"
    inputs = ["src/models/e_common.py", "src/models/fit_models.py", "src/models/forecast.py",
              "src/models/uncertainty.py", "outputs/trends/trends_monthly.csv",
              "outputs/trends/targets_and_split.csv", "outputs/models/panel.parquet",
              "outputs/models/model_comparison.csv", "outputs/models/test_predictions.csv",
              "outputs/models/future_forecasts.csv", "outputs/models/watchlist.csv"]
    meta = {
        "analysis_status": STATUS, "purpose": "Exploratory sensitivity added after locked-test scoring",
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "seasonal_formula": "log1p(mean(GT[t-11..t-9])) - log1p(mean(GT[t-14..t-12]))",
        "latest_feature_offset_months": -9, "strict_six_month_availability": True,
        "trend_columns": fit["TREND"], "seasonal_columns": cols,
        "val_origins": fit["VAL_ORIGINS"], "alphas": fit["ALPHAS"], "seed": fit["SEED"],
        "cv_function": "fit_models.py:cv_mae and plus_months, AST-loaded definitions only",
        "selected_alpha": alpha, "selected_cv_mae": cv_score,
        "split_counts": panel.split.value_counts().to_dict(),
        "test_origins": sorted(reference.origin_month.unique()),
        "future_origins": forecast["FORECAST_ORIGINS"], "reference_forecast_alpha": forecast["ALPHA"],
        "bootstrap": boot, "reference": "E's stored trends_only test predictions",
        "seasonal_unavailable_rows": len(missing), "seasonal_audited_rows": len(features),
        "watchlist_rows": len(watchlist), "full_comparison_rows": len(comparison),
        "original_files_unchanged": True, "protected_files": before,
        "input_sha256": {path: file_hash(ROOT / path) for path in inputs},
        "analysis_code_sha256": file_hash(Path(__file__)),
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "pandas": pd.__version__, "scipy": scipy.__version__, "scikit_learn": sklearn.__version__},
    }
    (OUT / "analysis_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    display_columns = ["slug", "e_predicted_growth", "seasonal_naive", "trends_seasonal",
                       "seasonal_naive_sign_differs_from_e", "trends_seasonal_sign_differs_from_e"]
    metric_display = ["model", "alpha", "cv_mae", "test_mae", "spearman_2026-05",
                      "spearman_2026-06", "spearman_2026-07", "pred_sd", "n_test"]
    boot_display = ["model", "observed_mae_difference", "boot_ci_low", "boot_ci_high",
                    "interval_contains_zero"]
    verdicts = "\n\n".join(conclusion(row) for _, row in bootstrap.iterrows())
    readme = f'''# Post-hoc seasonal sensitivity analysis

**Status: post-hoc, exploratory.** This analysis was added after E's locked test
had already been scored. It is not a predeclared arm, a new independent test,
or a replacement for E's production model. Every generated CSV includes an
`analysis_status=post-hoc` label; all files are isolated in this directory.

## Post-hoc purpose and formulas

Recent-lag predictors may miss a November-January gifting pattern at the October
2026 origin (e.g. Jo Malone, Trudon and Jellycat). This is a sensitivity question,
not evidence in advance that these brands will rise.

For origin t, the unchanged target is:

`target(t) = log1p(mean GT[t+1..t+3]) - log1p(mean GT[t-2..t])`

The added feature and no-fit benchmark are:

`seasonal_growth(t) = log1p(mean GT[t-11..t-9]) - log1p(mean GT[t-14..t-12])`

`seasonal_naive prediction(t) = seasonal_growth(t)`

This is last year's growth over the same target calendar window. All six source
months must be observed and finite; otherwise the feature is unavailable, not a
partial-window mean. The newest source month is t-9. At t=2026-10 the numerator
is Nov 2025-Jan 2026 and the denominator is Aug-Oct 2025. The feature uses only
past months, although Google Trends' full-window normalisation still has the
source look-ahead limitation documented by E.

## Post-hoc protocol (E's settings retained)

- Reuse the frozen 570-row panel and its original split: 420 train, 60 purge,
  and the same 90 test rows. No exclusions or target changes.
- `trends_seasonal` uses E's eight Trends columns plus `seasonal_growth`.
  `e_common.build_model_pipeline` provides median imputation, standardisation
  and Ridge; preprocessing is fitted inside each fold. No PCA.
- Constants are read from `fit_models.py`, `forecast.py` and `uncertainty.py`
  without importing their experiment bodies. E's actual `cv_mae` function and
  month helper are reused through their AST definitions.
- Validation origins: {', '.join(fit['VAL_ORIGINS'])}; alpha grid: {fit['ALPHAS']}.
  Each fold admits only train origins u with u+3 <= v. Alpha ties follow E's
  ordered-grid rule. Selected seasonal alpha: **{alpha:g}**, CV MAE **{cv_score:.6f}**.
- Each new arm is evaluated once on the previously scored 90 rows. The
  `trends_only` metrics row and predictions are copied from E, not rerun.
  `model_comparison.csv` retains E's metric columns plus the post-hoc label.

{markdown(folds, ['validation_origin', 'latest_training_origin', 'train_rows', 'validation_rows'])}

## Post-hoc test results

{markdown(comparisons, metric_display)}

Brand-cluster bootstrap follows `uncertainty.py`: resample all 30 brands with
replacement, retaining all three rows per drawn brand, **{boot['N_BOOT']} draws,
seed {boot['SEED']}**, percentile interval [{boot['LO']}, {boot['HI']}]. The
reference is E's stored `trends_only` predictions. Difference is seasonal-arm
MAE minus trends_only MAE, so negative favours the seasonal arm.

{markdown(bootstrap, boot_display)}

{verdicts}

These intervals are exploratory: the seasonal hypothesis was added after seeing
the locked evaluation and is not adjusted for post-hoc model exploration.
**May-July test origins contain little holiday seasonality**: their target
windows run June-August, July-September and August-October, excluding the
November-January gifting window. This test cannot establish holiday forecasting
performance; any October sign change is a sensitivity result, not validation.

## Post-hoc availability and forecasts

Seasonal availability was checked for **{len(features)} brand-origins** (570
panel rows and 90 future rows). **{len(missing)} cannot be computed**; every
unavailable case and its missing source months is in `seasonal_missing.csv`
(headers only when none are missing). All source windows are in `seasonal_features.csv`.

For each `FORECAST_ORIGINS` value, refit the seasonal arm at its fixed CV alpha
on every panel row u whose label is observable by the end of t (`u+3 <= t`),
exactly as `forecast.py` does. This can include old purge/test rows once their
labels are known; it does not change the backtest. `future_forecasts_seasonal.csv`
contains both seasonal arms for {', '.join(forecast['FORECAST_ORIGINS'])}; the
naive arm has zero fitted training rows.

{markdown(pd.DataFrame(forecast_fits), ['forecast_origin', 'n_train_rows', 'latest_training_origin', 'alpha'])}

## Post-hoc sign disagreements at 2026-10

`watchlist_comparison_2026-10.csv` covers all 30 brands. E's watchlist contains
only {len(watchlist)}; the other forecasts are read from E's full
`future_forecasts.csv`, with matching watchlist values verified. Flags compare
`sign(prediction)` with E (zero is a separate sign); either seasonal arm can
trigger the list below. Full values/flags remain in the comparison CSV.

{markdown(disagreements, display_columns) if len(disagreements) else 'No sign disagreements.'}

## Run the post-hoc analysis

```bash
python -B src/models/seasonal_sensitivity.py
```

Dependencies: NumPy, pandas, SciPy, scikit-learn and pyarrow (to read the frozen
panel). Executed versions and input/code hashes are in `analysis_meta.json`.
No data collection or image inference is required. Existing model sources,
outputs, splits and E's watchlist are verified unchanged. The two new seasonal
arms remain post-hoc sensitivities; the production choice is unchanged.
'''
    (OUT / "README.md").write_text(readme)
    assert before == protected_snapshot()
    print("POST-HOC seasonal sensitivity: metrics (trends_only copied for reference)")
    print(comparisons.to_string(index=False))
    print("\nPOST-HOC brand-cluster bootstrap versus trends_only")
    print(bootstrap.to_string(index=False))
    print("\nPOST-HOC sign-disagreement list at 2026-10 (either seasonal arm)")
    print(disagreements[display_columns].to_string(index=False) if len(disagreements) else "None")
    print(f"\nPOST-HOC seasonal feature unavailable: {len(missing)} / {len(features)} brand-origins")


if __name__ == "__main__":
    main()
