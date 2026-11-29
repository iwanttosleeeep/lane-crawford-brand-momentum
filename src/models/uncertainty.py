"""Part E — brand-cluster bootstrap for the test-MAE difference.

The 90 test rows are 30 brands x 3 months, so the rows are not independent: one
brand contributes three rows with correlated errors. Resampling rows would
understate the uncertainty. We therefore resample the 30 brands with
replacement, take every test row belonging to a drawn brand, and recompute the
MAE difference against Part B's matched-history Ridge.

Settings fixed by the README: 30 brands, 1000 draws, seed 2026, 95% percentile
interval. A difference whose interval contains zero is not evidence of a
difference.

    python src/models/uncertainty.py
"""

import json

import numpy as np
import pandas as pd

OUT = "outputs/models"
BASELINE = "outputs/trends/baseline_predictions.csv"
# Every arm is compared with Part B's matched-history Ridge on the same rows.
# trends_only reproduces that baseline exactly, so its difference is zero by
# construction; the informative comparisons are the multimodal arms.
N_BOOT = 1000
SEED = 2026
LO, HI = 2.5, 97.5

pred = pd.read_csv(f"{OUT}/test_predictions.csv")
ARMS = [m for m in sorted(pred.model.unique()) if m != "mean_only"]

base = pd.read_csv(BASELINE)
base = base[(base.training_window == "matched_history") & (base.model == "ridge")]
base = base[["slug", "origin_month", "y_pred"]].rename(columns={"y_pred": "y_base"})

records = []
for arm in ARMS:
    mine = pred[pred.model == arm][["slug", "origin_month", "y_true", "y_pred"]]
    df = mine.merge(base, on=["slug", "origin_month"], how="inner")
    assert len(df) == 90, (arm, len(df))

    brands = np.sort(df["slug"].unique())
    assert len(brands) == 30, len(brands)
    rows_by_brand = {b: df[df.slug == b] for b in brands}

    rng = np.random.default_rng(SEED)
    diffs = np.empty(N_BOOT)
    for b in range(N_BOOT):
        draw = brands[rng.integers(0, len(brands), len(brands))]
        sample = pd.concat([rows_by_brand[s] for s in draw])
        diffs[b] = (np.mean(np.abs(sample.y_pred - sample.y_true))
                    - np.mean(np.abs(sample.y_base - sample.y_true)))

    # The Trends-only arm reproduces Part B's Ridge to ~1e-11. That is roundoff,
    # not a difference: treat identical predictions as exactly equal so the
    # reference comparison cannot report a spurious positive share.
    identical = float(np.max(np.abs(df.y_pred - df.y_base))) < 1e-9
    if identical:
        diffs[:] = 0.0
    if arm == "trends_only":
        assert identical, "trends_only must reproduce the Part B baseline"
        assert np.all(diffs == 0.0)

    obs = float(np.mean(np.abs(df.y_pred - df.y_true))
                - np.mean(np.abs(df.y_base - df.y_true)))
    if identical:
        obs = 0.0
    lo, hi = np.percentile(diffs, [LO, HI])
    records.append({
        "model": arm,
        "reference": "B_ridge_matched",
        "observed_mae_difference": round(obs, 6),
        "boot_ci_low": round(float(lo), 6),
        "boot_ci_high": round(float(hi), 6),
        "share_draws_with_positive_difference": round(float(np.mean(diffs > 0)), 3),
        "predictions_identical_to_baseline": identical,
        "n_brands": len(brands), "n_rows": len(df),
        "n_boot": N_BOOT, "seed": SEED,
        "interval_contains_zero": bool(lo <= 0 <= hi),
    })
out = pd.DataFrame(records)
out.to_csv(f"{OUT}/mae_difference_bootstrap.csv", index=False)
print(out.to_string(index=False))
json.dump({"arms": ARMS, "n_boot": N_BOOT, "seed": SEED, "interval": [LO, HI]},
          open(f"{OUT}/bootstrap_meta.json", "w"), indent=2)
