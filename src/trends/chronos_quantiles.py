#!/usr/bin/env python3
"""Chronos sample-path prediction intervals; existing benchmark files are read-only.

    python -B src/trends/chronos_quantiles.py

Reuse B's pinned model, environment, context builder and path conversion.
Sampling uses the pinned checkpoint's stochastic defaults instead of greedy
top_k=1. All new results are written to outputs/trends/chronos_quantiles/.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import random
import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/trends/chronos_quantiles"
BASELINE_SOURCE = ROOT / "src/trends/pretrained_ts_baseline.py"
NUM_SAMPLES = 100
SEED = 2026
BATCH_SIZE = 5
FORECAST_ORIGINS = ("2026-08", "2026-09", "2026-10")
QUANTILES = (0.1, 0.5, 0.9)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reported_environment() -> dict[str, str]:
    """Read B's reported package pins without importing torch or running B."""
    doc = ast.get_docstring(ast.parse(BASELINE_SOURCE.read_text()))
    pattern = (r"Python ([\w.+-]+), torch ([\w.+-]+),\s*"
               r"transformers ([\w.+-]+), chronos-forecasting ([\w.+-]+)")
    match = re.search(pattern, doc or "")
    if not match:
        raise RuntimeError("Cannot read the recorded environment from B's source")
    return dict(zip(["python", "torch", "transformers", "chronos-forecasting"], match.groups()))


