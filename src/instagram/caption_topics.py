"""Zero-shot topic labels for official-account Instagram captions.

Run on Colab (GPU recommended) against the raw Apify exports, before they are deleted:
  pip install -q transformers==4.57.1 sentencepiece
  python caption_topics.py --exports trudon.json part1.json part2.json new_brands.json \
      --out-dir caption_topics --device 0

Privacy: captions are cleaned in memory (URLs, @mentions, e-mails and phone numbers
removed) and never written to disk. Outputs hold only post keys, label scores and counts.

--audit N prints N random cleaned captions with their predicted label to the screen
(not to disk) and writes audit_template.csv (keys + predicted label + empty human_label)
for a manual accuracy check.
"""
import argparse
import csv
import json
import random
import re
from collections import Counter
from pathlib import Path

LABELS = {
    "launch": "a new product launch or new collection",
    "collab": "a collaboration with another brand, artist or celebrity",
    "seasonal": "a holiday, gift or seasonal campaign",
    "sale": "a sale, discount or special offer",
    "event": "an event, pop-up or store opening",
    "story": "brand heritage, craft or behind the scenes",
    "product": "showcasing an existing product and how to use it",
    "casual": "a casual, humorous or community engagement post",
}
TEMPLATE = "This Instagram post is about {}."
MODEL = "MoritzLaurer/deberta-v3-base-zeroshot-v2.0"

URL = re.compile(r"https?://\S+|www\.\S+")
MENTION = re.compile(r"@[\w.]+")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def clean(text):
    text = EMAIL.sub(" ", text or "")
    text = URL.sub(" ", text)
    text = MENTION.sub(" ", text)
    text = PHONE.sub(" ", text)
    text = text.replace("#", " ")
    return re.sub(r"\s+", " ", text).strip()[:1000]


def handle_of(it):
    u = it.get("inputUrl") or ""
    if u and "/p/" not in u:
        return u.rstrip("/").split("/")[-1].lower()
    return (it.get("ownerUsername") or "").lower()


def load(paths):
    posts, seen = [], set()
    for p in paths:
        for it in json.load(open(p, encoding="utf-8")):
            if it.get("error") or not it.get("timestamp") or not it.get("shortCode"):
                continue
            if it["shortCode"] in seen:
                continue
            seen.add(it["shortCode"])
            posts.append({"handle": handle_of(it), "shortCode": it["shortCode"],
                          "month": it["timestamp"][:7], "text": clean(it.get("caption"))})
    return posts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exports", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--device", default="-1", help="-1 = CPU, 0 = first GPU")
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--audit", type=int, default=0)
    ap.add_argument("--audit-seed", type=int, default=6207)
    ap.add_argument("--dry-run", action="store_true", help="skip the model; random scores (I/O test only)")
    a = ap.parse_args()

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    posts = load(a.exports)
    with_text = [p for p in posts if p["text"]]
    print(f"posts: {len(posts)}; with caption text after cleaning: {len(with_text)}")

    keys, hyps = list(LABELS), list(LABELS.values())
    meta = {"model": a.model, "hypothesis_template": TEMPLATE, "labels": LABELS,
            "multi_label": False, "dry_run": a.dry_run, "audit_seed": a.audit_seed}
    if a.dry_run:
        rng = random.Random(0)
        results = [[rng.random() for _ in keys] for _ in with_text]
    else:
        import torch
        import transformers
        from transformers import pipeline
        clf = pipeline("zero-shot-classification", model=a.model, device=int(a.device))
        meta |= {"model_commit": getattr(clf.model.config, "_commit_hash", None),
                 "transformers": transformers.__version__, "torch": torch.__version__}
        results = []
        texts = [p["text"] for p in with_text]
        for i in range(0, len(texts), a.batch):
            batch = clf(texts[i:i + a.batch], candidate_labels=hyps,
                        hypothesis_template=TEMPLATE, multi_label=False)
            for r in batch if isinstance(batch, list) else [batch]:
                score = dict(zip(r["labels"], r["scores"]))
                results.append([score[h] for h in hyps])
            if (i // a.batch) % 50 == 0:
                print(f"  {min(i + a.batch, len(texts))}/{len(texts)}", flush=True)

    rows = []
    by_code = {p["shortCode"]: s for p, s in zip(with_text, results)}
    for p in posts:
        s = by_code.get(p["shortCode"])
        row = {"handle": p["handle"], "shortCode": p["shortCode"], "month": p["month"],
               "has_caption": int(s is not None), "caption_chars_clean": len(p["text"])}
        for k, v in zip(keys, s or [None] * len(keys)):
            row[f"cap_{k}"] = "" if v is None else round(v, 6)
        if s:
            j = max(range(len(keys)), key=lambda i: s[i])
            row |= {"top_label": keys[j], "top_score": round(s[j], 6)}
        else:
            row |= {"top_label": "no_caption", "top_score": ""}
        rows.append(row)

    fields = list(rows[0])
    with open(out / "post_caption_topics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    meta |= {"posts": len(rows), "with_caption": len(with_text),
             "top_label_counts": dict(Counter(r["top_label"] for r in rows))}
    (out / "caption_topics_run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta["top_label_counts"], indent=2))

    if a.audit:
        sample = random.Random(a.audit_seed).sample(with_text, min(a.audit, len(with_text)))
        audit = []
        for i, p in enumerate(sample, 1):
            lab = next(r["top_label"] for r in rows if r["shortCode"] == p["shortCode"])
            print(f"\n[{i}] {p['handle']} {p['month']}  predicted: {lab}\n{p['text'][:400]}")
            audit.append({"shortCode": p["shortCode"], "handle": p["handle"],
                          "predicted": lab, "human_label": ""})
        with open(out / "audit_template.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(audit[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(audit)
        print(f"\nFill human_label in {out / 'audit_template.csv'} with one of: {', '.join(keys)}")


if __name__ == "__main__":
    main()
