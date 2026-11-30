"""Check three topic level shifts against simultaneously fetched search terms.

    python -u -B src/trends/level_shift_check.py --fetch
    python -B src/trends/level_shift_check.py --analyse-only

Only the first command contacts Google, once per brand comparison (plus the
original collector's bounded 429 retries). The second reuses that saved run.
Writes only outputs/trends/level_shift_check/; existing observations stay frozen.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import platform
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/trends/level_shift_check"
LEGACY = ROOT / "src/trends/fetch_google_trends.py"
STORED = ROOT / "outputs/trends/trends_monthly.csv"
CONFIG = {
    "aesop": {"queries": [("Aesop skincare", True), ("Aesop", False)],
              "before": ["2026-02"], "after": ["2026-04"],
              "persistence": [str(m) for m in pd.period_range("2026-04", "2026-10", freq="M")]},
    "artemide": {"queries": [("Artemide", True)], "before": ["2025-10"],
                 "after": ["2025-11"],
                 "persistence": [str(m) for m in pd.period_range("2025-11", "2026-10", freq="M")]},
    "jo-malone-london": {"queries": [("Jo Malone London perfume", True), ("Jo Malone", True)],
                         "before": ["2025-08", "2025-09", "2025-10"],
                         "after": ["2026-08", "2026-09", "2026-10"],
                         "persistence": ["2026-08", "2026-09", "2026-10"]},
}
RECENT = ["2026-08", "2026-09", "2026-10"]
YEAR_AGO = ["2025-08", "2025-09", "2025-10"]

RULES = """# Google Trends topic level-shift check

## Verdict rule — specified before collection and before results

For each brand, **shift confirmed** if at least one unambiguous query has an
October-2026 search-vs-last-year reading with the same nonzero sign as the
fresh topic, and at least half its absolute magnitude. Otherwise, **shift not
confirmed in query data**. A missing topic or missing eligible query prevents a
complete verdict and is reported as **unavailable**, never as negative evidence.
The reading is exactly:

`log1p(mean GT[2026-08..2026-10]) - log1p(mean GT[2025-08..2025-10])`.

