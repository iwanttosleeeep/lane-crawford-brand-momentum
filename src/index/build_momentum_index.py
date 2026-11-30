"""Post-hoc Brand Momentum Index; run from the repository root.

Requires the separately committed, unchanged outputs/index/PROTOCOL.md.
Reads frozen inputs; writes only outputs/index/. No collection/model inference.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import io
import json
import platform
import subprocess
import sys
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/index"
PROTOCOL = "outputs/index/PROTOCOL.md"
BASE = "345d465b46a4f3ec21dfc7eb4c5c10b2b668dafe"
VERSIONS = {"python": "3.14.6", "numpy": "2.5.3", "pandas": "3.0.6",
            "scipy": "1.18.1", "scikit-learn": "1.9.1", "matplotlib": "3.11.2"}
COMPONENTS = ["search_yoy", "model_forecast", "posting_change", "announcement_share"]
METHODS = ["index_pca", "model_forecast", "search_yoy", "index_equal_weight",
           "index_pca_without_announcement"]
OOF = ["2025-10", "2025-12", "2026-02"]
TEST = ["2026-05", "2026-06", "2026-07"]
FUTURE = ["2026-08", "2026-09", "2026-10"]
N_BOOT, SEED = 1000, 2026
INPUTS = ["brands.csv", "new_brands.csv", "Google Trends New Brands.zip",
          "outputs/trends/trends_monthly.csv", "outputs/trends/targets_and_split.csv",
          "outputs/models/all_predictions.csv", "outputs/models/new_brand_predictions.csv",
          "outputs/instagram/monthly_post_activity.csv", "outputs/instagram/README.md",
          "data/instagram/post_engagement.csv", "data/instagram/post_engagement_new_brands.csv",
          "data/instagram/caption_news/post_caption_news.csv",
          "data/instagram/caption_news/README.md", "data/instagram/caption_news/caption_news_run.json",
          "outputs/trends/chronos_quantiles/growth_quantiles.csv",
          "outputs/trends/chronos_quantiles/metadata.json",
          "outputs/models/seasonal/sign_disagreements_2026-10.csv",
          "src/instagram/build_post_activity.py"]


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze_check() -> dict:
    """Refuse to compute before the protocol-only commit, or after its mutation."""
    commits = git("log", "--format=%H", "--", PROTOCOL).splitlines()
    if len(commits) != 1:
        raise RuntimeError("Protocol must have exactly one committed version")
    commit = commits[0]
    paths = git("diff-tree", "--no-commit-id", "--name-only", "-r", commit).splitlines()
    assert paths == [PROTOCOL], "The first commit must contain only PROTOCOL.md"
    assert git("rev-parse", f"{commit}^") == BASE
    committed = subprocess.check_output(["git", "show", f"{commit}:{PROTOCOL}"], cwd=ROOT)
    assert committed == (ROOT / PROTOCOL).read_bytes(), "Protocol changed after freezing"
    actual = {"python": platform.python_version()}
    actual.update({p: importlib.metadata.version(p) for p in VERSIONS if p != "python"})
    if actual != VERSIONS:
        raise RuntimeError(f"Frozen environment differs: {actual}; record any deviation before proceeding")
    script_path = "src/index/build_momentum_index.py"
    script_commit = git("log", "-1", "--format=%H", "--", script_path)
    assert script_commit, "Commit the new implementation before running it"
    assert subprocess.check_output(["git", "show", f"HEAD:{script_path}"], cwd=ROOT) == Path(__file__).read_bytes()
    return {"source_base_commit": BASE, "protocol_commit": commit,
            "protocol_sha256": digest(ROOT / PROTOCOL), "code_commit": script_commit,
            "code_sha256": digest(Path(__file__)), "execution_head": git("rev-parse", "HEAD"),
            "versions": actual, "analysis_status": "post-hoc exploratory"}


def read(path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / path)


def save(df: pd.DataFrame, name: str) -> None:
    df.to_csv(OUT / name, index=False, float_format="%.12g", lineterminator="\n")


def months(t: str, lo: int, hi: int) -> list[str]:
    origin = pd.Period(t, freq="M")
    assert lo <= hi <= 0, "Component windows must not include future months"
    return [str(origin + k) for k in range(lo, hi + 1)]


def unique(df: pd.DataFrame, keys: list[str]) -> None:
    assert not df.duplicated(keys).any(), f"Duplicate keys: {keys}"


def trends_by_brand(df: pd.DataFrame) -> dict[str, pd.Series]:
    d = df.copy()
    unique(d, ["slug", "month"])
    assert d["month"].str.fullmatch(r"\d{4}-\d{2}").all()
    valid = d["month"].ge(d["valid_from"].str[:7]) & d["month"].le("2026-10")
    d = d.loc[valid]
    assert d.trend_value.dropna().between(0, 100).all()
    return {s: g.set_index("month")["trend_value"] for s, g in d.groupby("slug")}


def new_trends(brands: pd.DataFrame) -> pd.DataFrame:
    frames = []
    with zipfile.ZipFile(ROOT / "Google Trends New Brands.zip") as archive:
        for b in brands.itertuples():
            d = pd.read_csv(io.BytesIO(archive.read(b.trends_file)))
            d = d.rename(columns={"date": "month", "value": "trend_value"})
            d["month"] = d["month"].str[:7]
            d["slug"] = b.slug
            assert d["valid_from"].str[:7].eq(b.trends_valid_from[:7]).all()
            frames.append(d)
    return pd.concat(frames, ignore_index=True)


def aggregate_new_posts() -> pd.DataFrame:
    """Execute D unchanged, redirecting every output into the new index directory."""
    subprocess.run([sys.executable, "-B", "src/instagram/build_post_activity.py",
                    "--posts", "data/instagram/post_engagement_new_brands.csv",
                    "--brands", "new_brands.csv", "--output-dir", "outputs/index/new_brand_activity",
                    "--snapshot-date", "2026-11-24"], cwd=ROOT, check=True,
                   capture_output=True, text=True)
    return read("outputs/index/new_brand_activity/monthly_post_activity.csv")


def captions(brands: pd.DataFrame) -> tuple[dict, dict]:
    """Verify one-to-one numeric-post coverage; retain no caption text or post output."""
    all_posts = pd.concat([read("data/instagram/post_engagement.csv"),
                           read("data/instagram/post_engagement_new_brands.csv")], ignore_index=True)
    news = read("data/instagram/caption_news/post_caption_news.csv")
    assert news.columns.tolist() == ["handle", "shortCode", "month", "has_caption",
                                    "llm_p_new", "llm_new", "kw_new"]
    for d in [news, all_posts]:
        unique(d, ["handle", "shortCode"])
    aligned = all_posts[["handle", "shortCode", "month"]].merge(
        news, on=["handle", "shortCode"], how="outer", indicator=True,
        validate="one_to_one", suffixes=("_post", ""))
    assert aligned["_merge"].eq("both").all(), "Caption and numeric-post key sets differ"
    assert aligned.month.eq(aligned.month_post).all()
    assert aligned.has_caption.isin([0, 1]).all()
    assert aligned.kw_new.dropna().isin([0, 1]).all()
    slug_of = brands.set_index("instagram_handle")["slug"]
    assert aligned.handle.isin(slug_of.index).all()
    aligned["slug"] = aligned.handle.map(slug_of)
    result = {}
    for (s, m), g in aligned.groupby(["slug", "month"]):
        nonempty = g.has_caption.eq(1)
        result[(s, m)] = {"n_posts": len(g), "n_captioned": int(nonempty.sum()),
                          "n_empty": int((~nonempty).sum()),
                          "n_unclassified": int(g.loc[nonempty, "kw_new"].isna().sum()),
                          "n_announcements": float(g.loc[nonempty, "kw_new"].sum())}
    return result, {"numeric_posts": len(all_posts), "caption_rows": len(news),
                    "post_key_and_month_match": True, "caption_text_read_or_saved": False}


def allowed_forecasts(targets: pd.DataFrame) -> pd.DataFrame:
    p = read("outputs/models/all_predictions.csv")
    assert p.model.eq("trends_only").all()
    accepted = p.loc[p.split.isin(["out_of_fold", "test", "future"])].copy()
    unique(accepted, ["slug", "origin_month"])
    assert set(accepted.loc[accepted.split.eq("out_of_fold"), "origin_month"]) == set(OOF)
    for split, origins in [("out_of_fold", OOF), ("test", TEST), ("future", FUTURE)]:
        part = accepted.loc[accepted.split.eq(split)]
        assert set(part.origin_month) == set(origins)
        assert part.groupby("origin_month").size().eq(30).all()
    truth = accepted[accepted.split.ne("future")].merge(
        targets, on=["slug", "origin_month"], suffixes=("_prediction", "_target"), validate="one_to_one")
    assert np.allclose(truth.y_true, truth.target_growth, rtol=0, atol=1e-8)
    assert truth.loc[truth.split_prediction.eq("out_of_fold"), "split_target"].eq("train").all()
    assert truth.loc[truth.split_prediction.eq("test"), "split_target"].eq("test").all()
    return accepted.rename(columns={"y_pred": "model_forecast", "split": "forecast_source_split"})[
        ["slug", "origin_month", "model_forecast", "forecast_source_split"]]


def components(grid: pd.DataFrame, trends: dict, activity: pd.DataFrame, news: dict,
               predictions: pd.DataFrame, universe: str) -> tuple[pd.DataFrame, list[dict]]:
    unique(activity, ["slug", "month"])
    a = activity.set_index(["slug", "month"])
    frame = grid.merge(predictions, on=["slug", "origin_month"], how="left", validate="one_to_one")
    results, missing = [], []
    for row in frame.to_dict("records"):
        s, t = row["slug"], row["origin_month"]
        reasons = {}
        recent, earlier = months(t, -2, 0), months(t, -14, -12)
        series = trends[s]
        gt = series.reindex(recent + earlier)
        row["search_yoy"] = np.nan
        if gt.notna().all():
            row["search_yoy"] = float(np.log1p(gt.iloc[:3].mean()) - np.log1p(gt.iloc[3:].mean()))
        else:
            reasons["search_yoy"] = "missing_or_prevalid_GT:" + ",".join(gt.index[gt.isna()])
        if not np.isfinite(row["model_forecast"]):
            reasons["model_forecast"] = "no_permitted_E_prediction"
        six = months(t, -5, 0)
        block = a.reindex(pd.MultiIndex.from_product([[s], six], names=a.index.names))
        good = (block.coverage_status.eq("observed") & block.month_is_partial.eq(0)
                & block.n_posts_full.notna())
        row["posting_change"] = np.nan
        row["posts_recent_3m"] = row["posts_previous_3m"] = np.nan
        row["mean_log1p_likes_change"] = np.nan
        if good.all():
            previous = float(block.n_posts_full.iloc[:3].sum())
            current = float(block.n_posts_full.iloc[3:].sum())
            row.update(posts_recent_3m=current, posts_previous_3m=previous,
                       posting_change=float(np.log1p(current) - np.log1p(previous)))
            likes = block.mean_log1p_likes_observed
            if likes.notna().all():
                row["mean_log1p_likes_change"] = float(likes.iloc[3:].mean() - likes.iloc[:3].mean())
        else:
            bad = [f"{m}={status if pd.notna(status) else 'outside_coverage_grid'}"
                   for m, ok, status in zip(six, good, block.coverage_status) if not ok]
            reasons["posting_change"] = "unobserved_months:" + ",".join(bad)
        row["announcement_share"] = np.nan
        row["announcement_captioned_posts"] = row["announcement_empty_captions"] = np.nan
        row["announcement_positive_posts"] = np.nan
        if good.iloc[3:].all():
            records = [news.get((s, m)) for m in recent]
            # Observed monthly counts must exactly agree with the supplied caption table.
            assert all(r is not None for r in records)
            assert all(r["n_posts"] == n for r, n in zip(records, block.n_posts_full.iloc[3:]))
            denominator = sum(r["n_captioned"] for r in records)
            positives = sum(r["n_announcements"] for r in records)
            row.update(announcement_captioned_posts=denominator,
                       announcement_empty_captions=sum(r["n_empty"] for r in records),
                       announcement_positive_posts=positives)
            if any(r["n_unclassified"] for r in records):
                reasons["announcement_share"] = "nonempty_caption_without_keyword_classification"
            elif denominator == 0:
                reasons["announcement_share"] = "zero_captioned_post_denominator"
            else:
                row["announcement_share"] = positives / denominator
        else:
            reasons["announcement_share"] = "unobserved_recent_post_months:" + ",".join(
                m for m, ok in zip(recent, good.iloc[3:]) if not ok)
        assert set(reasons) == {c for c in COMPONENTS if not np.isfinite(row[c])}
        row["missing_components"] = ";".join(c for c in COMPONENTS if c in reasons)
        for c, reason in reasons.items():
            missing.append({"universe": universe, "slug": s, "origin_month": t,
                            "component": c, "reason": reason})
        row["components_complete"] = not reasons
        row["analysis_status"] = "post-hoc exploratory"
        results.append(row)
    return pd.DataFrame(results), missing


def fit_transformers(fit: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    models, loadings = {}, []
    for name, cols in [("index_pca", COMPONENTS), ("index_pca_without_announcement", COMPONENTS[:3])]:
        scaler = StandardScaler().fit(fit[cols])
        assert (scaler.var_ > 0).all(), "Constant training component"
        pca = PCA(n_components=1, svd_solver="full").fit(scaler.transform(fit[cols]))
        assert pca.components_[0, 0] != 0, "Cannot orient PC1 by search_yoy"
        pca.components_ *= 1 if pca.components_[0, 0] > 0 else -1
        models[name] = (cols, scaler, pca)
        for i, c in enumerate(cols):
            loadings.append({"index_version": name, "component": c,
                             "training_mean": scaler.mean_[i], "training_scale": scaler.scale_[i],
                             "pca_center": pca.mean_[i], "pc1_loading": pca.components_[0, i],
                             "explained_variance_ratio": pca.explained_variance_ratio_[0],
                             "eigenvalue": pca.explained_variance_[0], "n_fit_rows": len(fit)})
    return models, pd.DataFrame(loadings)


def score(frame: pd.DataFrame, models: dict) -> pd.DataFrame:
    result = frame.copy()
    for name, (cols, scaler, pca) in models.items():
        complete = np.isfinite(result[cols]).all(axis=1)
        result[name] = np.nan
        if complete.any():
            result.loc[complete, name] = pca.transform(scaler.transform(result.loc[complete, cols])).ravel()
    complete = np.isfinite(result[COMPONENTS]).all(axis=1)
    result["index_equal_weight"] = np.nan
    if complete.any():
        z = models["index_pca"][1].transform(result.loc[complete, COMPONENTS])
        result.loc[complete, "index_equal_weight"] = z.mean(axis=1)
    return result


def labels_and_flags(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["portfolio_rank"] = pd.Series(pd.NA, index=result.index, dtype="Int64")
    result["label"] = ""
    result["n_portfolio_scored"] = result.groupby("origin_month").index_pca.transform("count")
    for _, g in result.groupby("origin_month"):
        if g.index_pca.notna().sum() != 30:
            continue
        ordered = g.sort_values(["index_pca", "slug"], ascending=[False, True]).index
        result.loc[ordered, "portfolio_rank"] = np.arange(1, 31)
        result.loc[ordered, "label"] = ["green"] * 9 + ["amber"] * 12 + ["red"] * 9
    quantiles = read("outputs/trends/chronos_quantiles/growth_quantiles.csv")
    unique(quantiles, ["slug", "origin_month"])
    assert set(quantiles.slug) == set(result.slug)
    assert set(quantiles.origin_month) == set(TEST + FUTURE)
    assert np.allclose(quantiles.q90 - quantiles.q10, quantiles.interval_width, atol=2e-5)
    ranks = []
    for _, g in quantiles.groupby("origin_month"):
        assert len(g) == 30 and g.interval_width.notna().all() and g.interval_width.ge(0).all()
        g = g.sort_values(["interval_width", "slug"], ascending=[False, True]).copy()
        g["chronos_width_rank"] = np.arange(1, 31)
        ranks.append(g[["slug", "origin_month", "interval_width", "chronos_width_rank"]])
    result = result.merge(pd.concat(ranks), on=["slug", "origin_month"], how="left", validate="one_to_one")
    result["uncertainty_flag_available"] = result.interval_width.notna()
    result["uncertain"] = pd.Series(pd.NA, index=result.index, dtype="boolean")
    available = result.uncertainty_flag_available
    result.loc[available, "uncertain"] = result.loc[available, "chronos_width_rank"].le(10)
    seasonal = read("outputs/models/seasonal/sign_disagreements_2026-10.csv")
    assert seasonal.forecast_origin.eq("2026-10").all()
    assert set(seasonal.slug) <= set(result.slug)
    result["seasonal_caution"] = result.origin_month.eq("2026-10") & result.slug.isin(seasonal.slug)
    result["flags"] = ["; ".join((["uncertain"] if pd.notna(u) and bool(u) else []) +
                                   (["seasonal caution"] if s else []))
                       for u, s in zip(result.uncertain, result.seasonal_caution)]
    return result


def correlations(d: pd.DataFrame) -> np.ndarray:
    matrix = d[["target_growth", *METHODS]].to_numpy()
    # scipy's matrix mode loses all results if an early column is constant;
    # retain an independent validity check for each method instead.
    y = matrix[:, 0]
    return np.array([float(spearmanr(y, matrix[:, j]).statistic)
                     if len(y) >= 3 and np.ptp(y) > 0 and np.ptp(matrix[:, j]) > 0 else np.nan
                     for j in range(1, len(METHODS) + 1)])


def interval(values: np.ndarray) -> tuple[float, float, int]:
    finite = values[np.isfinite(values)]
    if not len(finite):
        return np.nan, np.nan, 0
    lo, hi = np.percentile(finite, [2.5, 97.5])
    return float(lo), float(hi), len(finite)


def validate(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    test = frame.loc[frame.origin_month.isin(TEST)].copy()
    assert len(test) == 90 and test.split.eq("test").all()
    common = np.isfinite(test[["target_growth", *METHODS]]).all(axis=1)
    excluded = test.loc[~common, ["slug", "origin_month", "missing_components"]]
    test = test.loc[common].sort_values(["slug", "origin_month"]).reset_index(drop=True)
    assert len(test), "No common test cohort"
    brands = np.sort(test.slug.unique())
    indices = {s: np.flatnonzero(test.slug.eq(s)) for s in brands}
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, len(brands), (N_BOOT, len(brands)))
    scopes = [*TEST, "pooled"]
    boot = {s: np.empty((N_BOOT, len(METHODS))) for s in scopes}
    for k, draw in enumerate(draws):
        sample = test.iloc[np.concatenate([indices[brands[j]] for j in draw])]
        for scope in scopes:
            part = sample if scope == "pooled" else sample.loc[sample.origin_month.eq(scope)]
            boot[scope][k] = correlations(part)
    records = []
    baseline = METHODS.index("model_forecast")
    for scope in scopes:
        part = test if scope == "pooled" else test.loc[test.origin_month.eq(scope)]
        observed = correlations(part)
        for j, method in enumerate(METHODS):
            lo, hi, n = interval(boot[scope][:, j])
            dlo, dhi, dn = interval(boot[scope][:, j] - boot[scope][:, baseline])
            records.append({"analysis_status": "post-hoc exploratory", "scope": scope, "method": method,
                            "n_rows": len(part), "n_brands": part.slug.nunique(),
                            "spearman": observed[j], "ci_low": lo, "ci_high": hi,
                            "finite_boot_draws": n,
                            "rho_difference_vs_model_forecast": observed[j] - observed[baseline],
                            "difference_ci_low": dlo, "difference_ci_high": dhi,
                            "finite_paired_draws": dn, "bootstrap_draws": N_BOOT, "seed": SEED})
    return pd.DataFrame(records), excluded, hashlib.sha256(draws.astype("<i8").tobytes()).hexdigest()


def md_table(df: pd.DataFrame, columns: list[str] | None = None) -> str:
    d = df if columns is None else df[columns]
    def cell(v):
        if pd.isna(v):
            return "NA"
        if isinstance(v, (float, np.floating)):
            return f"{v:.4f}"
        return str(v).replace("|", "/")
    return "\n".join(["| " + " | ".join(d.columns) + " |",
                      "| " + " | ".join(["---"] * len(d.columns)) + " |"] +
                     ["| " + " | ".join(map(cell, row)) + " |" for row in d.itertuples(index=False, name=None)])


def figures(frame: pd.DataFrame, watch: pd.DataFrame) -> None:
    folder = OUT / "figures"
    folder.mkdir(exist_ok=True)
    names = frame[["slug", "brand_name"]].drop_duplicates().sort_values("slug")
    fig, axes = plt.subplots(6, 5, figsize=(18, 17), sharex=True)
    for ax, b in zip(axes.flat, names.itertuples()):
        g = frame.loc[frame.slug.eq(b.slug)].sort_values("origin_month")
        dates = pd.to_datetime(g.origin_month + "-01")
        ax.plot(dates, g.index_pca, "o-", ms=3, lw=1.3, label="PCA")
        ax.plot(dates, g.index_equal_weight, ".--", ms=3, lw=1, alpha=.7, label="Equal weight")
        ax.axhline(0, color="grey", lw=.6)
        ax.axvspan(pd.Timestamp("2026-05-01"), pd.Timestamp("2026-07-31"), color="grey", alpha=.1)
        ax.set_title(b.brand_name, fontsize=10)
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.tick_params(axis="x", labelrotation=35, labelsize=8)
        ax.tick_params(axis="y", labelsize=8)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Post-hoc Brand Momentum Index — frozen training scaler/PCA", fontsize=16)
    fig.text(.5, .015, "Gaps = unavailable permitted components. Grey = test origins. Training scores are descriptive; scores are not predicted growth.", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .035, 1, .97))
    fig.savefig(folder / "index_over_time.png", dpi=180)
    plt.close(fig)
    w = watch.sort_values(["index_pca", "slug"], ascending=[False, True]).copy()
    fig, ax = plt.subplots(figsize=(12, 12))
    colours = {"green": "#33875f", "amber": "#c79526", "red": "#c95353", "": "#888888"}
    y = np.arange(len(w))
    ax.barh(y, w.index_pca, color=[colours[c] for c in w.label])
    labels = [n + ("  ?" if bool(u) else "") + ("  *" if s else "")
              for n, u, s in zip(w.brand_name, w.uncertain, w.seasonal_caution)]
    ax.set_yticks(y, labels, fontsize=10)
    ax.invert_yaxis()
    ax.axvline(0, color="black", lw=.7)
    ax.set_xlabel("PC1 score (relative colour bands; not predicted growth)")
    ax.set_title("2026-10 Brand Momentum watchlist — post-hoc", fontsize=15)
    fig.text(.5, .015, "? = top-third Chronos width; * = seasonal caution. Flags do not alter labels. New brands excluded.", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .035, 1, 1))
    fig.savefig(folder / "watchlist_2026-10.png", dpi=180)
    plt.close(fig)


def write_readme(frame, watch, new, fit, loadings, validation, missing, meta):
    p = validation.loc[validation.scope.eq("pooled") & validation.method.eq("index_pca")].iloc[0]
    if p.difference_ci_low > 0:
        conclusion = "The PCA index adds ranking information over model_forecast on this exploratory test: its paired pooled 95% difference interval is wholly above zero."
    elif p.difference_ci_high < 0:
        conclusion = "The PCA index does not add value over model_forecast: its pooled test correlation is lower, with the paired 95% difference interval wholly below zero."
    else:
        conclusion = "There is no demonstrated added value over model_forecast: the paired pooled 95% difference interval includes zero."
    fit_counts = fit.groupby("origin_month").size().rename("n_fit_rows").reset_index()
    coverage = frame.groupby(["split", "origin_month"]).agg(
        n_rows=("slug", "size"), n_scored=("index_pca", "count"),
        n_ranked=("portfolio_rank", "count")).reset_index()
    flag_counts = watch.groupby("label").agg(n=("slug", "size"), uncertain=("uncertain", "sum"),
                                            seasonal_caution=("seasonal_caution", "sum")).reset_index()
    text = f"""# Brand Momentum Index — post-hoc exploratory analysis

