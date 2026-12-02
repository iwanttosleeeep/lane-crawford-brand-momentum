"""Part E — figures for the report and slides.

Run after fit_models.py and forecast.py.

    python src/models/make_figures.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = "outputs/models"
FIG = f"{OUT}/figures"
os.makedirs(FIG, exist_ok=True)

INK, INK2, MUTED = "#1a1a19", "#4a4a4a", "#8a8984"
SURF, GRID = "#fcfcfb", "#e6e5e1"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": False, "legend.frameon": False, "savefig.dpi": 200,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
})

res = pd.read_csv(f"{OUT}/model_comparison.csv").sort_values("test_mae")
pred = pd.read_csv(f"{OUT}/test_predictions.csv")
watch = pd.read_csv(f"{OUT}/watchlist.csv")

LABEL = {
    "trends_only": "Trends only",
    "trends_semantic": "Trends + 8 semantic scores",
    "mean_only": "Predict the mean",
    "trends_clip": "Trends + CLIP",
    "trends_clip_yolo": "Trends + CLIP + YOLO",
    "trends_clip_yolo_ocr": "Trends + CLIP + YOLO + OCR",
    "image_only": "Images only",
}

# ---------------------------------------------------- figure 1: MAE by model --
fig, ax = plt.subplots(figsize=(9, 4.8))
r = res.copy()
r["label"] = r.model.map(LABEL)
colors = [BLUE if m == "trends_only" else (MUTED if m == "mean_only" else ORANGE)
          for m in r.model]
y = np.arange(len(r))[::-1]
ax.barh(y, r.test_mae, color=colors, height=0.6)
for yy, v in zip(y, r.test_mae):
    ax.text(v + 0.004, yy, f"{v:.4f}", va="center", fontsize=9, color=INK2,
            bbox=dict(facecolor=SURF, edgecolor="none", pad=0.8))
ax.set_yticks(y)
ax.set_yticklabels(r.label, fontsize=9.5)
ax.set_xlabel("Mean absolute error on the locked test set (90 brand-months)")
ax.axvline(0.2296, color=AQUA, lw=1.2, ls="--")
ax.text(0.2312, -0.55, "Part B persistence", color=AQUA, fontsize=8.5, va="bottom", ha="left",
        bbox=dict(facecolor=SURF, edgecolor="none", pad=1.5))
ax.set_xlim(0, 0.29)
ax.grid(axis="x", color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.set_title("Image features do not improve on the Trends-only baseline")
fig.text(0.01, -0.02, "Lower is better. Every arm is scored on the same 90 held-out brand-months "
                      "(2026-05 to 2026-07).", fontsize=8, color=MUTED)
fig.tight_layout()
fig.savefig(f"{FIG}/fig1_model_comparison.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------- figure 2: predictions vs actual --
pairs = [("trends_only", "Trends only", BLUE), ("trends_clip", "Trends + CLIP", ORANGE)]
fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), sharex=True, sharey=True)
# Full observed range across both panels; do not clip the extreme outcomes.
panel = pred[pred.model.isin([m for m, _, _ in pairs])]
lo = min(panel.y_true.min(), panel.y_pred.min())
hi = max(panel.y_true.max(), panel.y_pred.max())
pad = 0.05 * (hi - lo)
lim = (lo - pad, hi + pad)
for ax, (m, label, c) in zip(axes, pairs):
    d = pred[pred.model == m]
    ax.scatter(d.y_true, d.y_pred, s=16, color=c, alpha=0.75, edgecolor="none")
    ax.plot(lim, lim, color=MUTED, lw=0.9, ls="--")
    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ax.set_title(label)
    ax.set_xlabel("Observed growth")
    ax.grid(color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    mae = np.mean(np.abs(d.y_pred - d.y_true))
    corr = np.corrcoef(d.y_true, d.y_pred)[0, 1]
    ax.text(0.04, 0.95, f"MAE {mae:.3f}\ncorr {corr:.2f}", transform=ax.transAxes,
            va="top", fontsize=9, color=INK2)
axes[0].set_ylabel("Predicted growth")
fig.suptitle("Adding CLIP flattens the predictions toward the mean", x=0.01, y=1.02,
             ha="left", fontsize=12, fontweight="bold")
fig.text(0.01, -0.04, "Each point is one brand-month from the locked test set. "
                      "The dashed line marks perfect prediction.", fontsize=8, color=MUTED)
fig.tight_layout()
fig.savefig(f"{FIG}/fig2_predictions_vs_actual.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------- figure 3: watchlist --
fig, ax = plt.subplots(figsize=(8.6, 5.6))
w = watch.copy()
w["lab"] = (w.rank_side.map({"rising": "▲ ", "declining": "▼ "}) + w.slug)
w = w.sort_values("predicted_growth")
y = np.arange(len(w))
ax.barh(y, w.predicted_growth,
        color=[AQUA if v > 0 else ORANGE for v in w.predicted_growth], height=0.62)
ax.axvline(0, color=INK2, lw=1.0)
ax.set_yticks(y)
ax.set_yticklabels(w.lab, fontsize=9)
ax.set_xlabel("Predicted growth over the next three months vs the previous three")
origin = watch.forecast_origin if "forecast_origin" in watch else None
ax.set_title(f"Rising and declining brands at forecast origin {pd.read_csv(f'{OUT}/future_forecasts.csv').forecast_origin.max()}")
ax.grid(axis="x", color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.text(0.01, -0.02, "Trends-only model refitted on all training origins. Forecasts beyond the "
                      "test window are not validated.", fontsize=8, color=MUTED)
fig.tight_layout()
fig.savefig(f"{FIG}/fig3_watchlist.png", bbox_inches="tight")
plt.close(fig)

print("figures written to", FIG)