**Aesop skincare** counts for Aesop; **Aesop** alone is ambiguous (including
Aesop's Fables), is reported, and **does not count**. Artemide, Jo Malone London
perfume and Jo Malone are the other requested query checks. A zero topic
reading does not establish a directional shift. No keywords or thresholds are
changed in response to the data. This rule checks the October year-on-year
signal; it does not by itself establish the exact timing of a February–April
or October–November discontinuity.

Before/after level windows (arithmetic means of complete monthly values):

| Brand | Before | After | Additional persistence window |
| --- | --- | --- | --- |
| Aesop | 2026-02 | 2026-04 | 2026-04..2026-10 |
| Artemide | 2025-10 | 2025-11 | 2025-11..2026-10 |
| Jo Malone London | 2025-08..2025-10 | 2026-08..2026-10 | 2026-08..2026-10 |

For a separate **fresh-versus-stored topic** persistence diagnostic, the shift
is still present if the fresh before/after change has the same direction as
the stored change and `abs(log(after / before))` is at least half the stored
absolute log ratio. This ratio criterion is invariant to multiplicative
normalisation, unlike the requested log1p reading. All four window means must
be positive; otherwise this diagnostic is unavailable. This is separate from
the query-based verdict and is descriptive, not a significance test.

## Collection and interpretation

One run, one joint comparison payload **per brand**: that brand's topic ID from
brands.csv plus its requested query strings. No independent topic/query pulls,
no alternative sample selection and no new suggestion lookup. The original
fetch_google_trends.py functions are reused: fetch_interest, TopicTrendReq,
monthly_series, is_429 and its argument defaults. A small in-memory subclass
adapts its single-keyword wrapper to one multi-series payload and restores
column labels before pytrends parses the response. The source file is unchanged.

Settings: Worldwide `geo=""`, Web Search `gprop=""`, category 0,
`timeframe="today 5-y"`, `hl="en-US"`, `tz=0`, timeout `(10,30)`.
Between brand requests: 10 seconds plus U(0,3) seconds; HTTP 429: at most
3 retries after the initial attempt, with backoff 60*2^retry + U(0,10) seconds.
On persistent 429 the run stops, preserving partial results. Other errors are
recorded and the run continues to the next requested brand. The run lock
prevents a second fetch; --analyse-only never contacts Google.

All weekly points, including partial flags, are retained. Each series is
aggregated with the original monthly_series function: arithmetic mean of
weekly values assigned by the weekly timestamp's calendar month, not a
day-weighted average. Save the returned boundary months, but use only complete
months through **2026-10** for correlation and readings: exclude the first
boundary month, current/future months and any month containing a partial point.
Do not fill missing observations with zero. Every level/reading window requires
all its months. Pearson correlations use pairwise complete months and report n;
undefined correlations remain missing. The stored topic is an additional row,
correlated with the fresh topic on their common complete-month overlap.

Joint responses share the comparison request and normalisation context; Google
does not expose sample IDs, so an identical underlying sample cannot be
independently verified. Do not compare absolute values across separate brand
requests or directly equate jointly normalised fresh levels with stored
single-series levels. Integer rounding and low-volume queries can yield zeros;
log1p growth is not scale invariant. Topics include related searches across
languages, while these query strings have narrower coverage. A disagreement is
consistent with classification/coverage differences but **does not prove a
classification artefact**, nor does confirmation prove real-world demand or
sales. One run cannot estimate repeated-sampling variability. Compare fresh
versus stored topic shape to distinguish a persistent topic/query disagreement
from a change in the sampled topic itself; causes remain observational.

Official references: [Google's topics/search-term definitions](https://support.google.com/trends/answer/4359550)
and [sampling/normalisation FAQ](https://support.google.com/trends/answer/4365533).

## Run commands

From the repository root, with pytrends 4.9.2, pandas, numpy and requests:

```bash
python -m pip install pytrends==4.9.2 pandas numpy requests
python -u -B src/trends/level_shift_check.py --fetch
# Recompute tables from this saved run, without another Google request:
python -B src/trends/level_shift_check.py --analyse-only
```

Actual versions, timestamps, topic IDs, request groups, hashes and failures are
recorded in run.json. No original Trends observation, model result, index or
training/test split is modified.

"""


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_collector():
    spec = importlib.util.spec_from_file_location("original_trends_collector", LEGACY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.LOG_PATH = OUT / "fetch_log.txt"  # Redirect logs without changing its source.
    return module


def grouped_fetch(collector, topic: dict, queries: list[str], settings) -> pd.DataFrame:
    """Reuse the actual original fetch/retry loop with a multi-series adapter."""
    original_class = collector.TopicTrendReq
    keywords = [topic, *queries]
    labels = ["topic", *[f"query_{i+1}" for i in range(len(queries))]]

    class ComparisonRequest(original_class):
        def build_payload(self, kw_list, **kwargs):
            assert kw_list == [topic]
            return super().build_payload(keywords, **kwargs)

        def interest_over_time(self):
            # fetch_interest sets ["value"] for its original one-column request.
            # Reset these local labels to the joint payload's column order.
            self.kw_list = labels
            return super().interest_over_time()

    collector.TopicTrendReq = ComparisonRequest
    try:
        frame = collector.fetch_interest(topic, max_retries=settings.max_retries,
                                         backoff_seconds=settings.backoff)
        assert set(frame.columns) == set(labels + ["isPartial"]), frame.columns
        assert frame.index.is_unique and frame.index.is_monotonic_increasing
        assert frame[labels].notna().all().all()
        assert frame[labels].ge(0).all().all() and frame[labels].le(100).all().all()
        return frame
    finally:
        collector.TopicTrendReq = original_class


def fetch(collector) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "run.json").exists():
        raise SystemExit("A collection run is already recorded. Use --analyse-only; no second fetch permitted.")
    settings = collector.parse_args([])
    assert settings.max_retries == 3 and settings.delay == 10 and settings.backoff == 60
    brands = pd.read_csv(ROOT / "brands.csv").set_index("slug")
    assert brands.loc[list(CONFIG), "trends_source"].eq("topic").all()
    run = {"started_at_utc": now(), "status": "running", "one_collection_run": True,
           "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
           "code_sha256": sha(Path(__file__)), "collector_sha256": sha(LEGACY),
           "stored_trends_sha256": sha(STORED), "brands_sha256": sha(ROOT / "brands.csv"),
           "versions": {"python": platform.python_version(), **{
               p: importlib.metadata.version(p) for p in ["pytrends", "pandas", "numpy", "requests"]}},
           "settings": {"timeframe": collector.TIMEFRAME, "geo": "", "cat": 0, "gprop": "",
                        "hl": "en-US", "tz": 0, "timeout": [10, 30], "delay": settings.delay,
                        "delay_jitter": [0, 3], "max_429_retries": settings.max_retries,
                        "backoff": settings.backoff, "backoff_jitter": [0, 10]},
           "brands": {}}
    # Write the rule before the first network call or result computation.
    (OUT / "README.md").write_text(RULES + "## Results\n\nCollection in progress.\n", encoding="utf-8")
    write_json(OUT / "run.json", run)
    (OUT / "weekly").mkdir(exist_ok=True)
    for i, (slug, cfg) in enumerate(CONFIG.items()):
        topic = {"mid": brands.at[slug, "trends_term"], "name": brands.at[slug, "brand_name"], "type": "Topic"}
        labels = ["topic", *[f"query_{j+1}" for j in range(len(cfg["queries"]))]]
        entry = {"topic": topic, "queries": [{"text": q, "eligible_for_verdict": ok}
                                                   for q, ok in cfg["queries"]],
                 "columns_in_request_order": labels, "started_at_utc": now(), "status": "running"}
        run["brands"][slug] = entry
        write_json(OUT / "run.json", run)
        collector.log(f"Joint comparison: {slug}: {[topic['mid'], *[q for q, _ in cfg['queries']]]}")
        try:
            frame = grouped_fetch(collector, topic, [q for q, _ in cfg["queries"]], settings)
            path = OUT / "weekly" / f"{slug}.csv"
            frame.to_csv(path, index_label="date", lineterminator="\n")
            entry.update(status="success", n_weekly_points=len(frame), weekly_sha256=sha(path),
                         first_date=str(frame.index.min()), last_date=str(frame.index.max()))
            collector.log(f"Saved {slug}: {len(frame)} weekly points, {len(labels)} jointly fetched series")
        except Exception as exc:
            entry.update(status="failed", error_type=type(exc).__name__, error=str(exc),
                         persistent_429=bool(collector.is_429(exc)))
            collector.log(f"FAILED {slug}: {type(exc).__name__}: {exc}")
            if collector.is_429(exc):
                entry["finished_at_utc"] = now()
                run["status"] = "stopped_persistent_429"
                write_json(OUT / "run.json", run)
                break
        entry["finished_at_utc"] = now()
        write_json(OUT / "run.json", run)
        if i < len(CONFIG) - 1:
            time.sleep(settings.delay + collector.random.uniform(0, 3))
    if run["status"] == "running":
        run["status"] = "complete" if all(e["status"] == "success" for e in run["brands"].values()) else "complete_with_failures"
    run["finished_at_utc"] = now()
    assert sha(LEGACY) == run["collector_sha256"] and sha(STORED) == run["stored_trends_sha256"]
    write_json(OUT / "run.json", run)
    return run


def mean_window(series: pd.Series, window: list[str]) -> float:
    values = series.reindex(window)
    return float(values.mean()) if values.notna().all() else np.nan


def yoy(series: pd.Series) -> float:
    recent, old = mean_window(series, RECENT), mean_window(series, YEAR_AGO)
    return float(np.log1p(recent) - np.log1p(old))


def correlation(a: pd.Series, b: pd.Series) -> tuple[float, int]:
    paired = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    r = paired.a.corr(paired.b) if len(paired) >= 3 and paired.a.nunique() > 1 and paired.b.nunique() > 1 else np.nan
    return float(r), len(paired)


def table(frame: pd.DataFrame, columns: list[str]) -> str:
    def fmt(v):
        if pd.isna(v):
            return "NA"
        if isinstance(v, (float, np.floating)):
            return f"{v:.4f}"
        return str(v).replace("|", "/")
    d = frame[columns]
    return "\n".join(["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"] +
                     ["| " + " | ".join(map(fmt, row)) + " |" for row in d.itertuples(index=False, name=None)])


def analyse(collector, run: dict) -> None:
    assert sha(STORED) == run["stored_trends_sha256"], "Stored data changed since collection"
    assert sha(LEGACY) == run["collector_sha256"], "Original collector changed since collection"
    stored = pd.read_csv(STORED)
    stored = stored[stored.month.le("2026-10") & stored.month.ge(stored.valid_from.str[:7])]
    series_dir = OUT / "series"
    series_dir.mkdir(exist_ok=True)
    records, verdicts, comparisons = [], [], []
    for slug, cfg in CONFIG.items():
        original = stored.loc[stored.slug.eq(slug)].set_index("month").trend_value.sort_index()
        series = {"stored_topic": original}
        entry = run["brands"].get(slug, {})
        descriptions = {"topic": entry.get("topic", {}).get("mid", "topic request unavailable"),
                        **{f"query_{j+1}": q for j, (q, _) in enumerate(cfg["queries"])},
                        "stored_topic": "stored topic (frozen)"}
        if entry.get("status") == "success":
            weekly_path = OUT / "weekly" / f"{slug}.csv"
            assert sha(weekly_path) == entry["weekly_sha256"]
            frame = pd.read_csv(weekly_path, index_col="date", parse_dates=["date"])
            frame["isPartial"] = frame.isPartial.astype(str).str.lower().eq("true")
            first = str(frame.index.min().to_period("M"))
            run_month = run["started_at_utc"][:7]
            partial = frame.isPartial.resample("MS").max().fillna(False)
            for label in entry["columns_in_request_order"]:
                monthly = collector.monthly_series(frame[[label]].rename(columns={label: "value"}))
                d = monthly.rename("value").to_frame()
                d["month"] = d.index.strftime("%Y-%m")
                d["complete_month"] = (d.month.gt(first) & d.month.lt(run_month) & d.month.le("2026-10")
                                       & ~partial.reindex(d.index, fill_value=True))
                d["n_weekly_points"] = frame[label].resample("MS").count().reindex(d.index)
                d.to_csv(series_dir / f"{slug}__{label}.csv", index_label="date", float_format="%.12g")
                series[label] = d.loc[d.complete_month].set_index("month").value
        topic = series.get("topic", pd.Series(dtype=float))
        readings = {}
        for label in ["topic", *[f"query_{j+1}" for j in range(len(cfg["queries"]))], "stored_topic"]:
            values = series.get(label, pd.Series(dtype=float))
            r, n = correlation(values, topic)
            reading = yoy(values)
            eligible = label.startswith("query_") and cfg["queries"][int(label.split("_")[1])-1][1]
            readings[label] = reading
            records.append({"slug": slug, "series": label, "term": descriptions[label],
                            "eligible_query": bool(eligible), "available": label in series,
                            "pearson_vs_fresh_topic": r, "n_complete_pairs": n,
                            "search_vs_last_year_2026_10": reading,
                            "mean_before": mean_window(values, cfg["before"]),
                            "mean_after": mean_window(values, cfg["after"]),
                            "mean_persistence_window": mean_window(values, cfg["persistence"]),
                            "before_months": ",".join(cfg["before"]), "after_months": ",".join(cfg["after"]),
                            "persistence_months": ",".join(cfg["persistence"])})
        eligible_labels = [f"query_{j+1}" for j, (_, ok) in enumerate(cfg["queries"]) if ok]
        topic_reading = readings["topic"]
        confirming = [descriptions[q] for q in eligible_labels if np.isfinite(readings[q]) and
                      np.isfinite(topic_reading) and readings[q] * topic_reading > 0 and
                      abs(readings[q]) >= 0.5 * abs(topic_reading)]
        if confirming:
            verdict = "shift confirmed"
        elif not np.isfinite(topic_reading) or any(not np.isfinite(readings[q]) for q in eligible_labels):
            verdict = "unavailable"
        else:
            verdict = "shift not confirmed in query data"
        verdicts.append({"slug": slug, "verdict": verdict, "confirming_queries": "; ".join(confirming),
                         "fresh_topic_reading": topic_reading,
                         "required_query_magnitude": abs(topic_reading) * 0.5,
                         "collection_status": entry.get("status", "not_attempted_after_stop"),
                         "error": entry.get("error", "")})
        bf, af = mean_window(topic, cfg["before"]), mean_window(topic, cfg["after"])
        bs, ast = mean_window(original, cfg["before"]), mean_window(original, cfg["after"])
        positive = all(np.isfinite(v) and v > 0 for v in [bf, af, bs, ast])
        fresh_ratio, stored_ratio = (float(np.log(af/bf)), float(np.log(ast/bs))) if positive else (np.nan, np.nan)
        present = (bool(fresh_ratio * stored_ratio > 0 and abs(fresh_ratio) >= .5 * abs(stored_ratio))
                   if positive else None)
        r, n = correlation(topic, original)
        comparisons.append({"slug": slug, "pearson_fresh_vs_stored": r, "n_complete_pairs": n,
                            "stored_before": bs, "stored_after": ast, "fresh_before": bf, "fresh_after": af,
                            "stored_after_before_ratio": ast/bs if bs > 0 else np.nan,
                            "fresh_after_before_ratio": af/bf if bf > 0 else np.nan,
                            "stored_log_level_ratio": stored_ratio, "fresh_log_level_ratio": fresh_ratio,
                            "shift_still_present": present, "stored_search_vs_last_year": readings["stored_topic"],
                            "fresh_search_vs_last_year": topic_reading})
    result = pd.DataFrame(records)
    verdict_df, comparison_df = pd.DataFrame(verdicts), pd.DataFrame(comparisons)
    for name, df in [("results.csv", result), ("verdicts.csv", verdict_df), ("fresh_vs_stored.csv", comparison_df)]:
        df.to_csv(OUT / name, index=False, float_format="%.12g", lineterminator="\n")
    readme = RULES + "## Results\n\n"
    readme += f"Run status: **{run['status']}**. Started {run['started_at_utc']}; finished {run.get('finished_at_utc', 'not recorded')}.\n\n"
    readme += table(result, ["slug", "series", "term", "pearson_vs_fresh_topic", "n_complete_pairs",
                             "search_vs_last_year_2026_10", "mean_before", "mean_after", "mean_persistence_window"]) + "\n\n"
    readme += "### Query-based verdicts\n\n" + table(verdict_df, ["slug", "verdict", "confirming_queries", "fresh_topic_reading", "required_query_magnitude"]) + "\n\n"
    readme += "### Fresh versus frozen topic\n\n" + table(comparison_df, ["slug", "pearson_fresh_vs_stored", "n_complete_pairs", "stored_after_before_ratio", "fresh_after_before_ratio", "shift_still_present", "stored_search_vs_last_year", "fresh_search_vs_last_year"]) + "\n\n"
    for v, c in zip(verdicts, comparisons):
        if v["verdict"] == "unavailable":
            meaning = "Fresh comparison unavailable: cannot distinguish sampling changes from topic classification or confirm a real shift."
        elif c["shift_still_present"] and v["verdict"] == "shift not confirmed in query data":
            meaning = "The topic discontinuity persists under the fresh/stored diagnostic, but the unambiguous query does not meet the specified confirmation rule. This is consistent with a topic/query coverage or classification issue; it does not establish its cause."
        elif v["verdict"] == "shift confirmed":
            meaning = "At least one eligible query corroborates the October year-on-year direction and magnitude by the specified rule. That supports a shared search-interest signal, without proving that Google's topic classification is stable or that the exact local step is real-world demand."
        else:
            meaning = "The fresh topic does not retain the stored discontinuity under the specified persistence diagnostic, and query confirmation is absent. Re-sampling, revised history or request differences remain possible explanations; classification cannot be isolated."
        readme += f"- **{v['slug']}**: {meaning}\n"
    failures = verdict_df.loc[verdict_df.collection_status.ne("success")]
    if len(failures):
        readme += "\n### Collection failures\n\n" + table(failures, ["slug", "collection_status", "error"]) + "\n\nNo failed request is replaced with stored data, fabricated queries or a negative verdict.\n"
    readme += "\n### Files and provenance\n\nweekly/ retains the joint returned points; series/ saves each fresh monthly series including completeness flags. results.csv contains the printed table, verdicts.csv the literal rule outcome, fresh_vs_stored.csv the separate persistence check. run.json and fetch_log.txt preserve the single run and failures. Stored-topic rows are read-only references; no baseline, forecast or index is recomputed.\n\n"
    readme += table(pd.DataFrame([{"package": k, "version": v} for k, v in run["versions"].items()]), ["package", "version"]) + "\n"
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    print("\nLEVEL-SHIFT CHECK — complete months through 2026-10\n")
    print(result.to_string(index=False))
    print("\nQUERY-BASED VERDICTS\n" + verdict_df.to_string(index=False))
    print("\nFRESH VS STORED TOPIC\n" + comparison_df.to_string(index=False))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fetch", action="store_true")
    mode.add_argument("--analyse-only", action="store_true")
    args = parser.parse_args()
    collector = load_collector()
    run = json.loads((OUT / "run.json").read_text()) if args.analyse_only else fetch(collector)
    analyse(collector, run)
    return 0 if run["status"] == "complete" else 2


if __name__ == "__main__":
    sys.exit(main())
