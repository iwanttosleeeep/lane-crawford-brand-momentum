"""Report figures, drawn only from frozen repository outputs."""
import json, sys, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = sys.argv[1]; OUT = sys.argv[2]
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6})
BLUE, ORANGE, GREY, GREEN = "#2F64C4", "#B85A12", "#7C818B", "#2E7D4F"

# Fig 1: test MAE on the same 90 rows
m = pd.read_csv(f"{R}/outputs/models/model_comparison_with_benchmarks.csv").set_index("model").test_mae
b = pd.read_csv(f"{R}/outputs/trends/baseline_metrics.csv")
ext = float(b[(b.model == "ridge") & (b.training_window == "extended_history")].MAE.iloc[0])
per = float(b[b.model == "persistence"].MAE.iloc[0])
rows = [("Ridge, Trends, longer history", ext, BLUE), ("Chronos-T5-small (zero-shot)", m["B_chronos_t5_small"], BLUE),
        ("Ridge, Trends only", m["trends_only"], BLUE), ("  + CLIP embedding", m["trends_clip"], ORANGE),
        ("  + CLIP semantic scores", m["trends_semantic"], ORANGE), ("No change (predict 0)", per, GREY),
        ("  + CLIP + YOLO", m["trends_clip_yolo"], ORANGE), ("  + CLIP + YOLO + OCR", m["trends_clip_yolo_ocr"], ORANGE),
        ("Training mean", m["mean_only"], GREY), ("Images only", m["image_only"], ORANGE),
        ("Growth continuation", m["B_growth_continuation"], GREY)]
fig, ax = plt.subplots(figsize=(3.45, 2.25))
for i, (lab, v, c) in enumerate(rows):
    ax.barh(i, v, color=c, height=0.62); ax.text(v + 0.004, i, f"{v:.3f}", va="center", fontsize=6.3)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=6.5); ax.invert_yaxis()
ax.set_xlim(0, 0.47); ax.set_xlabel("Test MAE, 90 brand-months", fontsize=6.5)
ax.axvline(m["trends_only"], color=BLUE, lw=0.6, ls=":")
fig.tight_layout(pad=0.3); fig.savefig(f"{OUT}/fig_mae.pdf")

# Fig 2: October 2026 watchlist
w = pd.DataFrame(json.load(open(f"{R}/outputs/dashboard/watchlist.json"))["rows"])
col = {"Sustained": GREEN, "Peak risk": ORANGE, "Rebound candidate": BLUE, "Cooling": GREY}
fig, ax = plt.subplots(figsize=(3.45, 2.35))
ax.axhline(0, color="#999", lw=0.5); ax.axvline(0, color="#999", lw=0.5)
for q, g in w.groupby("quadrant"):
    ax.scatter(g.search_yoy, g.model_forecast, s=12, color=col[q], label=f"{q} ({len(g)})", zorder=3, edgecolor="white", lw=0.3)
for _, r in w.iterrows():
    if r.slug in ("fortnum-mason", "trudon", "christofle", "tom-dixon", "aesop", "artemide", "jo-malone-london"):
        t = r.brand + (" ‡" if r.topic_shift_unconfirmed else "")
        off = {"trudon": (4, -3), "tom-dixon": (3, 4), "christofle": (4, -7)}.get(r.slug, (3, 2))
        ax.annotate(t, (r.search_yoy, r.model_forecast), xytext=off, textcoords="offset points", fontsize=5.6,
                    ha="right" if off[0] < 0 else "left")
ax.set_xlabel("Search vs same months last year (log1p change)"); ax.set_ylabel("Forecast, Nov 2026–Jan 2027")
ax.legend(fontsize=5.6, frameon=False, loc="upper left", handletextpad=0.2, borderaxespad=0.2)
fig.tight_layout(pad=0.3); fig.savefig(f"{OUT}/fig_watch.pdf")
print("ok", len(w), w.quadrant.value_counts().to_dict())

# Fig 3: topic series vs plain-name query (level-shift check)
tm = pd.read_csv(f"{R}/outputs/trends/trends_monthly.csv")
fig, axs = plt.subplots(1, 2, figsize=(3.45, 1.45), sharey=True)
for ax, (slug, name, q) in zip(axs, [("artemide", "Artemide", "query_1"), ("jo-malone-london", "Jo Malone London", "query_2")]):
    s = tm[(tm.slug == slug) & (tm.month <= "2026-10")]
    qq = pd.read_csv(f"{R}/outputs/trends/level_shift_check/series/{slug}__{q}.csv"); qq = qq[qq.month <= "2026-10"]
    x = pd.to_datetime(s.month); xq = pd.to_datetime(qq.month)
    ax.plot(x, s.trend_value, color=ORANGE, lw=0.9, label="Topic series (used)")
    ax.plot(xq, qq.value, color=GREY, lw=0.9, label="Plain-name search")
    ax.set_title(name, fontsize=6.8, pad=2); ax.tick_params(labelsize=5.8)
    ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(2)); ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
axs[0].set_ylabel("Trends (0–100)", fontsize=6.3)
axs[0].legend(fontsize=5.4, frameon=False, loc="upper left", handlelength=1.2, borderaxespad=0.1)
fig.tight_layout(pad=0.3, w_pad=0.6); fig.savefig(f"{OUT}/fig_shift.pdf")

