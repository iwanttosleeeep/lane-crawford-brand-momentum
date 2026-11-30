"""Binary 'announces something new' label for official-account captions.

Second attempt after the 8-way zero-shot topics (caption_topics.py) agreed with an
independent review on only 25/50 posts. Two predictors are produced for every post:
  - llm_p_new: probability of "Yes" from an instruction-tuned LLM (one forward pass,
    P(Yes) vs P(No) on the next token; no sampling, deterministic);
  - kw_new: a transparent keyword rule, as a simple baseline.
The decision threshold for llm_p_new is fixed at 0.5 in advance.

Run on Colab with a T4 GPU, in the folder that holds the raw exports and caption_topics.py:
  pip install -q transformers==4.57.1 accelerate
  python caption_news.py --exports trudon.json part1.json part2.json new_brands.json \
      --out-dir caption_news --audit 60 --audit-seed 31

The audit sample uses a seed not used before, so it is a fresh hold-out. Captions are
cleaned in memory and are never written to disk.
"""
import argparse
import csv
import json
import random
import re
from pathlib import Path

from caption_topics import load  # same loading and cleaning as the first attempt

MODEL = "Qwen/Qwen2.5-3B-Instruct"
SYSTEM = ("You label Instagram posts from official brand accounts. Answer with one word: "
          "Yes or No.")
QUESTION = (
    "Does this post ANNOUNCE something new that was not available or happening before: "
    "a new product, new collection or colourway, a new collaboration, a pre-order, a "
    "new store, or an upcoming event? Answer No if it mainly shows or describes products "
    "that are already available, tells a brand or craft story, gives tips or recipes, "
    "or is a seasonal greeting without a new item.\n\nPost: \"{text}\"\n\nAnswer:")
KEYWORDS = re.compile(
    r"\b(new|introducing|just dropped|now available|available now|pre-?order|launch(es|ing|ed)?|"
    r"coming soon|arrives?|debut(s|ing)?|unveil(s|ing)?|first look|limited edition|"
    r"opening|now open|nouveau|nouvelle)\b", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exports", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--audit", type=int, default=0)
    ap.add_argument("--audit-seed", type=int, default=31)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    posts = load(a.exports)
    texts = [p["text"] for p in posts]
    print(f"posts: {len(posts)}; with text: {sum(bool(t) for t in texts)}")
    meta = {"model": a.model, "system": SYSTEM, "question": QUESTION,
            "keyword_rule": KEYWORDS.pattern, "threshold": 0.5, "dry_run": a.dry_run}

    probs = [None] * len(posts)
    todo = [i for i, t in enumerate(texts) if t]
    if a.dry_run:
        rng = random.Random(0)
        for i in todo:
            probs[i] = rng.random()
    else:
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.model)
        tok.padding_side = "left"
        model = AutoModelForCausalLM.from_pretrained(
            a.model, torch_dtype=torch.float16, device_map="cuda").eval()
        meta |= {"model_commit": getattr(model.config, "_commit_hash", None),
                 "transformers": transformers.__version__, "torch": torch.__version__}
        yes_id = tok.encode("Yes", add_special_tokens=False)[0]
        no_id = tok.encode("No", add_special_tokens=False)[0]
        prompts = [tok.apply_chat_template(
            [{"role": "system", "content": SYSTEM},
             {"role": "user", "content": QUESTION.format(text=texts[i][:800])}],
            tokenize=False, add_generation_prompt=True) for i in todo]
        for s in range(0, len(todo), a.batch):
            enc = tok(prompts[s:s + a.batch], return_tensors="pt", padding=True).to("cuda")
            with torch.inference_mode():
                logits = model(**enc).logits[:, -1, :].float()
            pair = torch.softmax(logits[:, [yes_id, no_id]], dim=-1)[:, 0].tolist()
            for i, p in zip(todo[s:s + a.batch], pair):
                probs[i] = p
            if (s // a.batch) % 50 == 0:
                print(f"  {min(s + a.batch, len(todo))}/{len(todo)}", flush=True)

    rows = []
    for p, t, pr in zip(posts, texts, probs):
        rows.append({"handle": p["handle"], "shortCode": p["shortCode"], "month": p["month"],
                     "has_caption": int(bool(t)),
                     "llm_p_new": "" if pr is None else round(pr, 6),
                     "llm_new": "" if pr is None else int(pr >= 0.5),
                     "kw_new": int(bool(KEYWORDS.search(t))) if t else ""})
    with open(out / "post_caption_news.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with_text = [r for r in rows if r["has_caption"]]
    meta |= {"posts": len(rows), "with_caption": len(with_text),
             "llm_new_share": round(sum(r["llm_new"] for r in with_text) / len(with_text), 4),
             "kw_new_share": round(sum(r["kw_new"] for r in with_text) / len(with_text), 4),
             "audit_seed": a.audit_seed}
    (out / "caption_news_run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps({k: meta[k] for k in ("posts", "llm_new_share", "kw_new_share")}, indent=2))

    if a.audit:
        idx = [i for i, t in enumerate(texts) if t]
        pick = random.Random(a.audit_seed).sample(idx, min(a.audit, len(idx)))
        audit = []
        for n, i in enumerate(pick, 1):
            print(f"\n[{n}] {posts[i]['handle']} {posts[i]['month']}\n{texts[i][:400]}")
            audit.append({"n": n, "shortCode": posts[i]["shortCode"], "handle": posts[i]["handle"],
                          "llm_new": rows[i]["llm_new"], "kw_new": rows[i]["kw_new"],
                          "reference_new": ""})
        with open(out / "audit_news.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(audit[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(audit)
        print("\nPredictions are hidden above on purpose; label reference_new (1 = announces "
              f"something new, 0 = not) in {out / 'audit_news.csv'}.")


if __name__ == "__main__":
    main()