This index was specified after E's locked test had already been scored. Its
[protocol](PROTOCOL.md) was committed alone as `{meta['protocol_commit']}`
**before any index or validation computation**, then left unchanged. Source
snapshot: `{BASE}`. This is a downstream ranking summary, not a replacement for
E's forecasting evaluation or a new confirmatory holdout.

## Results

**{conclusion}**

Pooled Spearman difference (PCA minus model_forecast): {p.rho_difference_vs_model_forecast:.4f},
paired brand-cluster 95% interval [{p.difference_ci_low:.4f}, {p.difference_ci_high:.4f}].
All methods below use the same complete-case test cohort. Higher rho is better.
Rows are resampled by brand, preserving the three overlapping test origins.

{md_table(validation, ['scope', 'method', 'n_rows', 'spearman', 'ci_low', 'ci_high', 'rho_difference_vs_model_forecast', 'difference_ci_low', 'difference_ci_high'])}

Validation uses May–July 2026 **origins**, with targets in the following three
months, not holiday-season origins. Seasonal cautions are a separate post-hoc
October diagnostic. Bootstrap draws = {N_BOOT}, seed = {SEED}; the finite-draw
counts are in validation.csv. Test exclusions = {meta['test_exclusions']}.

## Components and frozen fit

All four components use only publication/Trends months <= origin t and complete
inclusive calendar windows through 2026-10:

