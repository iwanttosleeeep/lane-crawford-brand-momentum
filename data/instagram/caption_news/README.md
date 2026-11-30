# Caption announcement signal

## Purpose

Provide a secondary brand-activity signal for the Brand Momentum Index: the share
of a brand's captioned posts announcing something new. Use `kw_new` among
`has_caption=1` posts; preserve missing/empty-caption cases separately. This is
an announcement proxy, not verified product launches, sales or consumer demand.

## History and method selection

1. **Attempt 1: zero-shot topics.** `MoritzLaurer/deberta-v3-base-zeroshot-v2.0`. The initial audit
   used seed 6207 and led to adding the `casual` label. The model
   was rerun with the resulting 8 topics and audited on a
   fresh sample with seed 2026. On that sample, fine
   agreement was 25/50 (50.00%) and coarse
   agreement 29/50 (58.00%). Agreement
   was low, so the topic outputs are retained as history and are **not used**.
2. **Attempt 2: binary question.** Does a post announce something new?
   `Qwen/Qwen2.5-3B-Instruct` supplies deterministic Yes-vs-No next-token probability
   and `llm_new` at threshold 0.5; the pre-defined keyword
   rule supplies `kw_new`. A fresh sample used seed 31.
   Both methods were compared against the pre-set accuracy/precision rule before
   choosing the keyword rule; no keywords or thresholds were tuned in this PR.

The references are **independent LLM reviews (Claude and ChatGPT), not human
labels**. They agreed on 55/60 posts
(91.67%; kappa 0.784483). Claude's
10 uncertain posts include all 5
reviewer disagreements. Accuracy/precision/recall use only the 55
posts where reviewers agree, including 5 flagged
uncertain posts with matching labels. The references can still share LLM biases.

Pre-set acceptance: **accuracy >= 0.80, precision >= 0.75**.
Qualifying method(s): **kw_new**.

| method | accuracy | precision | recall | predicted_positive_n | precision_ci_low | precision_ci_high | meets_rule |
| --- | --- | --- | --- | --- | --- | --- | --- |
| llm_new | 83.64% | 70.00% | 53.85% | 10 | 39.68% | 89.22% | False |
| kw_new | 89.09% | 76.92% | 76.92% | 13 | 49.74% | 91.82% | True |

The audit is small: n=60, with a consensus evaluation n=55.
Keyword precision is 10/13 = 76.92%;
Wilson 95.00% interval **49.74% to
91.82%**, based on only 13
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
prompts/label definitions, including a literal `{text}` placeholder, not captions.

The metrics script enforces documented schemas and the 60-character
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
| Topics | MoritzLaurer/deberta-v3-base-zeroshot-v2.0 | 5.22.1 | 2.14.1+cu130 | not recorded |
| Binary | Qwen/Qwen2.5-3B-Instruct | 4.57.1 | 2.14.1+cu130 | aa8e72537993ba99e69dfaafa59ed015b17504d1 |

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
python -m pip install transformers==5.22.1 sentencepiece
python src/instagram/caption_topics.py \
  --exports trudon.json part1.json part2.json new_brands.json \
  --out-dir data/instagram/caption_topics \
  --model MoritzLaurer/deberta-v3-base-zeroshot-v2.0 --device 0 \
  --audit 50 --audit-seed 2026

python -m pip install transformers==4.57.1 accelerate
python src/instagram/caption_news.py \
  --exports trudon.json part1.json part2.json new_brands.json \
  --out-dir data/instagram/caption_news \
  --model Qwen/Qwen2.5-3B-Instruct \
  --audit 60 --audit-seed 31
```

`caption_news.py` imports `load()` from `caption_topics.py`; both remain in
`src/instagram/`. The reviewed audit CSVs are supplied review artifacts; the
classifiers do not generate the independent Claude/ChatGPT review columns.
