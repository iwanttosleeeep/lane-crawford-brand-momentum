"""Validate caption-free handoffs and recompute the supplied LLM-review audits.

    python -B src/instagram/caption_audit_metrics.py

No models, raw exports or caption strings are loaded. Only the supplied audit
labels, numeric post outputs, generic run configuration and script constants
are read. The only files written are the requested metrics Markdown and README.
"""

from __future__ import annotations

import ast
import csv
import json
import math
import random
import re
from collections import Counter
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[2]
TOPICS = ROOT / "data/instagram/caption_topics"
NEWS = ROOT / "data/instagram/caption_news"
METRICS = ROOT / "data/instagram/caption_audit_metrics.md"
ACCEPT_ACCURACY = 0.80
ACCEPT_PRECISION = 0.75
WILSON_CONFIDENCE = 0.95
FIRST_AUDIT_SEED = 6207  # supplied history; not an estimated audit result
MAX_CELL_LENGTH = 60
COARSE = {"launch": "news", "collab": "news", "event": "news",
          "seasonal": "seasonal_promo", "sale": "seasonal_promo",
          "story": "brand", "product": "brand", "casual": "brand"}


def constants(filename: str) -> dict:
    """Read only literal settings; never execute the provided classifiers."""
    tree = ast.parse((ROOT / "src/instagram" / filename).read_text())
    result = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if not isinstance(target, ast.Name):
                continue
            if target.id in {"LABELS", "TEMPLATE", "MODEL", "SYSTEM", "QUESTION"}:
                result[target.id] = ast.literal_eval(node.value)
            elif target.id == "KEYWORDS":
                result[target.id] = ast.literal_eval(node.value.args[0])
    return result


