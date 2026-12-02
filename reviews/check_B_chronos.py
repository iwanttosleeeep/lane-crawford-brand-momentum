"""Independent D -> B rerun of the zero-shot Chronos benchmark on the 90 frozen test rows.

Re-implements B's documented recipe (pretrained_ts_report.md) without importing B's script:
context = the brand's own observed monthly Trends values for months <= origin t (incomplete
2026-11 excluded, Nothing's pre-validity months already absent from trends_monthly.csv);
amazon/chronos-t5-small at the pinned revision, horizon 3, num_samples=1, top_k=1;
clip each predicted month to [0, 100]; y_pred = log1p(mean of the 3 months) - log1p(mean t-2..t).
Results go to reviews/D_reviews_B_chronos_checks.json.

    pip install chronos-forecasting==2.3.2
    python reviews/check_B_chronos.py
"""

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import transformers
from scipy.stats import spearmanr

REVISION = "a971ba21945c4f1796b17a91fe69214b5f4ad472"
TR = Path("outputs/trends")


def add(month: str, k: int) -> str:
    y, m = map(int, month.split("-"))
    i = 12 * y + m - 1 + k
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def main():
    from chronos import ChronosPipeline
    import chronos

    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    tm = pd.read_csv(TR / "trends_monthly.csv", dtype={"month": str})
    tm = tm[tm["month"] != "2026-11"]
    test = pd.read_csv(TR / "targets_and_split.csv", dtype={"origin_month": str})
    test = test[test["split"] == "test"].sort_values(["origin_month", "slug"]).reset_index(drop=True)
    series = {s: g.sort_values("month") for s, g in tm.groupby("slug")}
    contexts, past_means, lengths = [], [], []
    for s, o in zip(test["slug"], test["origin_month"]):
        g = series[s][series[s]["month"] <= o]
        contexts.append(torch.tensor(g["trend_value"].to_numpy(float), dtype=torch.float32))
        lengths.append(len(g))
        past_means.append(float(np.mean([g.set_index("month").at[add(o, k), "trend_value"] for k in (-2, -1, 0)])))

    pipe = ChronosPipeline.from_pretrained("amazon/chronos-t5-small", revision=REVISION,
                                           device_map="cpu", dtype=torch.float32)
    out = {}
    for mode in ("batched", "one_by_one"):
        if mode == "batched":
            samples = pipe.predict(contexts, prediction_length=3, num_samples=1, top_k=1, top_p=1.0, temperature=1.0)
            raw = samples[:, 0, :].numpy()
        else:
            raw = np.stack([pipe.predict([c], prediction_length=3, num_samples=1, top_k=1, top_p=1.0,
                                         temperature=1.0)[0, 0].numpy() for c in contexts])
        clipped = np.clip(raw, 0, 100)
        y_pred = np.log1p(clipped.mean(1)) - np.log1p(np.array(past_means))
        df = test[["slug", "origin_month", "target_growth"]].assign(y_pred=y_pred)
        theirs = pd.read_csv(TR / "pretrained_ts_predictions.csv", dtype={"origin_month": str})
        j = df.merge(theirs, on=["slug", "origin_month"], suffixes=("", "_B"))
        out[mode] = {
            "rows": len(j),
            "mae": float(np.mean(np.abs(j.y_pred - j.target_growth))),
            "mae_B": float(np.mean(np.abs(j.y_pred_B - j.target_growth))),
            "spearman": {o: float(spearmanr(g.target_growth, g.y_pred).statistic) for o, g in j.groupby("origin_month")},
            "max_abs_diff_vs_B": float((j.y_pred - j.y_pred_B).abs().max()),
            "rows_within_1e-4_of_B": int(((j.y_pred - j.y_pred_B).abs() < 1e-4).sum()),
            "raw_range": [float(raw.min()), float(raw.max())],
        }
    out.update(context_length_range=[min(lengths), max(lengths)], revision=REVISION,
               versions={"python": sys.version.split()[0], "torch": torch.__version__,
                         "transformers": transformers.__version__,
                         "chronos-forecasting": getattr(chronos, "__version__", "2.3.2")})
    Path("reviews/D_reviews_B_chronos_checks.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