# Fig 4: CLIP theme profile by watchlist group (portfolio z-scores, brand means)
import numpy as np
t = pd.DataFrame(json.load(open(f"{R}/outputs/dashboard/themes.json"))["rows"]).set_index("slug")
th = ["Product close-up", "Styled interior", "Person using it", "Outdoor / travel", "Gift packaging", "Text graphic", "Material detail", "Product group"]
z = (t[th] - t[th].mean()) / t[th].std(ddof=0)
g = z.join(w.set_index("slug").quadrant).groupby("quadrant").mean().loc[["Sustained", "Peak risk", "Rebound candidate", "Cooling"]]
fig, ax = plt.subplots(figsize=(3.45, 1.55))
im = ax.imshow(g.values, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
ax.set_xticks(range(len(th))); ax.set_xticklabels([c.replace(" / ", "/") for c in th], rotation=30, ha="right", fontsize=5.8)
ax.set_yticks(range(4)); ax.set_yticklabels([f"{q} ({(w.quadrant == q).sum()})" for q in g.index], fontsize=6)
for i in range(4):
    for j in range(len(th)):
        v = g.values[i, j]; ax.text(j, i, f"{v:+.2f}", ha="center", va="center", fontsize=5.3, color="white" if abs(v) > 0.6 else "black")
for s_ in ax.spines.values(): s_.set_visible(False)
ax.tick_params(length=0)
fig.tight_layout(pad=0.3); fig.savefig(f"{OUT}/fig_themes.pdf")
print("extra figs ok"); print(g.round(2).to_string())

# Fig 5: chronological split
import matplotlib.patches as mp
fig, ax = plt.subplots(figsize=(3.45, 0.95))
months = pd.period_range("2025-01", "2026-10", freq="M")
seg = [("2025-01", "2026-02", BLUE, "Train origins (14 mo, 420 rows)"), ("2026-03", "2026-04", "#C9C3B8", "Purge"),
       ("2026-05", "2026-07", ORANGE, "Test (90)"), ("2026-08", "2026-10", GREY, "Future")]
idx = {str(p): i for i, p in enumerate(months)}
for a, b_, c, lab in seg:
    x0, x1 = idx[a], idx[b_] + 1
    ax.add_patch(mp.Rectangle((x0, 0.55), x1 - x0, 0.35, color=c, lw=0))
    ax.text((x0 + x1) / 2, 0.72, lab, ha="center", va="center", fontsize=5.4, color="white" if c != "#C9C3B8" else "black")
# example: forecast at end-May uses t-2..t, predicts t+1..t+3
t = idx["2026-05"]
ax.add_patch(mp.Rectangle((t - 2, 0.12), 3, 0.25, color="#D9D3C9", lw=0)); ax.text(t - 0.5, 0.245, "t−2..t", ha="center", va="center", fontsize=5)
ax.add_patch(mp.Rectangle((t + 1, 0.12), 3, 0.25, color="#F4D9C3", lw=0)); ax.text(t + 2.5, 0.245, "t+1..t+3", ha="center", va="center", fontsize=5)
ax.text(t - 2.2, 0.245, "first test origin:", ha="right", va="center", fontsize=5)
ax.set_xlim(0, len(months)); ax.set_ylim(0, 1)
ticks = [i for i, p in enumerate(months) if p.month in (1, 4, 7, 10)]
ax.set_xticks([i + 0.5 for i in ticks]); ax.set_xticklabels([months[i].strftime("%b %y") for i in ticks], fontsize=5.6)
ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.tick_params(length=2)
fig.tight_layout(pad=0.2); fig.savefig(f"{OUT}/fig_split.pdf")

# Fig 6: validation of the exploratory index vs forecast (Spearman, brand bootstrap CIs)
v = pd.read_csv(f"{R}/outputs/index/validation.csv")
meth = [("model_forecast", "Ridge forecast", BLUE), ("search_yoy", "Search vs last year", GREY), ("index_pca", "Momentum index (PCA)", ORANGE)]
scopes = ["2026-05", "2026-06", "2026-07", "pooled"]
fig, ax = plt.subplots(figsize=(3.45, 1.45))
for k, (mth, lab, c) in enumerate(meth):
    for j, sc in enumerate(scopes):
        r = v[(v.method == mth) & (v.scope == sc)].iloc[0]; x = j + (k - 1) * 0.22
        ax.plot([x, x], [r.ci_low, r.ci_high], color=c, lw=0.8 if sc != "pooled" else 1.4)
        ax.plot(x, r.spearman, "o", color=c, ms=2.6 if sc != "pooled" else 3.8, label=lab if j == 0 else None)
ax.axhline(0, color="#999", lw=0.5); ax.axvline(2.5, color="#ddd", lw=0.5)
ax.set_xticks(range(4)); ax.set_xticklabels(["May", "Jun", "Jul", "Pooled"], fontsize=6)
ax.set_ylabel("Spearman with\nrealised growth", fontsize=6); ax.set_ylim(-0.9, 0.9)
ax.legend(fontsize=5.4, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.18), handletextpad=0.2, columnspacing=0.8)
fig.tight_layout(pad=0.3); fig.savefig(f"{OUT}/fig_valid.pdf")
print("fig5/6 ok")