def check_environment() -> dict[str, str]:
    expected = reported_environment()
    actual = {"python": platform.python_version()}
    for name in ["torch", "transformers", "chronos-forecasting"]:
        try:
            actual[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual[name] = "not installed"
    if actual != expected:
        raise RuntimeError(f"Use B's exact recorded environment. Expected {expected}; got {actual}")
    return actual


def path_growth(raw_paths: np.ndarray, denominator: list[float], convert) -> np.ndarray:
    """Convert each complete path with B's clip -> mean -> log1p rule."""
    raw_paths = np.asarray(raw_paths)
    if raw_paths.ndim != 2 or raw_paths.shape[1] != 3 or not np.isfinite(raw_paths).all():
        raise ValueError("Expected finite sample paths with three future monthly values")
    if len(denominator) != 3 or not np.isfinite(denominator).all():
        raise ValueError("Need three actual past observations for the denominator")
    return np.asarray([convert(path, denominator)[0] for path in raw_paths], dtype=float)


def growth_quantiles(growth: np.ndarray) -> dict[str, float]:
    if np.asarray(growth).ndim != 1 or not np.isfinite(growth).all():
        raise ValueError("Expected finite one-dimensional growth samples")
    low, median, high = np.quantile(growth, QUANTILES, method="linear")
    return {"q10": float(low), "q50": float(median), "q90": float(high),
            "interval_width": float(high - low)}


def calibrate(test: pd.DataFrame) -> pd.DataFrame:
    """Inclusive central-80% coverage and width/error rank association."""
    if not np.isfinite(test[["y_true", "q10", "q50", "q90", "interval_width"]]).all().all():
        raise ValueError("Calibration requires finite targets and quantiles")
    groups = [("all_test", test)] + [(month, g) for month, g in test.groupby("origin_month")]
    rows = []
    for scope, group in groups:
        covered = (group.y_true >= group.q10) & (group.y_true <= group.q90)
        errors = (group.y_true - group.q50).abs()
        if group.interval_width.nunique() < 2 or errors.nunique() < 2:
            rho = np.nan
        else:
            rho = float(spearmanr(group.interval_width, errors).statistic)
        rows.append({"scope": scope, "n_test": len(group), "nominal_coverage": 0.8,
                     "covered_rows": int(covered.sum()), "empirical_coverage": float(covered.mean()),
                     "width_abs_error_spearman": rho,
                     "mean_interval_width": float(group.interval_width.mean()),
                     "q50_mae": float(errors.mean())})
    return pd.DataFrame(rows)


def original_file_hashes() -> dict[str, str]:
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    result = {}
    for name in paths:
        if not name or name == "src/trends/chronos_quantiles.py" or name.startswith("outputs/trends/chronos_quantiles/"):
            continue
        path = ROOT / name
        if path.is_file():
            result[name] = sha256(path)
    return result


def markdown(frame: pd.DataFrame, columns: list[str]) -> str:
    def fmt(value):
        if pd.isna(value):
            return "undefined"
        if isinstance(value, (float, np.floating)):
            return f"{value:.6f}"
        return str(value)
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    lines.extend("| " + " | ".join(fmt(row[col]) for col in columns) + " |"
                 for _, row in frame.iterrows())
    return "\n".join(lines)


def main() -> None:
    environment = check_environment()
    import torch
    from chronos import ChronosPipeline
    import pretrained_ts_baseline as baseline

    assert NUM_SAMPLES == 100 and SEED == 2026
    assert baseline.PREDICTION_LENGTH == 3
    before = original_file_hashes()
    series, test, input_meta = baseline.load_inputs()
    forecast = pd.DataFrame([{"slug": slug, "origin_month": month, "y_true": np.nan,
                              "split": "forecast"}
                             for month in FORECAST_ORIGINS for slug in sorted(test.slug.unique())])
    test = test.copy()
    test["split"] = "test"
    rows = pd.concat([test[["slug", "origin_month", "y_true", "split"]], forecast], ignore_index=True)
    rows = rows.sort_values(["origin_month", "slug"]).reset_index(drop=True)
    assert len(rows) == 180 and not rows.duplicated(["slug", "origin_month"]).any()
    contexts, info = baseline.build_contexts(series, rows)
    for record in info:
        assert record["context_last"] <= record["origin_month"]
        assert record["context_len"] <= baseline.CONTEXT_LENGTH
    torch.set_num_threads(1)
    print(f"Loading {baseline.CHECKPOINT}@{baseline.CHECKPOINT_REVISION}", flush=True)
    pipeline = ChronosPipeline.from_pretrained(
        baseline.CHECKPOINT, revision=baseline.CHECKPOINT_REVISION,
        device_map=baseline.DEVICE, torch_dtype=baseline.TORCH_DTYPE,
    )
    cfg = pipeline.model.config
    assert cfg.context_length == baseline.CONTEXT_LENGTH
    assert cfg.prediction_length >= baseline.PREDICTION_LENGTH
    top_k, top_p, temperature = int(cfg.top_k), float(cfg.top_p), float(cfg.temperature)
    if top_k <= 1:
        raise RuntimeError("Pinned checkpoint must provide non-greedy sampling defaults")
    assert top_k == 50 and top_p == baseline.TOP_P == 1.0
    assert temperature == baseline.TEMPERATURE == 1.0

    # Reset after loading weights; one deterministic stream in fixed batch/order.
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    raw_batches = []
    start = time.monotonic()
    for first in range(0, len(rows), BATCH_SIZE):
        batch = contexts[first:first + BATCH_SIZE]
        with torch.inference_mode():
            samples = pipeline.predict(
                batch, prediction_length=baseline.PREDICTION_LENGTH,
                num_samples=NUM_SAMPLES, temperature=temperature, top_k=top_k, top_p=top_p,
            )
        raw = samples.detach().cpu().numpy()
        assert raw.shape == (len(batch), NUM_SAMPLES, baseline.PREDICTION_LENGTH)
        assert np.isfinite(raw).all()
        raw_batches.append(raw)
        print(f"Sampled {min(first + BATCH_SIZE, len(rows))}/{len(rows)} brand-origins "
              f"({time.monotonic() - start:.1f}s)", flush=True)
    raw = np.concatenate(raw_batches, axis=0)
    clipped = np.clip(raw, baseline.CLIP_LOW, baseline.CLIP_HIGH)
    growth = np.stack([path_growth(raw[i], record["denom"], baseline.convert)
                       for i, record in enumerate(info)])
    assert growth.shape == (180, 100)
    records = []
    for i, record in enumerate(info):
        records.append({"slug": record["slug"], "origin_month": record["origin_month"],
                        "split": rows.loc[i, "split"], "y_true": rows.loc[i, "y_true"],
                        **growth_quantiles(growth[i]), "num_samples": NUM_SAMPLES,
                        "past_three_month_mean": float(np.mean(record["denom"])),
                        "context_first": record["context_first"], "context_last": record["context_last"],
                        "context_len": record["context_len"]})
    predictions = pd.DataFrame(records)
    test_results = predictions[predictions.split == "test"].copy()
    assert len(test_results) == baseline.EXPECTED_TEST_ROWS
    assert set(zip(test_results.slug, test_results.origin_month)) == set(zip(test.slug, test.origin_month))
    test_results["covered_q10_q90"] = ((test_results.y_true >= test_results.q10) &
                                      (test_results.y_true <= test_results.q90))
    test_results["absolute_error_q50"] = (test_results.y_true - test_results.q50).abs()
    calibration = calibrate(test_results)
    october = predictions[predictions.origin_month == "2026-10"].sort_values("q50", ascending=False)
    assert len(october) == 30
    assert before == original_file_hashes(), "An existing file was modified during inference"
    OUT.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(OUT / "growth_quantiles.csv", index=False, float_format="%.10f")
    test_results.to_csv(OUT / "test_calibration_details.csv", index=False, float_format="%.10f")
    calibration.to_csv(OUT / "calibration.csv", index=False, float_format="%.10f")
    october.to_csv(OUT / "forecast_2026-10.csv", index=False, float_format="%.10f")
    np.savez_compressed(OUT / "sample_paths.npz", raw_gt=raw, clipped_gt=clipped, growth=growth,
                        slugs=rows.slug.to_numpy(dtype=str), origins=rows.origin_month.to_numpy(dtype=str),
                        past_means=np.asarray([np.mean(record["denom"]) for record in info]))
    freeze = subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
    (OUT / "requirements_runtime.txt").write_text(freeze)
    metadata = {
        "model": baseline.CHECKPOINT, "revision": baseline.CHECKPOINT_REVISION,
        "reported_environment": environment, "python": platform.python_version(),
        "platform": platform.platform(), "numpy": np.__version__, "pandas": pd.__version__,
        "device": baseline.DEVICE, "dtype": str(baseline.TORCH_DTYPE), "torch_num_threads": 1,
        "context_length_limit": baseline.CONTEXT_LENGTH, "prediction_length": baseline.PREDICTION_LENGTH,
        "num_samples": NUM_SAMPLES, "seed": SEED, "seed_set_after_model_load": True,
        "batch_size": BATCH_SIZE, "ordering": "origin_month then slug, ascending",
        "sampling": {"temperature": temperature, "top_k": top_k, "top_p": top_p,
                     "source": "pinned checkpoint chronos_config defaults"},
        "b_point_decoding": {"num_samples": baseline.NUM_SAMPLES, "seed": baseline.SEED,
                             "temperature": baseline.TEMPERATURE, "top_k": baseline.TOP_K,
                             "top_p": baseline.TOP_P},
        "clipping": [baseline.CLIP_LOW, baseline.CLIP_HIGH], "quantiles": QUANTILES,
        "quantile_method": "linear", "n_brand_origins": len(rows), "n_paths": int(growth.size),
        "n_test": len(test_results), "test_origins": baseline.TEST_ORIGINS,
        "forecast_origins": FORECAST_ORIGINS, "input_meta": input_meta,
        "baseline_script_sha256": sha256(BASELINE_SOURCE), "analysis_script_sha256": sha256(Path(__file__)),
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "elapsed_sampling_seconds": time.monotonic() - start,
        "raw_min": float(raw.min()), "raw_max": float(raw.max()),
        "clipped_below_zero": int((raw < baseline.CLIP_LOW).sum()),
        "clipped_above_100": int((raw > baseline.CLIP_HIGH).sum()),
        "original_files_unchanged": True, "protected_file_count": len(before),
        "github_run_url": (f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/"
                           f"{os.environ['GITHUB_RUN_ID']}" if os.getenv("GITHUB_RUN_ID") else None),
    }
    metadata["output_sha256"] = {p.name: sha256(p) for p in sorted(OUT.iterdir()) if p.is_file()
                                  and p.name not in {"metadata.json", "README.md"}}
    (OUT / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    headline = calibration.iloc[0]
    readme = f'''# Chronos sample-path prediction intervals

## Settings

- Model: `{baseline.CHECKPOINT}`, revision `{baseline.CHECKPOINT_REVISION}`.
- Exact environment reported by B: Python {environment['python']},
  `torch=={environment['torch']}`, `transformers=={environment['transformers']}`,
  `chronos-forecasting=={environment['chronos-forecasting']}`; CPU/float32,
  one torch thread. Supporting package versions are in `requirements_runtime.txt`.
- Reuse `pretrained_ts_baseline.load_inputs`, `build_contexts` and `convert`.
  Each context is only that brand's observed months <= origin t, ordered by
  month, truncated to the last {baseline.CONTEXT_LENGTH} values. Incomplete
  months are excluded using B's frozen flags. No future values, other brands'
  series or targets are model inputs.
- 100 sampled paths per brand-origin, horizon t+1..t+3, seed **2026** for
  Python/NumPy/torch, reset after model loading. Fixed origin-then-slug order;
  batches of {BATCH_SIZE}. No fitting, tuning, test-based sample selection or interval adjustment.
- Stochastic decoding uses the pinned checkpoint's defaults: **top_k={top_k},
  top_p={top_p:g}, temperature={temperature:g}**. B used `top_k=1`, one path,
  seed 42 (greedy). **Sampling differs from B's greedy point forecast, so q50
  need not equal B's prediction.**

## Path conversion and quantiles

For each of the 100 paths separately:

```text
clipped_GT[s, h] = clip(raw_GT[s, h], 0, 100), h = 1, 2, 3
growth[s] = log1p(mean(clipped_GT[s, t+1..t+3])) - log1p(mean(actual_GT[t-2..t]))
q10, q50, q90 = empirical quantiles of the 100 growth[s] values
interval_width = q90 - q10
```

Monthly values are clipped **before** the three-month arithmetic mean; `log1p`
is applied to that mean. The denominator is actual past GT and is not clipped.
NumPy's linear quantile interpolation is used. Quantiles are taken after path
conversion, not by averaging monthly quantiles. `sample_paths.npz` preserves
raw/clipped paths, growth samples and row keys for offline verification.

## Test calibration (nominal central 80%)

Exactly 90 frozen test rows: 30 brands x origins May-July 2026. Coverage is the
share of observed `target_growth` inside the inclusive interval [q10, q90].
The rank association is Spearman(interval_width, abs(target_growth - q50)).

{markdown(calibration, ['scope', 'n_test', 'covered_rows', 'nominal_coverage', 'empirical_coverage', 'width_abs_error_spearman', 'q50_mae'])}

Overall empirical coverage is **{headline.empirical_coverage:.2%}**
({int(headline.covered_rows)}/90), versus nominal 80%; width/error Spearman is
**{headline.width_abs_error_spearman:.6f}**. These are empirical model sampling
intervals, not an 80% coverage guarantee. Calibration is measured, not used to
retune the intervals. Google Trends sampling/full-window normalisation and
finite Monte Carlo error remain limitations.

## Forecast origin 2026-10, descending q50

{markdown(october, ['slug', 'q10', 'q50', 'q90', 'interval_width'])}

All 180 brand-origins (90 test and 90 forecast) are in `growth_quantiles.csv`.
The forecast origins are August-October 2026; no future observed target is
assumed for these rows. Calibration details and the October table are also saved
separately. Existing scripts, point predictions, model results and splits are unchanged.

## Run

Use Python {environment['python']} and B's exact pinned packages:

```bash
python -m pip install torch=={environment['torch']} --index-url https://download.pytorch.org/whl/cpu
python -m pip install chronos-forecasting=={environment['chronos-forecasting']} transformers=={environment['transformers']} pandas scipy
python -B src/trends/chronos_quantiles.py
```

Model weights are downloaded at the fixed revision through Hugging Face and
are not committed. Runtime settings, input/code hashes, output hashes and
execution provenance are recorded in `metadata.json`.
'''
    (OUT / "README.md").write_text(readme)
    assert before == original_file_hashes(), "An existing file was modified"
    print("\nChronos interval calibration — 90 frozen test rows", flush=True)
    print(calibration.to_string(index=False), flush=True)
    print("\nForecast origin 2026-10 — descending q50", flush=True)
    print(october[["slug", "q10", "q50", "q90", "interval_width"]].to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
