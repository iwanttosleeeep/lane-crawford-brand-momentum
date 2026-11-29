"""Shared helpers for Part E: month arithmetic and Trends feature definitions.

Kept separate so that build_panel.py and forecast.py use exactly the same
feature definitions.
"""

import numpy as np
import pandas as pd

TREND_COLS = ["lag_0", "lag_1", "lag_2", "roll3", "roll6",
              "growth_1", "growth_2", "growth_3"]


def shift(month: str, k: int) -> str:
    """Return YYYY-MM shifted by k months (k may be negative)."""
    y, m = int(month[:4]), int(month[5:])
    m += k
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"


def load_trends(path: str, last_complete_month: str = "2026-10") -> pd.DataFrame:
    """Wide slug x month Trends table, incomplete final month removed."""
    tr = pd.read_csv(path)
    tr["month"] = tr["month"].astype(str)
    tr = tr[["slug", "month", "trend_value"]].dropna()
    tr = tr[tr["month"] <= last_complete_month]
    return tr.pivot(index="slug", columns="month", values="trend_value").sort_index()


def trend_features(wide: pd.DataFrame, slug: str, t: str) -> dict:
    """Lags, rolling means and log growth at origin t. Past-only by construction."""
    row = wide.loc[slug] if slug in wide.index else pd.Series(dtype=float)

    def v(mm):
        return row.get(mm, np.nan)

    v0, v1, v2, v3 = v(t), v(shift(t, -1)), v(shift(t, -2)), v(shift(t, -3))
    win3 = [v(shift(t, -k)) for k in range(3)]
    win6 = [v(shift(t, -k)) for k in range(6)]

    def g(a, b):
        return np.log1p(a) - np.log1p(b) if np.isfinite([a, b]).all() else np.nan

    return {
        "lag_0": v0, "lag_1": v1, "lag_2": v2,
        "roll3": float(np.nanmean(win3)) if not np.all(np.isnan(win3)) else np.nan,
        "roll6": float(np.nanmean(win6)) if not np.all(np.isnan(win6)) else np.nan,
        "growth_1": g(v0, v1), "growth_2": g(v1, v2), "growth_3": g(v2, v3),
    }


# ---------------------------------------------------------------------------
# Panel construction, shared by the 30-brand training panel and the four
# candidate brands so that both use exactly the same definitions.
# ---------------------------------------------------------------------------

def image_window(images, slug: str, t: str, cols) -> dict:
    """Average each image feature over t-2..t; count the months with data."""
    months = [t, shift(t, -1), shift(t, -2)]
    sub = images[(images["slug"] == slug) & (images["month"].isin(months))]
    sub = sub.set_index("month").reindex(months)
    avail = sub["image_data_available"].fillna(0).astype(int).to_numpy()
    out = {"img_months_available": int(avail.sum())}
    if avail.sum() == 0:
        for c in cols:
            out[c] = np.nan
        return out
    use = sub.iloc[avail.astype(bool)]
    for c in cols:
        out[c] = float(np.nanmean(use[c].to_numpy(float))) if c in use.columns else np.nan
    return out


def visual_change(images, slug: str, t: str, clip_cols) -> float:
    """1 - cosine(CLIP mean at t, mean of available t-1 and t-2 means)."""
    months = [t, shift(t, -1), shift(t, -2)]
    sub = images[(images["slug"] == slug) & (images["month"].isin(months))]
    sub = sub.set_index("month").reindex(months)
    if sub.loc[t, "image_data_available"] != 1:
        return np.nan
    cur = np.nan_to_num(sub.loc[t, clip_cols].to_numpy(float))
    prior = [np.nan_to_num(sub.loc[m, clip_cols].to_numpy(float)) for m in months[1:]
             if sub.loc[m, "image_data_available"] == 1]
    if not prior:
        return np.nan
    prior = np.nanmean(np.vstack(prior), axis=0)
    denom = np.linalg.norm(cur) * np.linalg.norm(prior)
    if denom == 0:
        return np.nan
    return float(1 - np.dot(cur, prior) / denom)


def build_panel_rows(targets, trends_wide, images, blocks) -> pd.DataFrame:
    """One row per (slug, origin_month). `blocks` maps group name -> column list."""
    cols = [c for group in blocks.values() for c in group]
    rows = []
    for _, r in targets.iterrows():
        slug, t = r["slug"], str(r["origin_month"])
        rec = {"slug": slug, "origin_month": t,
               "target_growth": r.get("target_growth", np.nan),
               "split": r.get("split", "external")}
        rec.update(trend_features(trends_wide, slug, t))
        rec.update(image_window(images, slug, t, cols))
        rec["clip_visual_change"] = visual_change(images, slug, t, blocks["clip"])
        rows.append(rec)
    return pd.DataFrame(rows)


def build_model_pipeline(cols, pca_cols, n_pca, alpha, seed: int = 2026):
    """Scale every block, compress only `pca_cols` with PCA, then Ridge.

    Shared by fit_models.py (30-brand ladder) and the candidate-brand scoring so
    the two cannot drift apart.
    """
    from sklearn.compose import ColumnTransformer
    from sklearn.decomposition import PCA
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    pca_cols = [c for c in (pca_cols or []) if c in cols]
    rest = [c for c in cols if c not in pca_cols]
    parts = []
    if pca_cols:
        parts.append(("clip_pca", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
            ("pca", PCA(n_components=min(n_pca, len(pca_cols)), random_state=seed)),
        ]), pca_cols))
    if rest:
        parts.append(("rest", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]), rest))
    return Pipeline([("prep", ColumnTransformer(parts, remainder="drop")),
                     ("ridge", Ridge(alpha=alpha))])