- search_yoy = log1p(mean GT[t-2..t]) - log1p(mean GT[t-14..t-12]).
- model_forecast = E's trends_only y_pred: out_of_fold for training, test for
  May–July, future for August–October. rolling_retrospective is never used.
- posting_change = log1p(sum posts[t-2..t]) - log1p(sum posts[t-5..t-3]).
  Every month must have D's observed coverage status; unavailable is never zero.
- announcement_share = keyword-positive / classified captioned posts, pooled
  over t-2..t. Empty captions are excluded and their count is reported. All
  three months must be observed; post keys/months exactly match the numeric
  exports. This secondary proxy is not verified launch activity.

The caption method was selected using independent Claude/ChatGPT reviews,
**not human labels**; its small-sample precision uncertainty is described in
[the caption audit](../../data/instagram/caption_news/README.md). The
three-component ablation below removes its influence without changing fit or
test membership. No caption model or collection was rerun.

Only complete four-component rows in E's fixed 2025-01..2026-02 training split
fit either scaler/PCA. E supplies compliant OOF forecasts for just three
months; other training months and the purge stay explicitly unscored. The
three-component PCA uses precisely the same {len(fit)} fit rows.

{md_table(fit_counts)}

Each component is standardised using its training mean and population SD.
Full-SVD PC1 is oriented to positive search_yoy loading; its score is the dot
product of the centred standardised vector and the signed unit loading vector.
Equal weight = mean of the four standardised components. The three-component
ablation has its own training-only scaler/PCA. No target-based weights, tuning,
imputation or later refitting. Loadings are PCA coefficients, not coefficients
from a supervised growth regression.

