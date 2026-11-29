"""Part E — fit and evaluate the multimodal ladder.

Protocol (README §4):
  * fixed, locked split: train origins 2025-01..2026-02, purge 2026-03/04,
    test 2026-05..07 (90 rows)
  * hyperparameters chosen by calendar-month-grouped, purged, expanding-window CV
    with validation origins 2025-10, 2025-12, 2026-02 and the rule u + 3 <= v
  * imputation and scaling are fitted inside each CV training fold and inside the
    final training block; PCA is applied to the CLIP embedding block only, and is
    also fitted inside the fold
  * every arm is scored on exactly the same 90 test rows

Run from the repository root after build_panel.py:

    python src/models/fit_models.py
"""

import json
import os

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

SEED = 2026
BASELINE = "outputs/trends/baseline_predictions.csv"
OUT = "outputs/models"
os.makedirs(OUT, exist_ok=True)

panel = pd.read_parquet(f"{OUT}/panel.parquet")

TREND = ["lag_0", "lag_1", "lag_2", "roll3", "roll6", "growth_1", "growth_2", "growth_3"]
CLIP = [c for c in panel.columns if c.startswith("clip_") and not c.startswith("clip_sem_")]
SEM = sorted(c for c in panel.columns if c.startswith("clip_sem_"))
YOLO = sorted(c for c in panel.columns if c.startswith("yolo_"))
OCR = sorted(c for c in panel.columns if c.startswith("ocr_"))
CHANGE = ["clip_visual_change"]

VAL_ORIGINS = ["2025-10", "2025-12", "2026-02"]
ALPHAS = [0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0]
PCA_GRID = [1, 2, 3, 5, 10, 20]

# Every arm names the blocks it uses and, optionally, which block is compressed.
ARMS = {
    "trends_only":          dict(blocks=[TREND], pca_block=None),
    "trends_clip":          dict(blocks=[TREND, CLIP], pca_block=CLIP),
    "trends_clip_yolo":     dict(blocks=[TREND, CLIP, YOLO], pca_block=CLIP),
    "trends_clip_yolo_ocr": dict(blocks=[TREND, CLIP, YOLO, OCR], pca_block=CLIP),
    "trends_semantic":      dict(blocks=[TREND, SEM, CHANGE], pca_block=None),
    "image_only":           dict(blocks=[CLIP, YOLO, OCR], pca_block=CLIP),
}


def plus_months(m: str, k: int) -> str:
    y, mo = int(m[:4]), int(m[5:])
    mo += k
    y += (mo - 1) // 12
    mo = (mo - 1) % 12 + 1
    return f"{y:04d}-{mo:02d}"


def build_pipeline(cols, pca_cols, n_pca, alpha):
    """Scale every block; compress only the named block with PCA."""
    pca_cols = [c for c in (pca_cols or []) if c in cols]
    rest = [c for c in cols if c not in pca_cols]
    parts = []
    if pca_cols:
        parts.append(("clip_pca", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
            ("pca", PCA(n_components=min(n_pca, len(pca_cols)), random_state=SEED)),
        ]), pca_cols))
    if rest:
        parts.append(("rest", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]), rest))
    return Pipeline([("prep", ColumnTransformer(parts, remainder="drop")),
                     ("ridge", Ridge(alpha=alpha))])


def cv_mae(X, y, origin, split, pca_cols, n_pca, alpha):
    maes = []
    for v in VAL_ORIGINS:
        tr = (split == "train") & (origin.apply(lambda u: plus_months(u, 3) <= v))
        va = origin == v
        if tr.sum() < 30 or va.sum() == 0:
            continue
        pipe = build_pipeline(list(X.columns), pca_cols, n_pca, alpha)
        pipe.fit(X[tr], y[tr])
        maes.append(float(np.mean(np.abs(pipe.predict(X[va]) - y[va]))))
    return float(np.mean(maes)) if maes else np.nan


results, preds_all, cv_log = [], [], []
y = panel["target_growth"].astype(float)
origin = panel["origin_month"].astype(str)
split = panel["split"].astype(str)

