"""Independent D -> B review checks (Trends provenance, target/split, baselines, supplements, HK).

Written for the review without importing or calling any ``src/trends`` code: every number is
rebuilt from the raw ``Google Trends.zip``, ``brands.csv`` and the committed HK checkpoint files,
then compared with B's committed outputs. Results go to ``reviews/D_reviews_B_checks.json``.

Run from the repository root (pandas, numpy, scipy, scikit-learn):

    python reviews/check_B.py
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(".")
TR = ROOT / "outputs" / "trends"
OUT = ROOT / "reviews" / "D_reviews_B_checks.json"
TEST_ORIGINS = ["2026-05", "2026-06", "2026-07"]
VAL_MONTHS = ["2025-10", "2025-12", "2026-02"]
GRID = [0.01, 0.1, 1.0, 10.0, 100.0]
GRID_EXPANDED = GRID + [1000.0, 10000.0]
N_BOOT = 10_000
results: dict = {}
failures: list[str] = []


def check(name: str, ok: bool, detail=None) -> None:
    results.setdefault("assertions", {})[name] = {"passed": bool(ok), "detail": detail}
    if not ok:
        failures.append(name)


def sha(path: Path) -> str:
    """SHA-256 of the committed (LF) content: CRLF from a Windows autocrlf checkout is undone for
    text files so the hash is the same on every OS. Binary files (the ZIP) are hashed as is."""
    data = path.read_bytes()
    if path.suffix.lower() in {".csv", ".json", ".md", ".txt"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def sha_crlf(path: Path) -> str:
    """SHA-256 of the same text with CRLF line endings (as written in a Windows working copy)."""
    data = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return hashlib.sha256(data).hexdigest()


def mi(m: str) -> int:
    y, mo = map(int, m.split("-"))
    return 12 * y + mo - 1


def ms(i: int) -> str:
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def add(m: str, k: int) -> str:
    return ms(mi(m) + k)


# ---------------------------------------------------------------- 1. raw ZIP provenance
brands = pd.read_csv(ROOT / "brands.csv", dtype=str)
zf = zipfile.ZipFile(ROOT / "Google Trends.zip")
members = [n for n in zf.namelist() if n.endswith(".csv") and "__MACOSX" not in n]
raw = {}
for _, b in brands.iterrows():
    name = b["trends_file"].replace("\\", "/")
    df = pd.read_csv(io.BytesIO(zf.read(name)), dtype={"date": str, "valid_from": str})
    df["month"] = df["date"].str[:7]
    raw[b["slug"]] = df
check("zip_has_30_brand_csvs_matching_brands_csv",
      len(members) == 30 and sorted(members) == sorted(brands["trends_file"].str.replace("\\", "/")),
      {"csv_members": len(members), "non_csv_or_junk_members": sorted(set(zf.namelist()) - set(members))})
spans = {s: (d["month"].min(), d["month"].max(), len(d)) for s, d in raw.items()}
check("every_series_2021-11_to_2026-11_61_months",
      all(v == ("2021-11", "2026-11", 61) for v in spans.values()))
check("valid_from_matches_brands_csv",
      all((raw[b.slug]["valid_from"].str[:10] == b.trends_valid_from[:10]).all() for b in brands.itertuples()))

# Infer how many weekly integer observations make up each monthly mean (smallest n in 1..5 with
# value*n integral for every brand). Validates weekly->monthly averaging and finds partial months.
wide = pd.DataFrame({s: d.set_index("month")["value"] for s, d in raw.items()})


def min_weeks(v: float):
    """Smallest n with v*n integral = lower bound on the number of weekly values averaged."""
    return next((n for n in range(1, 6) if abs(v * n - round(v * n)) < 2e-3), None)


cell = wide.apply(lambda col: col.map(min_weeks))
wk = cell.max(axis=1)  # weeks in the month (largest per-brand lower bound)
results["weeks_per_month"] = {
    "distribution_months": {str(int(k)): int(v) for k, v in wk.value_counts().sort_index().items()},
    "months_with_fewer_than_4_weeks": {m: sorted({int(x) for x in cell.loc[m].dropna()} - {1})
                                       for m in wk.index if wk[m] < 4},
    "unresolved_cells": int(cell.isna().sum().sum()),
}
check("weekly_to_monthly_means_consistent_(4_or_5_weeks_except_edges)",
      set(wk.drop(["2021-11", "2026-11"]).astype(int).unique()) <= {4, 5} and cell.notna().all().all(),
      results["weeks_per_month"])

# trends_monthly.csv must equal the ZIP after dropping Nothing's pre-validity rows.
tm = pd.read_csv(TR / "trends_monthly.csv", dtype={"month": str, "valid_from": str})
expected = []
for b in brands.itertuples():
    d = raw[b.slug]
    d = d[d["month"] >= b.trends_valid_from[:7]]
    expected.append(pd.DataFrame({"slug": b.slug, "month": d["month"], "v": d["value"].astype(float)}))
expected = pd.concat(expected)
m = expected.merge(tm, on=["slug", "month"], how="outer", indicator=True)
check("trends_monthly_equals_zip_minus_prevalidity",
      (m["_merge"] == "both").all() and np.allclose(m["v"], m["trend_value"], atol=0, rtol=0),
      {"rows": len(tm), "prevalidity_rows_dropped": int(sum(len(d) for d in raw.values()) - len(expected)),
       "unmatched": int((m["_merge"] != "both").sum())})
flags = pd.read_csv(TR / "trends_monthly_flags.csv", dtype=str)
check("2026-11_flagged_incomplete_for_all_30", set(flags["month"]) == {"2026-11"} and len(flags) == 30)

# ---------------------------------------------------------------- 2. target and split
obs = tm[tm["month"] != "2026-11"]
series = {s: dict(zip(g["month"], g["trend_value"].astype(float))) for s, g in obs.groupby("slug")}
origins = [ms(i) for i in range(mi("2025-01"), mi("2026-07") + 1)]


def split_of(o: str) -> str:
    return "train" if o <= "2026-02" else ("purge" if o <= "2026-04" else "test")


rows = []
for s in brands["slug"]:
    for o in origins:
        past = [series[s][add(o, k)] for k in (-2, -1, 0)]
        fut = [series[s][add(o, k)] for k in (1, 2, 3)]
        rows.append((s, o, math.log1p(np.mean(fut)) - math.log1p(np.mean(past)), split_of(o)))
mine = pd.DataFrame(rows, columns=["slug", "origin_month", "y", "split_mine"])
ts = pd.read_csv(TR / "targets_and_split.csv", dtype={"origin_month": str})
j = mine.merge(ts, on=["slug", "origin_month"], how="outer", indicator=True)
check("targets_recomputed_from_zip", (j["_merge"] == "both").all()
      and float((j["y"] - j["target_growth"]).abs().max()) < 1e-9,
      {"max_abs_diff": float((j["y"] - j["target_growth"]).abs().max()), "rows": len(ts)})
check("split_assignment_and_counts", (j["split"] == j["split_mine"]).all()
      and ts["split"].value_counts().to_dict() == {"train": 420, "test": 90, "purge": 60},
      ts["split"].value_counts().to_dict())
latest_future = {sp: add(g["origin_month"].max(), 3) for sp, g in ts.groupby("split")}
check("train_labels_observed_by_end_May_2026", latest_future["train"] == "2026-05", latest_future)
check("no_label_uses_incomplete_2026-11", latest_future["test"] == "2026-10")
check("targets_exclusions_empty", len(pd.read_csv(TR / "targets_exclusions.csv")) == 0)


# ---------------------------------------------------------------- 3. Ridge baselines (independent)
def features(s: str, o: str):
    v = [series[s].get(add(o, -k)) for k in range(6)]  # t, t-1, ..., t-5
    if any(x is None for x in v):
        return None
    return dict(lag_0=v[0], lag_1=v[1], lag_2=v[2], roll3=np.mean(v[:3]), roll6=np.mean(v),
                growth_1=math.log1p(v[0]) - math.log1p(v[1]), growth_2=math.log1p(v[1]) - math.log1p(v[2]),
                growth_3=math.log1p(v[2]) - math.log1p(v[3]))


FEATS = ["lag_0", "lag_1", "lag_2", "roll3", "roll6", "growth_1", "growth_2", "growth_3"]
panel = []
for s in brands["slug"]:
    for i in range(mi("2021-11"), mi("2026-07") + 1):
        o = ms(i)
        f = features(s, o)
        fut = [series[s].get(add(o, k)) for k in (1, 2, 3)]
        if f is None or any(x is None for x in fut):
            continue
        y = math.log1p(np.mean(fut)) - math.log1p(np.mean([series[s][add(o, k)] for k in (-2, -1, 0)]))
        panel.append(dict(slug=s, origin_month=o, y=y, **f))
panel = pd.DataFrame(panel)
matched = panel[panel["origin_month"].between("2025-01", "2026-02")]
extended = panel[panel["origin_month"] <= "2026-02"]
test = panel[panel["origin_month"].isin(TEST_ORIGINS)].sort_values(["origin_month", "slug"])
results["panel"] = {"matched_train_rows": len(matched), "extended_train_rows": len(extended),
                    "extended_prefix_rows": int((extended["origin_month"] < "2025-01").sum()),
                    "extended_first_origin": extended["origin_month"].min(), "test_rows": len(test),
                    "nothing_first_origin": panel.loc[panel.slug == "nothing", "origin_month"].min()}
check("panel_counts_match_B_readme", (len(matched), len(extended), len(test)) == (420, 1407, 90),
      results["panel"])


def fit(train: pd.DataFrame, alpha: float):
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=alpha)).fit(
        train[FEATS], train["y"])


def cv(train: pd.DataFrame, grid):
    table = {}
    for a in grid:
        maes = []
        for v in VAL_MONTHS:
            tr = train[train["origin_month"] <= add(v, -3)]
            va = train[train["origin_month"] == v]
            maes.append(float(np.mean(np.abs(fit(tr, a).predict(va[FEATS]) - va["y"]))))
        table[a] = maes + [float(np.mean(maes))]
    best = min(table, key=lambda a: (table[a][-1], a))
    return best, table


def month_spearman(df: pd.DataFrame, pred_col: str) -> dict:
    out = {}
    for o, g in df.groupby("origin_month"):
        out[o] = None if g[pred_col].nunique() == 1 else float(spearmanr(g["y"], g[pred_col]).statistic)
    return out


bp = pd.read_csv(TR / "baseline_predictions.csv", dtype={"origin_month": str})
bm = pd.read_csv(TR / "baseline_metrics.csv")
reported_cv = {"matched_history": {100.0: 0.249619, 10.0: 0.251811, 1.0: 0.252299, 0.1: 0.253377, 0.01: 0.253565},
               "extended_history": {1.0: 0.238547, 0.1: 0.238569, 0.01: 0.238571, 10.0: 0.238599, 100.0: 0.240037}}
preds = {}
for window, train in (("matched_history", matched), ("extended_history", extended)):
    alpha, table = cv(train, GRID)
    p = test.copy()
    p["pred"] = fit(train, alpha).predict(test[FEATS])
    preds[window] = p
    theirs = bp[(bp.model == "ridge") & (bp.training_window == window)]
    jj = p.merge(theirs, on=["slug", "origin_month"])
    met = bm[(bm.model == "ridge") & (bm.training_window == window)].iloc[0]
    mae = float(np.mean(np.abs(p["pred"] - p["y"])))
    sp = month_spearman(p, "pred")
    results[f"ridge_{window}"] = {"chosen_alpha": alpha, "cv_table": {str(k): v for k, v in table.items()},
                                  "test_mae": mae, "spearman": sp,
                                  "max_abs_pred_diff_vs_B": float((jj["pred"] - jj["y_pred"]).abs().max()),
                                  "max_abs_cv_diff_vs_B_readme": max(abs(table[a][-1] - r)
                                                                     for a, r in reported_cv[window].items())}
    check(f"ridge_{window}_reproduced",
          len(jj) == 90 and results[f"ridge_{window}"]["max_abs_pred_diff_vs_B"] < 1e-8
          and abs(mae - met.MAE) < 1e-9 and results[f"ridge_{window}"]["max_abs_cv_diff_vs_B_readme"] < 1e-6
          and all(abs(sp[o] - met[f"spearman_{o}"]) < 1e-9 for o in TEST_ORIGINS),
          {"alpha": alpha, "mae": mae})

alpha_x, table_x = cv(matched, GRID_EXPANDED)
results["expanded_alpha"] = {"chosen_alpha": alpha_x, "cv_mean": {str(k): v[-1] for k, v in table_x.items()}}
check("expanded_alpha_grid_still_selects_100", alpha_x == 100.0)

y_test = test.set_index(["slug", "origin_month"])["y"]
persist_mae = float(y_test.abs().mean())
check("persistence_mae", abs(persist_mae - bm[bm.model == "persistence"].MAE.iloc[0]) < 1e-9, persist_mae)

gc = pd.read_csv(TR / "baseline_predictions_extension.csv", dtype={"origin_month": str})
gc_mine = test[["slug", "origin_month", "y"]].copy()
gc_mine["pred"] = [math.log1p(np.mean([series[s][add(o, k)] for k in (-2, -1, 0)]))
                   - math.log1p(np.mean([series[s][add(o, k)] for k in (-5, -4, -3)]))
                   for s, o in zip(test.slug, test.origin_month)]
jj = gc_mine.merge(gc, on=["slug", "origin_month"])
results["growth_continuation"] = {"mae": float(np.mean(np.abs(gc_mine.pred - gc_mine.y))),
                                  "spearman": month_spearman(gc_mine, "pred"),
                                  "max_abs_pred_diff_vs_B": float((jj.pred - jj.y_pred).abs().max())}
check("growth_continuation_reproduced", len(jj) == 90 and results["growth_continuation"]["max_abs_pred_diff_vs_B"] < 1e-8)

ch = pd.read_csv(TR / "pretrained_ts_predictions.csv", dtype={"origin_month": str})
chj = ch.merge(test[["slug", "origin_month", "y"]], on=["slug", "origin_month"])
past_mean = np.array([np.mean([series[s][add(o, k)] for k in (-2, -1, 0)]) for s, o in zip(chj.slug, chj.origin_month)])
implied_future = np.expm1(chj["y_pred"] + np.log1p(past_mean))
chj["pred"] = chj["y_pred"]
results["chronos_point"] = {"rows": len(chj), "mae": float(np.mean(np.abs(chj.y_pred - chj.y))),
                            "spearman": month_spearman(chj, "pred"),
                            "max_abs_y_true_diff": float((chj.y_true - chj.y).abs().max()),
                            "implied_future_mean_range": [float(implied_future.min()), float(implied_future.max())]}
check("chronos_rows_targets_and_metrics", len(chj) == 90 and results["chronos_point"]["max_abs_y_true_diff"] < 1e-9
      and abs(results["chronos_point"]["mae"] - 0.191987) < 5e-7
      and implied_future.min() >= 0 and implied_future.max() <= 100 + 1e-9)

# E must reuse B's matched Ridge as its Trends-only reference (README Section 3/B).
etp = pd.read_csv(ROOT / "outputs" / "models" / "test_predictions.csv", dtype={"origin_month": str})
e_to = etp[etp.model == "trends_only"].merge(preds["matched_history"], on=["slug", "origin_month"])
results["E_trends_only_vs_B_matched"] = {"rows": len(e_to), "max_abs_pred_diff": float((e_to.y_pred - e_to.pred).abs().max()),
                                         "max_abs_y_true_diff": float((e_to.y_true - e_to.y).abs().max())}
check("E_trends_only_identical_to_B_matched_ridge", len(e_to) == 90 and
      results["E_trends_only_vs_B_matched"]["max_abs_pred_diff"] < 1e-8)

# ---------------------------------------------------------------- 4. uncertainty of B's comparisons
abs_err = pd.DataFrame({
    "slug": test.slug.to_numpy(), "origin_month": test.origin_month.to_numpy(),
    "matched": np.abs(preds["matched_history"]["pred"] - test["y"]).to_numpy(),
    "extended": np.abs(preds["extended_history"]["pred"] - test["y"]).to_numpy(),
    "persistence": np.abs(test["y"]).to_numpy()})
abs_err = abs_err.merge(chj[["slug", "origin_month"]].assign(chronos=np.abs(chj.y_pred - chj.y).to_numpy()),
                        on=["slug", "origin_month"])
rng = np.random.default_rng(6207)
slugs = abs_err["slug"].unique()
by_brand = abs_err.groupby("slug")[["matched", "extended", "persistence", "chronos"]].sum()
counts = abs_err.groupby("slug").size()
draws = rng.integers(0, len(slugs), size=(N_BOOT, len(slugs)))
boot = {}
for other in ("extended", "chronos", "persistence"):
    diff_sum = (by_brand[other] - by_brand["matched"]).to_numpy()
    stats = diff_sum[draws].sum(1) / counts.to_numpy()[draws].sum(1)
    point = float((abs_err[other] - abs_err["matched"]).mean())
    boot[f"{other}_minus_matched"] = {"point": point, "ci95": [float(np.quantile(stats, 0.025)), float(np.quantile(stats, 0.975))],
                                      "share_boot_below_0": float((stats < 0).mean()),
                                      "brands_better_than_matched": int(((by_brand[other] - by_brand["matched"]) < 0).sum())}
results["brand_cluster_bootstrap_mae_difference"] = {"resamples": N_BOOT, "seed": 6207, "unit": "brand (all 3 test origins)",
                                                     **boot}

# ---------------------------------------------------------------- 5. partial first month sensitivity
# 2021-11 is a 2-week mean (see weeks_per_month). It enters only roll6 of the 2022-04 extended origins.
ext_wo = extended[extended["origin_month"] != "2022-04"]
alpha_wo, _ = cv(ext_wo, GRID)
pred_wo = fit(ext_wo, alpha_wo).predict(test[FEATS])
results["partial_2021-11_sensitivity"] = {
    "rows_touching_2021-11": int((extended["origin_month"] == "2022-04").sum()),
    "alpha_without": alpha_wo, "extended_mae_without": float(np.mean(np.abs(pred_wo - test["y"]))),
    "extended_mae_with": results["ridge_extended_history"]["test_mae"]}

# ---------------------------------------------------------------- 6. descriptive CUSUM notes
def cusum(vals: np.ndarray, months: list[str]):
    sp = sm = 0.0
    cool = 0
    found = []
    for i in range(1, len(vals)):
        z = (math.log1p(vals[i]) - math.log1p(vals[i - 1])) / 0.25
        sp, sm = max(0.0, sp + z - 0.5), max(0.0, sm - z - 0.5)
        if cool:
            cool -= 1
            continue
        if sp > 5 or sm > 5:
            found.append(f"{months[i]} ({'up' if sp > 5 else 'down'})")
            sp = sm = 0.0
            cool = 3
    return found


notes = (TR / "momentum_shift_notes.md").read_text(encoding="utf-8")
reported = {r[0]: r[2] for r in re.findall(r"^\| ([a-z-]+) \| (\d+) \| (.+?) \|$", notes, re.M)}
mine_cusum = {}
for s in brands["slug"]:
    ms_ = sorted(series[s])
    mine_cusum[s] = ", ".join(cusum(np.array([series[s][x] for x in ms_]), ms_)) or "none"
mismatch = {s: (mine_cusum[s], reported.get(s)) for s in mine_cusum if mine_cusum[s] != reported.get(s)}
results["cusum"] = {"detections": sum(0 if v == "none" else v.count(",") + 1 for v in mine_cusum.values()),
                    "brands_with_detection": sum(v != "none" for v in mine_cusum.values()), "mismatches": mismatch}
check("cusum_detections_reproduced", not mismatch and results["cusum"]["detections"] == 24)

# ---------------------------------------------------------------- 7. claims in the Step 1 Artemide note
w = obs.pivot(index="month", columns="slug", values="trend_value").astype(float)
months = ["2025-08", "2025-09", "2025-10", "2025-11", "2025-12"]
results["lighting_peers"] = {s: [float(w.at[mn, s]) for mn in months] for s in ("artemide", "flos", "louis-poulsen", "tom-dixon")}

# ---------------------------------------------------------------- 8. HK supplement
hk = pd.read_csv(TR / "hk_trends_monthly.csv", dtype={"month": str, "valid_from": str})
hkdir = TR / "hk_collection"
meta_ok, rebuild_diff, combined_diff = [], 0.0, 0.0
for b in brands.itertuples():
    base = hkdir / "overrides" / "baccarat" if b.slug == "baccarat" else hkdir
    meta = json.loads((base / "metadata" / f"{b.slug}.json").read_text(encoding="utf-8"))
    rawp, monp = base / "raw" / f"{b.slug}.csv", base / "monthly" / f"{b.slug}.csv"
    meta_ok.append(sha(rawp) == meta["raw_sha256"] and sha(monp) == meta["monthly_sha256"] and meta["geo"] == "HK")
    weekly = pd.read_csv(rawp, parse_dates=["date"])
    rebuilt = weekly.groupby(weekly["date"].dt.strftime("%Y-%m"))["value"].mean()
    rebuilt = rebuilt[(rebuilt.index >= "2021-11") & (rebuilt.index <= "2026-10")]
    mon = pd.read_csv(monp, dtype={"month": str}).set_index("month")["trend_value"]
    comb = hk[hk.slug == b.slug].set_index("month")["trend_value"]
    rebuild_diff = max(rebuild_diff, float((rebuilt - mon).abs().max()), float(len(rebuilt) != 60))
    combined_diff = max(combined_diff, float((comb - mon).abs().max()), float(len(comb) != 60))
terms = hk.drop_duplicates("slug").set_index("slug")
term_diff = [s for s in brands.slug if s != "baccarat" and
             (terms.at[s, "trends_term"], terms.at[s, "trends_source"]) !=
             tuple(brands.set_index("slug").loc[s, ["trends_term", "trends_source"]])]
zeros = hk[hk.trend_value == 0]
nothing_pre = hk[(hk.slug == "nothing") & (hk.month < "2022-02")]
results["hk"] = {"rows": len(hk), "unique_keys": int(not hk.duplicated(["slug", "month"]).any()),
                 "months": [hk.month.min(), hk.month.max()], "geo": sorted(hk.geo.unique()),
                 "zeros": len(zeros), "zero_share": round(len(zeros) / len(hk), 4),
                 "brands_with_ge54_zero_months": int((zeros.groupby("slug").size() >= 54).sum()),
                 "zeros_excluding_nothing_prevalidity": int(len(zeros) - (nothing_pre.trend_value == 0).sum()),
                 "metadata_sha_and_geo_ok": int(sum(meta_ok)),
                 "max_abs_diff_monthly_rebuilt_from_weekly": rebuild_diff,
                 "max_abs_diff_combined_vs_monthly": combined_diff,
                 "terms_differing_from_brands_csv_excl_baccarat": term_diff,
                 "baccarat": terms.loc["baccarat", ["trends_source", "trends_term"]].tolist(),
                 "sha256": sha(TR / "hk_trends_monthly.csv"),
                 "sha256_matches_hk_collection_readme":
                     sha(TR / "hk_trends_monthly.csv") == "7fd119ee15f6e003f473dd921422eb7e7b4b9cbf1625d01da01db3a3e43606b3"}
check("hk_supplement_reproduced",
      len(hk) == 1800 and len(zeros) == 1084 and results["hk"]["brands_with_ge54_zero_months"] == 15
      and all(meta_ok) and rebuild_diff < 1e-6 and combined_diff < 1e-6 and not term_diff
      and results["hk"]["geo"] == ["HK"] and hk.trend_value.between(0, 100).all(), None)

# ---------------------------------------------------------------- 9. hashes recorded in pretrained_ts_report.md
report = (TR / "pretrained_ts_report.md").read_text(encoding="utf-8")
recorded = dict(re.findall(r"- `([a-z_]+\.csv)`: `([0-9a-f]{64})`", report))
results["pretrained_report_input_hashes"] = {
    f: {"recorded": h, "matches_committed_lf": sha(TR / f) == h, "matches_crlf_working_copy": sha_crlf(TR / f) == h}
    for f, h in recorded.items()}

# ---------------------------------------------------------------- write
results["environment"] = {"python": sys.version.split()[0], "pandas": pd.__version__, "numpy": np.__version__,
                          "scipy": scipy.__version__, "scikit-learn": sklearn.__version__}
results["input_sha256"] = {p: sha(ROOT / p) for p in [
    "Google Trends.zip", "brands.csv", "outputs/trends/trends_monthly.csv", "outputs/trends/targets_and_split.csv",
    "outputs/trends/baseline_predictions.csv", "outputs/trends/baseline_metrics.csv",
    "outputs/trends/pretrained_ts_predictions.csv", "outputs/trends/baseline_predictions_extension.csv",
    "outputs/models/test_predictions.csv"]}
results["failed_assertions"] = failures
OUT.write_text(json.dumps(results, indent=2, default=float) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in results.items() if k not in ("assertions", "input_sha256")}, indent=1, default=float))
print("FAILED:" if failures else "all assertions passed", failures)
sys.exit(1 if failures else 0)