{md_table(loadings, ['index_version', 'component', 'training_mean', 'training_scale', 'pc1_loading', 'explained_variance_ratio'])}

PCA maximises component variance, not correlation with future demand. Component
directions can disagree; a positive search loading does not force other loadings
positive. Training-period scores use the full frozen training fit and are
descriptive in-sample scores, not point-in-time estimates of a 2025-deployed index.

## October watchlist and flags

All 30 existing brands are ranked by descending PCA score, ties by slug:
1–9 green, 10–21 amber, 22–30 red. A green label means a relative top-30%
score, and can accompany a negative model forecast. No label is assigned if an
origin lacks a score for any of the 30; reduced-universe ranks are not substituted.

{md_table(watch, ['portfolio_rank', 'brand_name', 'index_pca', 'model_forecast', 'label', 'flags'])}

{md_table(flag_counts)}

Uncertain = ten widest Chronos growth intervals per origin (ties by slug),
independently of the index. Widths exist only in May–October 2026; outside that
range the uncertainty value is missing and uncertainty_flag_available is false.
Widths are a relative uncertainty indicator; the existing Chronos calibration
does not support treating these as calibrated 80% intervals. Seasonal caution
marks **all** October brands in the existing seasonal sign-disagreement file,
including a disagreement from either seasonal arm. Neither flag changes labels.