def read_csv(path: Path, fields: list[str]) -> tuple[list[dict], dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != fields or len(set(reader.fieldnames)) != len(fields):
            raise ValueError(f"Undocumented/missing/duplicate CSV columns: {path.name}")
        rows = list(reader)
    maximum = 0
    for line, row in enumerate(rows, 2):
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"Non-rectangular CSV row: {path.name}:{line}")
        for field, value in row.items():
            maximum = max(maximum, len(value))
            if len(value) > MAX_CELL_LENGTH:
                raise ValueError(f"Cell exceeds limit: {path.name}:{line}, column {field}")
    return rows, {"file": str(path.relative_to(ROOT)), "rows": len(rows),
                  "columns": len(fields), "max_nonexempt_chars": maximum}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def read_json(path: Path, fields: set[str], generic: dict) -> tuple[dict, dict, list[dict]]:
    data = json.loads(path.read_text(), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError(f"Undocumented/missing JSON fields: {path.name}")
    for key, value in generic.items():
        if data[key] != value:
            raise ValueError(f"Generic prompt/label definition differs from provided script: {path.name}:{key}")
    maximum, exemptions = 0, []

    def visit(value, parts=()):
        nonlocal maximum
        if isinstance(value, dict):
            for key, item in value.items():
                visit(item, parts + (key,))
        elif isinstance(value, list):
            raise ValueError(f"Unexpected list in run metadata: {path.name}")
        else:
            size = len(value) if isinstance(value, str) else len(str(value))
            exempt = bool(parts and parts[0] in generic)
            if exempt and size > MAX_CELL_LENGTH:
                exemptions.append({"file": path.name, "field": ".".join(parts), "characters": size})
            if not exempt:
                maximum = max(maximum, size)
                if size > MAX_CELL_LENGTH:
                    raise ValueError(f"Non-prompt/label JSON value exceeds limit: {path.name}:{'.'.join(parts)}")
    visit(data)
    return data, {"file": str(path.relative_to(ROOT)), "rows": "—", "columns": len(fields),
                  "max_nonexempt_chars": maximum}, exemptions


def bit(value: str) -> int:
    if value not in {"0", "1"}:
        raise ValueError("Expected binary audit value")
    return int(value)


def score(value: str) -> float:
    number = float(value)
    if not math.isfinite(number) or not 0 <= number <= 1:
        raise ValueError("Expected a finite probability in [0,1]")
    return number


def keys_and_months(rows: list[dict]) -> None:
    seen = set()
    for row in rows:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", row["shortCode"]):
            raise ValueError("Invalid post-key format")
        if not re.fullmatch(r"[a-z0-9_.]+", row["handle"]):
            raise ValueError("Invalid account-key format")
        if row["shortCode"] in seen:
            raise ValueError("Duplicate post key")
        seen.add(row["shortCode"])
        if "month" in row and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", row["month"]):
            raise ValueError("Invalid month key")


def privacy_and_consistency() -> dict:
    topics_source, news_source = constants("caption_topics.py"), constants("caption_news.py")
    labels = list(topics_source["LABELS"])
    if set(labels) != set(COARSE):
        raise ValueError("Topic labels differ from the documented coarse map")
    schemas = {
        "topics": (TOPICS / "post_caption_topics.csv",
                   ["handle", "shortCode", "month", "has_caption", "caption_chars_clean"]
                   + [f"cap_{label}" for label in labels] + ["top_label", "top_score"]),
        "topic_audit": (TOPICS / "audit_llm_review.csv",
                        ["shortCode", "handle", "predicted", "llm_label", "coarse_pred", "coarse_llm", "human_label"]),
        "news": (NEWS / "post_caption_news.csv",
                 ["handle", "shortCode", "month", "has_caption", "llm_p_new", "llm_new", "kw_new"]),
        "news_audit": (NEWS / "audit_news_reviewed.csv",
                       ["n", "shortCode", "handle", "llm_new", "kw_new", "reviewer_claude",
                        "reviewer_chatgpt", "claude_uncertain", "reviewers_agree", "consensus_new"]),
    }
    data, checks = {}, []
    for name, (path, fields) in schemas.items():
        data[name], check = read_csv(path, fields)
        keys_and_months(data[name])
        checks.append(check)
    topic_meta, check, exempt1 = read_json(
        TOPICS / "caption_topics_run.json",
        {"model", "hypothesis_template", "labels", "multi_label", "dry_run", "audit_seed",
         "model_commit", "transformers", "torch", "posts", "with_caption", "top_label_counts"},
        {"hypothesis_template": topics_source["TEMPLATE"], "labels": topics_source["LABELS"]})
    checks.append(check)
    news_meta, check, exempt2 = read_json(
        NEWS / "caption_news_run.json",
        {"model", "system", "question", "keyword_rule", "threshold", "dry_run", "model_commit",
         "transformers", "torch", "posts", "with_caption", "llm_new_share", "kw_new_share", "audit_seed"},
        {"system": news_source["SYSTEM"], "question": news_source["QUESTION"],
         "keyword_rule": news_source["KEYWORDS"]})
    checks.append(check)
    for meta, source in [(topic_meta, topics_source), (news_meta, news_source)]:
        if meta["model"] != source["MODEL"] or meta["dry_run"] is not False:
            raise ValueError("Model identity/dry-run metadata mismatch")
        if meta["model_commit"] is not None and not re.fullmatch(r"[0-9a-f]{40}", meta["model_commit"]):
            raise ValueError("Unexpected model revision metadata")
        for name in ["transformers", "torch"]:
            if not isinstance(meta[name], str) or not re.fullmatch(r"[0-9][A-Za-z0-9.+-]*", meta[name]):
                raise ValueError("Unexpected package-version metadata")
    if topic_meta["multi_label"] is not False or news_meta["threshold"] != 0.5:
        raise ValueError("Unexpected topic mode or binary threshold")
    if topic_meta["audit_seed"] != 2026 or news_meta["audit_seed"] != 31:
        raise ValueError("Audit seeds differ from the supplied protocol")
    for row in data["topics"]:
        captioned = bit(row["has_caption"])
        count = int(row["caption_chars_clean"])
        if not 0 <= count <= 1000 or bool(count) != bool(captioned):
            raise ValueError("Invalid caption-length summary")
        values = [row[f"cap_{label}"] for label in labels] + [row["top_score"]]
        if captioned:
            if row["top_label"] not in labels:
                raise ValueError("Invalid topic category")
            for value in values:
                score(value)
        elif row["top_label"] != "no_caption" or any(values):
            raise ValueError("Unexpected no-caption topic values")
    for row in data["news"]:
        if bit(row["has_caption"]):
            probability = score(row["llm_p_new"])
            llm = bit(row["llm_new"])
            bit(row["kw_new"])
            # Decisions preceded six-decimal score rounding in the supplied script.
            if abs(probability - news_meta["threshold"]) > 0.5e-6:
                if llm != int(probability >= news_meta["threshold"]):
                    raise ValueError("LLM threshold/data mismatch")
        elif any(row[field] for field in ["llm_p_new", "llm_new", "kw_new"]):
            raise ValueError("Unexpected no-caption binary values")
    for kind, meta in [("topics", topic_meta), ("news", news_meta)]:
        posts = data[kind]
        if meta["posts"] != len(posts) or meta["with_caption"] != sum(bit(row["has_caption"]) for row in posts):
            raise ValueError("Post count/run metadata mismatch")
    if topic_meta["top_label_counts"] != dict(Counter(row["top_label"] for row in data["topics"])):
        raise ValueError("Topic category-count metadata mismatch")
    captioned_news = [row for row in data["news"] if bit(row["has_caption"])]
    for method in ["llm_new", "kw_new"]:
        share = round(sum(bit(row[method]) for row in captioned_news) / len(captioned_news), 4)
        if news_meta[method + "_share"] != share:
            raise ValueError("Binary share/run metadata mismatch")
    topic_posts = {row["shortCode"]: row for row in data["topics"]}
    news_posts = {row["shortCode"]: row for row in data["news"]}
    if set(topic_posts) != set(news_posts):
        raise ValueError("The supplied output runs cover different posts")
    for code, row in topic_posts.items():
        if any(row[field] != news_posts[code][field] for field in ["handle", "month", "has_caption"]):
            raise ValueError("Post keys/availability differ between runs")
    for row in data["topic_audit"]:
        if row["predicted"] not in labels or row["llm_label"] not in labels:
            raise ValueError("Undocumented topic audit category")
        if row["human_label"] not in labels + [""]:
            raise ValueError("Unexpected reserved human_label content")
        if row["coarse_pred"] != COARSE[row["predicted"]] or row["coarse_llm"] != COARSE[row["llm_label"]]:
            raise ValueError("Stored coarse category differs from the requested mapping")
        original = topic_posts[row["shortCode"]]
        if (row["handle"], row["predicted"]) != (original["handle"], original["top_label"]):
            raise ValueError("Topic audit does not match supplied post predictions")
    for row in data["news_audit"]:
        int(row["n"])
        for field in ["llm_new", "kw_new", "reviewer_claude", "reviewer_chatgpt", "claude_uncertain", "reviewers_agree"]:
            bit(row[field])
        agrees = row["reviewer_claude"] == row["reviewer_chatgpt"]
        if bit(row["reviewers_agree"]) != int(agrees):
            raise ValueError("Stored agreement flag differs from reviewer labels")
        if row["consensus_new"] != (row["reviewer_claude"] if agrees else ""):
            raise ValueError("Consensus must equal the shared label and be blank on disagreements")
        original = news_posts[row["shortCode"]]
        if any(row[field] != original[field] for field in ["handle", "llm_new", "kw_new"]):
            raise ValueError("Binary audit does not match supplied post predictions")
    for kind, audit_name, meta in [("topics", "topic_audit", topic_meta), ("news", "news_audit", news_meta)]:
        eligible = [row for row in data[kind] if bit(row["has_caption"])]
        expected = random.Random(meta["audit_seed"]).sample(eligible, len(data[audit_name]))
        if {row["shortCode"] for row in expected} != {row["shortCode"] for row in data[audit_name]}:
            raise ValueError("Fresh audit sample does not reproduce its recorded seed")
    return {**data, "topic_meta": topic_meta, "news_meta": news_meta, "labels": labels,
            "checks": checks, "exemptions": exempt1 + exempt2}


def divide(numerator: int, denominator: int):
    return numerator / denominator if denominator else None


def label_metrics(predicted: list[str], reference: list[str], labels: list[str]) -> list[dict]:
    result = []
    for label in labels:
        tp = sum(p == r == label for p, r in zip(predicted, reference))
        fp = sum(p == label and r != label for p, r in zip(predicted, reference))
        fn = sum(p != label and r == label for p, r in zip(predicted, reference))
        result.append({"label": label, "reference_n": tp + fn, "predicted_n": tp + fp,
                       "TP": tp, "FP": fp, "FN": fn,
                       "precision": divide(tp, tp + fp), "recall": divide(tp, tp + fn)})
    return result


def wilson(successes: int, trials: int) -> tuple:
    if not trials:
        return None, None
    z = NormalDist().inv_cdf((1 + WILSON_CONFIDENCE) / 2)
    p = successes / trials
    denominator = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denominator
    radius = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / denominator
    return center - radius, center + radius


def compute(data: dict) -> dict:
    topic_audit, news_audit = data["topic_audit"], data["news_audit"]
    predicted = [row["predicted"] for row in topic_audit]
    reference = [row["llm_label"] for row in topic_audit]
    coarse_pred, coarse_ref = [COARSE[x] for x in predicted], [COARSE[x] for x in reference]
    agreed = [row for row in news_audit if row["reviewer_claude"] == row["reviewer_chatgpt"]]
    disagreed = [row for row in news_audit if row["reviewer_claude"] != row["reviewer_chatgpt"]]
    uncertain = [row for row in news_audit if bit(row["claude_uncertain"])]
    all_disagreements_uncertain = all(bit(row["claude_uncertain"]) for row in disagreed)
    if not all_disagreements_uncertain:
        raise ValueError("The supplied uncertainty statement is not supported by the audit")
    n = len(news_audit)
    observed = divide(len(agreed), n)
    expected = sum(sum(row["reviewer_claude"] == str(label) for row in news_audit)
                   * sum(row["reviewer_chatgpt"] == str(label) for row in news_audit)
                   for label in [0, 1]) / n ** 2
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    methods = []
    for method in ["llm_new", "kw_new"]:
        tp = sum(bit(row[method]) == bit(row["consensus_new"]) == 1 for row in agreed)
        fp = sum(bit(row[method]) == 1 and bit(row["consensus_new"]) == 0 for row in agreed)
        fn = sum(bit(row[method]) == 0 and bit(row["consensus_new"]) == 1 for row in agreed)
        tn = len(agreed) - tp - fp - fn
        accuracy, precision, recall = divide(tp + tn, len(agreed)), divide(tp, tp + fp), divide(tp, tp + fn)
        low, high = wilson(tp, tp + fp)
        passed = (accuracy is not None and precision is not None
                  and accuracy >= ACCEPT_ACCURACY and precision >= ACCEPT_PRECISION)
        methods.append({"method": method, "n": len(agreed), "TP": tp, "FP": fp, "FN": fn, "TN": tn,
                        "predicted_positive_n": tp + fp, "reference_positive_n": tp + fn,
                        "accuracy": accuracy, "precision": precision, "recall": recall,
                        "precision_ci_low": low, "precision_ci_high": high, "meets_rule": passed})
    return {
        "topic_n": len(topic_audit), "fine_correct": sum(p == r for p, r in zip(predicted, reference)),
        "coarse_correct": sum(p == r for p, r in zip(coarse_pred, coarse_ref)),
        "fine": label_metrics(predicted, reference, data["labels"]),
        "coarse": label_metrics(coarse_pred, coarse_ref, ["news", "seasonal_promo", "brand"]),
        "review_n": n, "agree_n": len(agreed), "disagree_n": len(disagreed),
        "review_agreement": observed, "kappa": kappa, "uncertain_n": len(uncertain),
        "uncertain_agreed_n": sum(bit(row["claude_uncertain"]) for row in agreed),
        "all_disagreements_uncertain": all_disagreements_uncertain, "methods": methods,
    }


def percent(value):
    return "undefined" if value is None else f"{value:.2%}"


def table(rows: list[dict], columns: list[str]) -> str:
    def cell(row, key):
        value = row[key]
        if value is None:
            return "undefined"
        if key in {"accuracy", "precision", "recall", "precision_ci_low", "precision_ci_high"}:
            return percent(value)
        if isinstance(value, float):
            return f"{value:.6f}"
        return str(value)
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    lines.extend("| " + " | ".join(cell(row, column) for column in columns) + " |" for row in rows)
    return "\n".join(lines)


def render(data: dict, results: dict) -> tuple[str, str]:
    n = results["topic_n"]
    fine_rate, coarse_rate = results["fine_correct"] / n, results["coarse_correct"] / n
    topic_meta, news_meta = data["topic_meta"], data["news_meta"]
    passing = [row["method"] for row in results["methods"] if row["meets_rule"]]
    keyword = next(row for row in results["methods"] if row["method"] == "kw_new")
    if not keyword["meets_rule"]:
        raise ValueError("The requested keyword selection is not supported by the supplied audit")
    method_columns = ["method", "n", "TP", "FP", "FN", "TN", "accuracy", "precision", "recall",
                      "predicted_positive_n", "precision_ci_low", "precision_ci_high", "meets_rule"]
    per_label_columns = ["label", "reference_n", "predicted_n", "TP", "FP", "FN", "precision", "recall"]
    metrics = f'''# Caption audit metrics

Generated by `python -B src/instagram/caption_audit_metrics.py` from the supplied
committed audit files. All counts, rates, kappa and intervals below are computed;
no model inference or raw exports are required. Reference labels are LLM reviews,
not human annotations or established ground truth.

## Privacy/schema gate — PASS

Only the documented columns/metadata fields are allowed. CSV cells and
non-prompt/label JSON values are limited to {MAX_CELL_LENGTH} characters.
Identifier, label, binary and probability types are also checked. JSON long-value
exceptions are generic prompt/label definitions matched exactly to the supplied
script constants; `keyword_rule` is the binary label-rule definition. The question
retains the literal `{{text}}` placeholder, not a post caption.

{table(data['checks'], ['file', 'rows', 'columns', 'max_nonexempt_chars'])}

Permitted generic JSON values exceeding the character limit:

{table(data['exemptions'], ['file', 'field', 'characters'])}

No raw Apify JSON, caption-text fields or undocumented free-text columns are part
of this handoff. Empty template fields do not constitute human reference labels.

## Attempt 1 — zero-shot topics

Model: `{topic_meta['model']}`; fresh audit seed {topic_meta['audit_seed']}.
Fine agreement: **{results['fine_correct']}/{n} = {percent(fine_rate)}**.
Coarse agreement: **{results['coarse_correct']}/{n} = {percent(coarse_rate)}**.

Coarse mapping: news = launch/collab/event; seasonal_promo = seasonal/sale;
brand = story/product/casual. Stored coarse columns are verified against this
mapping; agreement is recomputed from `predicted` and `llm_label`.

### Fine-label precision and recall

{table(results['fine'], per_label_columns)}

### Coarse-label precision and recall

{table(results['coarse'], per_label_columns)}

Precision = TP/(TP+FP); recall = TP/(TP+FN). Zero-denominator values are undefined,
not fabricated zeros. This topic attempt is not used for the index signal.

## Attempt 2 — binary announcement audit

Fresh audit seed: {news_meta['audit_seed']}. Reviewer agreement:
**{results['agree_n']}/{results['review_n']} = {percent(results['review_agreement'])}**;
**Cohen's kappa = {results['kappa']:.6f}**. Kappa uses both reviewers' marginal
binary-label frequencies. Reviewer disagreements: **{results['disagree_n']}**.

Claude marked **{results['uncertain_n']}** posts uncertain; these include every
reviewer disagreement (verified). **{results['uncertain_agreed_n']}** uncertain
posts still have reviewer agreement and remain in the consensus evaluation.
`consensus_new` is verified against the shared label; disagreements are excluded.
Evaluation denominator: **{results['agree_n']} posts**, not the whole audit.

LLM: `{news_meta['model']}`, threshold **{news_meta['threshold']}**. Both predictors
are evaluated as supplied; the LLM decisions are not regenerated from rounded scores.

{table(results['methods'], method_columns)}

Wilson {percent(WILSON_CONFIDENCE)} intervals apply to precision: successes = TP,
trials = predicted-positive count (TP+FP), not the total evaluation sample.
The normal quantile is calculated with `statistics.NormalDist`.

Pre-set acceptance rule: **accuracy >= {ACCEPT_ACCURACY:.2f} AND precision >= {ACCEPT_PRECISION:.2f}**.
Methods meeting the rule: **{', '.join(passing)}**. The rule uses point estimates,
not a minimum confidence-interval bound. Selection follows comparison of the
pre-defined LLM and keyword methods; this is not independent validation after selection.
'''
    readme = f'''# Caption announcement signal

## Purpose

Provide a secondary brand-activity signal for the Brand Momentum Index: the share
of a brand's captioned posts announcing something new. Use `kw_new` among
`has_caption=1` posts; preserve missing/empty-caption cases separately. This is
an announcement proxy, not verified product launches, sales or consumer demand.

## History and method selection

1. **Attempt 1: zero-shot topics.** `{topic_meta['model']}`. The initial audit
   used seed {FIRST_AUDIT_SEED} and led to adding the `casual` label. The model
   was rerun with the resulting {len(data['labels'])} topics and audited on a
   fresh sample with seed {topic_meta['audit_seed']}. On that sample, fine
   agreement was {results['fine_correct']}/{n} ({percent(fine_rate)}) and coarse
   agreement {results['coarse_correct']}/{n} ({percent(coarse_rate)}). Agreement
   was low, so the topic outputs are retained as history and are **not used**.
2. **Attempt 2: binary question.** Does a post announce something new?
   `{news_meta['model']}` supplies deterministic Yes-vs-No next-token probability
   and `llm_new` at threshold {news_meta['threshold']}; the pre-defined keyword
   rule supplies `kw_new`. A fresh sample used seed {news_meta['audit_seed']}.
   Both methods were compared against the pre-set accuracy/precision rule before
   choosing the keyword rule; no keywords or thresholds were tuned in this PR.

The references are **independent LLM reviews (Claude and ChatGPT), not human
labels**. They agreed on {results['agree_n']}/{results['review_n']} posts
({percent(results['review_agreement'])}; kappa {results['kappa']:.6f}). Claude's
{results['uncertain_n']} uncertain posts include all {results['disagree_n']}
reviewer disagreements. Accuracy/precision/recall use only the {results['agree_n']}
posts where reviewers agree, including {results['uncertain_agreed_n']} flagged
uncertain posts with matching labels. The references can still share LLM biases.

Pre-set acceptance: **accuracy >= {ACCEPT_ACCURACY:.2f}, precision >= {ACCEPT_PRECISION:.2f}**.
Qualifying method(s): **{', '.join(passing)}**.

{table(results['methods'], ['method', 'accuracy', 'precision', 'recall', 'predicted_positive_n', 'precision_ci_low', 'precision_ci_high', 'meets_rule'])}

The audit is small: n={results['review_n']}, with a consensus evaluation n={results['agree_n']}.
Keyword precision is {keyword['TP']}/{keyword['predicted_positive_n']} = {percent(keyword['precision'])};
Wilson {percent(WILSON_CONFIDENCE)} interval **{percent(keyword['precision_ci_low'])} to
{percent(keyword['precision_ci_high'])}**, based on only {keyword['predicted_positive_n']}
predicted positives. The lower bound is below the acceptance threshold. Passing
the point-estimate rule does not establish reliable precision on new data, and
the selection audit is not an untouched final validation set.

Therefore announcement share is **only a secondary index component**. The Brand
Momentum Index must be validated **with and without** it, reporting both versions.
This caption handoff does not claim that index-level validation has already run.
Full recomputed per-label and binary audit metrics: [caption_audit_metrics.md](../caption_audit_metrics.md).

## Privacy

During the supplied processing runs, captions were cleaned in memory and never
written to output files; raw Apify exports were deleted after processing. They
are not included in this repository handoff. Only post keys, month keys, scores,
counts and discrete audit labels/flags are supplied. The run JSON contains generic
prompts/label definitions, including a literal `{{text}}` placeholder, not captions.

The metrics script enforces documented schemas and the {MAX_CELL_LENGTH}-character
cell limit, except for generic run-JSON prompt/label definitions verified against
the provided scripts. `system`, `question` and `keyword_rule` are the only
over-length values in this handoff. The keyword regex is a label definition.

The original scripts are preserved as provided. Their `--audit` mode prints
cleaned excerpts to the screen; these excerpts must not be saved in logs or
committed. Audit CSV templates contain keys/decisions only. The supplied
unreviewed templates are not part of this PR.

## Recorded models and environments

| Attempt | Model | Transformers | Torch | Recorded model revision |
| --- | --- | --- | --- | --- |
| Topics | {topic_meta['model']} | {topic_meta['transformers']} | {topic_meta['torch']} | {topic_meta['model_commit'] or 'not recorded'} |
| Binary | {news_meta['model']} | {news_meta['transformers']} | {news_meta['torch']} | {news_meta['model_commit'] or 'not recorded'} |

Topic classification uses `multi_label=False`; the binary LLM uses a Yes/No
softmax on the next-token logits, not generated prose. The topic model revision
was not recorded in its supplied metadata; exact checkpoint reproduction cannot
be claimed for that attempt. The commands below use the recorded Transformers
versions; the provided classifier files have not been edited.

## Commands

Recompute privacy checks and all audit metrics without captions, raw exports or models:

```bash
python -B src/instagram/caption_audit_metrics.py
```

Historical GPU processing commands, for documentation (not rerun for this PR).
They require separately authorised source exports; those deleted files are not
needed to reproduce the audit metrics. Use separate environments for the two
recorded Transformers versions and the recorded Torch/CUDA runtime above.

```bash
python -m pip install transformers=={topic_meta['transformers']} sentencepiece
python src/instagram/caption_topics.py \\
  --exports trudon.json part1.json part2.json new_brands.json \\
  --out-dir data/instagram/caption_topics \\
  --model {topic_meta['model']} --device 0 \\
  --audit {n} --audit-seed {topic_meta['audit_seed']}

python -m pip install transformers=={news_meta['transformers']} accelerate
python src/instagram/caption_news.py \\
  --exports trudon.json part1.json part2.json new_brands.json \\
  --out-dir data/instagram/caption_news \\
  --model {news_meta['model']} \\
  --audit {results['review_n']} --audit-seed {news_meta['audit_seed']}
```

`caption_news.py` imports `load()` from `caption_topics.py`; both remain in
`src/instagram/`. The reviewed audit CSVs are supplied review artifacts; the
classifiers do not generate the independent Claude/ChatGPT review columns.
'''
    return metrics, readme


def main() -> None:
    data = privacy_and_consistency()
    results = compute(data)
    metrics, readme = render(data, results)
    METRICS.write_text(metrics, encoding="utf-8")
    (NEWS / "README.md").write_text(readme, encoding="utf-8")
    print(metrics)
    print(f"\nSaved {METRICS.relative_to(ROOT)} and {(NEWS / 'README.md').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