for arm, spec in ARMS.items():
    cols = []
    for b in spec["blocks"]:
        cols += [c for c in b if c in panel.columns]
    X = panel[cols].astype(float).replace([np.inf, -np.inf], np.nan)
    pca_cols = spec["pca_block"]

    grid = ([(None, a) for a in ALPHAS] if not pca_cols
            else [(k, a) for k in PCA_GRID for a in ALPHAS])

    best = None
    for n_pca, alpha in grid:
        mae = cv_mae(X, y, origin, split, pca_cols, n_pca, alpha)
        cv_log.append({"arm": arm, "n_pca": n_pca or 0, "alpha": alpha, "cv_mae": mae})
        if np.isfinite(mae) and (best is None or mae < best[0]):
            best = (mae, n_pca, alpha)

    cv_score, n_pca, alpha = best
    tr, te = split == "train", split == "test"
    pipe = build_pipeline(cols, pca_cols, n_pca or 0, alpha)
    pipe.fit(X[tr], y[tr])
    pred = pipe.predict(X[te])

    sub = panel.loc[te, ["slug", "origin_month", "target_growth"]].copy()
    sub["y_true"] = sub.pop("target_growth")
    sub["y_pred"] = pred
    sub["model"] = arm
    preds_all.append(sub)

    sp = {m: float(spearmanr(g.y_true, g.y_pred).statistic)
          for m, g in sub.groupby("origin_month")}
    results.append({
        "model": arm, "n_predictors": len(cols),
        "pca_components": n_pca or 0, "alpha": alpha,
        "cv_mae": round(cv_score, 4),
        "test_mae": round(float(np.mean(np.abs(pred - sub.y_true))), 4),
        "spearman_2026-05": round(sp.get("2026-05", np.nan), 3),
        "spearman_2026-06": round(sp.get("2026-06", np.nan), 3),
        "spearman_2026-07": round(sp.get("2026-07", np.nan), 3),
        "n_test": int(te.sum()),
        "pred_sd": round(float(np.std(pred)), 4),
    })

# Reference arm: predict the training mean (no predictors at all).
train_mean = float(y[split == "train"].mean())
te_rows = panel[split == "test"]
mean_pred = np.full(len(te_rows), train_mean)
sub = te_rows[["slug", "origin_month", "target_growth"]].copy()
sub["y_true"] = sub.pop("target_growth")
sub["y_pred"] = mean_pred
sub["model"] = "mean_only"
preds_all.append(sub)
results.append({"model": "mean_only", "n_predictors": 0, "pca_components": 0,
                "alpha": 0.0, "cv_mae": float("nan"),
                "test_mae": round(float(np.mean(np.abs(mean_pred - sub.y_true))), 4),
                "spearman_2026-05": float("nan"), "spearman_2026-06": float("nan"),
                "spearman_2026-07": float("nan"), "n_test": int(len(sub)),
                "pred_sd": 0.0})

# Univariate screen: how much signal does each image feature carry on its own?
train_df = panel[split == "train"]
img_cols = [c for c in panel.columns
            if c.startswith(("clip_sem_", "yolo_", "ocr_", "clip_visual"))]
screen = []
for c in img_cols:
    v = train_df[c]
    if v.notna().sum() > 100 and v.std() > 0:
        screen.append({"feature": c,
                       "spearman_with_target": round(float(
                           spearmanr(v.fillna(v.median()), train_df["target_growth"]).statistic), 3)})
pd.DataFrame(screen).sort_values("spearman_with_target").to_csv(
    f"{OUT}/univariate_screen.csv", index=False)

res = pd.DataFrame(results).sort_values("test_mae")
res.to_csv(f"{OUT}/model_comparison.csv", index=False)
pd.concat(preds_all).to_csv(f"{OUT}/test_predictions.csv", index=False)
pd.DataFrame(cv_log).to_csv(f"{OUT}/cv_grid.csv", index=False)

# Reference: Part B's matched-history baseline on the same rows.
base = pd.read_csv(BASELINE)
base = base[(base.training_window == "matched_history") & (base.model == "ridge")]
base = base[["slug", "origin_month", "y_true", "y_pred"]]
sp_b = {m: float(spearmanr(g.y_true, g.y_pred).statistic)
        for m, g in base.groupby("origin_month")}
ref = pd.DataFrame([{
    "model": "B_ridge_matched (reference)",
    "test_mae": round(float(np.mean(np.abs(base.y_pred - base.y_true))), 4),
    "spearman_2026-05": round(sp_b["2026-05"], 3),
    "spearman_2026-06": round(sp_b["2026-06"], 3),
    "spearman_2026-07": round(sp_b["2026-07"], 3),
    "n_test": int(len(base))}])
ref.to_csv(f"{OUT}/baseline_reference.csv", index=False)

print("\nPart B reference:")
print(ref.to_string(index=False))
print("\nModel comparison (locked test set, 90 rows):")
print(res.to_string(index=False))
json.dump({"seed": SEED, "val_origins": VAL_ORIGINS,
           "grid": {"alpha": ALPHAS, "pca": PCA_GRID}},
          open(f"{OUT}/protocol.json", "w"), indent=2)