![Index over time by brand](figures/index_over_time.png)

![October watchlist](figures/watchlist_2026-10.png)

## New brands — separate frozen-transform case study

Not used in fitting or test validation and assigned **no portfolio ranks or
colour labels**. Trends come directly from the four files in Google Trends New
Brands.zip. E's existing October trends_only predictions are used. D's original
post aggregation script is run unchanged with its documented new-brand inputs
and snapshot date, saving only the separate monthly summary/checks under
new_brand_activity/. Counts, coverage and caption denominators use the same rules.

{md_table(new, ['brand_name', *COMPONENTS, 'index_pca', 'index_equal_weight', 'missing_components'])}

## Coverage, descriptive engagement and limits

{md_table(coverage)}

component_missingness.csv gives every unavailable component with the offending
months/source reason, including nominal early training origins without OOF
forecasts. fit_rows.csv is the exact fitting cohort; test_exclusions.csv records
common-cohort exclusions. momentum_index.csv preserves the full 30 x 22 grid,
including purge and otherwise unscoreable rows; no alternate forecast source is
substituted. Component and flag availability columns distinguish missingness
from a true zero or a false flag.

mean_log1p_likes_change is **descriptive only**: arithmetic mean of D's monthly
mean_log1p_likes_observed over t-2..t minus that over t-5..t-3, requiring all six
observed finite summaries. Likes/comments were cumulative at the Nov-2026 scrape;
they are never fitted, ranked, or used as historical predictors.

