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