Google Trends is independently normalised within each full retrieved series;
future peaks can affect historical scaling, the log1p change is not exactly
scale invariant, and one extraction cannot quantify sampling variation. Raw
levels/ranks are not absolute cross-brand search volumes or sales. Publication
windows enforce the historical month cutoff, but the Nov-2026 Instagram snapshot
does not establish true point-in-time completeness; captions may have changed
after publication. E's OOF forecasts retain E's already selected settings. The
index evaluation, announcement selection and seasonal sensitivity are post-hoc.
Correlated signals, sparse OOF coverage and only three test origins limit
generalisation. New-brand distribution shift is not corrected by frozen scaling.

## Protocol deviations

None. The three-month OOF fitting restriction, unavailable early-origin scores,
absence of pre-May Chronos widths, complete-case rules and secondary-component
ablation were explicitly frozen before computation. No existing file, target,
split, model result, caption classification or Trends observation was changed.

## Reproduce

From the repository root, using the committed protocol and code:

```bash
python -m pip install numpy=={VERSIONS['numpy']} pandas=={VERSIONS['pandas']} scipy=={VERSIONS['scipy']} scikit-learn=={VERSIONS['scikit-learn']} matplotlib=={VERSIONS['matplotlib']}
python -B src/index/build_momentum_index.py
```

Python {VERSIONS['python']}; CPU; deterministic full SVD; bootstrap seed {SEED}.
The builder checks the exact runtime versions and the separately committed,
unchanged protocol before computation. It writes only outputs/index/ and never
rewrites PROTOCOL.md. metadata.json records code/protocol commits, source digests,
runtime versions, cohort counts and post-key checks. Generated tables and this
README are computed from the inputs, rather than transcribed numbers.
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")


def main() -> None:
    meta = freeze_check()  # Must precede even component construction.
    before = {p: digest(ROOT / p) for p in INPUTS}
    brands, candidates = read("brands.csv"), read("new_brands.csv")
    assert len(brands) == 30 and len(candidates) == 4
    assert set(candidates.slug) == {"baggu", "dusen-dusen", "our-place", "owala"}
    assert not set(brands.slug) & set(candidates.slug)
    targets = read("outputs/trends/targets_and_split.csv")
    unique(targets, ["slug", "origin_month"])
    assert len(targets) == 570
    assert targets.groupby("split").size().to_dict() == {"purge": 60, "test": 90, "train": 420}
    assert set(targets.loc[targets.split.eq("train"), "origin_month"]) == set(
        str(m) for m in pd.period_range("2025-01", "2026-02", freq="M"))
    predictions = allowed_forecasts(targets)
    news, caption_checks = captions(pd.concat([brands, candidates], ignore_index=True))
    grid = pd.MultiIndex.from_product([sorted(brands.slug),
            [str(m) for m in pd.period_range("2025-01", "2026-10", freq="M")]],
            names=["slug", "origin_month"]).to_frame(index=False)
    grid = grid.merge(targets, on=["slug", "origin_month"], how="left", validate="one_to_one")
    grid["split"] = grid["split"].fillna("future")
    grid = grid.merge(brands[["slug", "brand_name"]], on="slug", validate="many_to_one")
    frame, missing = components(grid, trends_by_brand(read("outputs/trends/trends_monthly.csv")),
                                read("outputs/instagram/monthly_post_activity.csv"), news,
                                predictions, "existing")
    fit = frame.loc[frame.split.eq("train") & frame.components_complete].copy()
    assert set(fit.origin_month) <= set(OOF) and len(fit) <= 90 and len(fit) > len(COMPONENTS)
    assert fit.forecast_source_split.eq("out_of_fold").all()
    models, loadings = fit_transformers(fit)
    frame = labels_and_flags(score(frame, models))
    validation, excluded, draws_hash = validate(frame)
    new_activity = aggregate_new_posts()
    new_predictions = read("outputs/models/new_brand_predictions.csv")
    new_predictions = new_predictions.loc[new_predictions.model.eq("trends_only") &
                                           new_predictions.forecast_origin.eq("2026-10")].copy()
    new_predictions = new_predictions.rename(columns={"forecast_origin": "origin_month",
                                                       "predicted_growth": "model_forecast"})
    assert len(new_predictions) == 4 and new_predictions.status.eq("scored").all()
    new_predictions["forecast_source_split"] = "new_brand_future"
    new_grid = candidates[["slug", "brand_name"]].copy()
    new_grid["origin_month"] = "2026-10"
    new_grid["split"] = "new_brand_future"
    new_frame, new_missing = components(new_grid, trends_by_brand(new_trends(candidates)), new_activity,
                                       news, new_predictions[["slug", "origin_month", "model_forecast",
                                                              "forecast_source_split"]], "new")
    new_frame = score(new_frame, models).sort_values("slug")
    assert "portfolio_rank" not in new_frame and "label" not in new_frame
    watch = frame.loc[frame.origin_month.eq("2026-10")].sort_values(["portfolio_rank", "slug"])
    missing_df = pd.DataFrame(missing + new_missing, columns=["universe", "slug", "origin_month", "component", "reason"])
    # Structural checks independent of the descriptive result values.
    assert len(frame) == 660 and not frame.duplicated(["slug", "origin_month"]).any()
    assert not frame.forecast_source_split.eq("rolling_retrospective").any()
    assert frame.loc[frame.split.eq("purge"), "index_pca"].isna().all()
    assert set(frame.loc[frame.index_pca.notna(), "origin_month"]) <= set(OOF + TEST + FUTURE)
    for t, g in frame.groupby("origin_month"):
        if g.index_pca.notna().sum() == 30:
            assert g.label.value_counts().to_dict() == {"amber": 12, "green": 9, "red": 9}
        else:
            assert g.label.eq("").all() and g.portfolio_rank.isna().all()
        if t in TEST + FUTURE:
            assert g.uncertain.sum() == 10
        else:
            assert g.uncertain.isna().all()
    assert not frame.loc[frame.origin_month.ne("2026-10"), "seasonal_caution"].any()
    assert np.isfinite(frame.loc[frame.components_complete, METHODS]).all().all()
    assert frame.announcement_share.dropna().between(0, 1).all()
    assert before == {p: digest(ROOT / p) for p in INPUTS}, "A frozen input changed"
    meta.update(input_sha256=before, n_fit_rows=len(fit), fit_origins=sorted(fit.origin_month.unique()),
                fit_rows_by_origin=fit.groupby("origin_month").size().to_dict(),
                test_exclusions=len(excluded), common_test_rows=int(validation.n_rows.max()),
                caption_checks=caption_checks, bootstrap_draws=N_BOOT, bootstrap_seed=SEED,
                bootstrap_draw_indices_sha256=draws_hash, protocol_deviations=[],
                existing_rows=len(frame), scored_existing_rows=int(frame.index_pca.notna().sum()),
                new_brand_rows=len(new_frame), new_brand_scored=int(new_frame.index_pca.notna().sum()),
                invariants_passed=True)
    save(frame, "momentum_index.csv")
    save(watch, "watchlist_2026-10.csv")
    save(validation, "validation.csv")
    save(new_frame, "new_brands_2026-10.csv")
    save(fit[["slug", "origin_month", "forecast_source_split", *COMPONENTS]], "fit_rows.csv")
    save(loadings, "pca_loadings.csv")
    save(missing_df, "component_missingness.csv")
    save(excluded, "test_exclusions.csv")
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    figures(frame, watch)
    write_readme(frame, watch, new_frame, fit, loadings, validation, missing_df, meta)
    assert digest(ROOT / PROTOCOL) == meta["protocol_sha256"]
    print("POST-HOC EXPLORATORY — validation (paired delta vs model_forecast)")
    print(validation.to_string(index=False))
    print("\nFit loadings\n" + loadings.to_string(index=False))
    print("\n2026-10 watchlist\n" + watch[["portfolio_rank", "brand_name", "index_pca", "label", "flags"]].to_string(index=False))
    print("\nNew brands — no portfolio rank or label\n" + new_frame[["brand_name", *COMPONENTS, "index_pca", "index_equal_weight", "missing_components"]].to_string(index=False))


if __name__ == "__main__":
    main()
