"""Run pretrained EasyOCR (English) on the frozen image sample; save per-image numeric OCR features.

Workstream D. Runs on exactly the rows of C's frozen ``sample_manifest.csv``.
Raw OCR regions (text, confidence, box) are cached under ``--cache`` (git-ignored)
so runs can resume and features can be re-derived without re-inference; the
committed feature table holds numeric summaries only, no transcribed text.

Core 30-brand run (from the repository root)::

    python src/images/extract_ocr.py --images-root "<extracted images root>"

A's new-brand rerun::

    python src/images/extract_ocr.py --images-root "<new-brand images root>" \
        --sample outputs/new_brands/images/sample_manifest.csv \
        --brands new_brands.csv --output outputs/new_brands/images

Smoke test (must use a separate output folder)::

    python src/images/extract_ocr.py --images-root "<root>" --limit 40 --output .model-cache/smoke
"""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import sys
import time
import unicodedata
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

LANGUAGES = ["en"]
DETECTOR = "craft_mlt_25k.pth"
RECOGNIZER = "english_g2.pth"
# Fixed before the full run. A region is retained when its recognition confidence is at
# least MIN_CONFIDENCE and its text contains a letter or digit.
MIN_CONFIDENCE = 0.30
# EasyOCR 1.7.2 Reader.readtext defaults, written out so the run is fully specified.
DETECT_SETTINGS = dict(min_size=20, text_threshold=0.7, low_text=0.4, link_threshold=0.4,
                       canvas_size=2560, mag_ratio=1.0, slope_ths=0.1, ycenter_ths=0.5,
                       height_ths=0.5, width_ths=0.5, add_margin=0.1, reformat=False,
                       optimal_num_chars=None, threshold=0.2, bbox_min_score=0.2,
                       bbox_min_size=3, max_candidates=0)
RECOGNIZE_SETTINGS = dict(decoder="greedy", beamWidth=5, batch_size=1, workers=0,
                          allowlist=None, blocklist=None, detail=1, rotation_info=None,
                          paragraph=False, contrast_ths=0.1, adjust_contrast=0.5,
                          filter_ths=0.003, y_ths=0.5, x_ths=1.0, reformat=False,
                          output_format="standard")
FEATURE_COLUMNS = ["ocr_has_text", "ocr_n_regions", "ocr_n_chars", "ocr_has_brand_mention",
                   "ocr_n_regions_all", "ocr_text_area_share"]
CHUNK = 25


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while chunk := stream.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def save_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def normalise(text):
    """Case-fold, drop accents, replace every non-alphanumeric character by a space."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).casefold()
    return " ".join(re.sub(r"[^0-9a-z]+", " ", text).split())


def polygon_area(points):
    x = np.asarray([p[0] for p in points], dtype=float)
    y = np.asarray([p[1] for p in points], dtype=float)
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def derive_features(record, brand_name):
    """Numeric per-image features from cached raw regions (deterministic, no inference)."""
    regions = record["regions"]
    kept = [r for r in regions
            if r["conf"] >= MIN_CONFIDENCE and any(ch.isalnum() for ch in r["text"])]
    joined = normalise(" ".join(r["text"] for r in kept))
    brand = normalise(brand_name)
    area = sum(polygon_area(r["box"]) for r in kept) / float(record["width"] * record["height"])
    return dict(
        ocr_has_text=int(bool(kept)),
        ocr_n_regions=len(kept),
        ocr_n_chars=sum(len(re.sub(r"\s+", "", r["text"])) for r in kept),
        ocr_has_brand_mention=int(bool(brand) and f" {brand} " in f" {joined} "),
        ocr_n_regions_all=len(regions),
        ocr_text_area_share=float(min(area, 1.0)),
    )


# ---------------------------------------------------------------- worker process
_READER = None


def _init_worker(model_dir, threads):
    import torch
    import easyocr
    global _READER
    torch.set_num_threads(threads)
    torch.manual_seed(42)
    _READER = easyocr.Reader(LANGUAGES, gpu=False, model_storage_directory=str(model_dir),
                             user_network_directory=str(model_dir), download_enabled=False,
                             detector=True, recognizer=True, verbose=False)


def ocr_image(reader, path):
    """``reader.readtext`` (detect + recognize) on a PIL-decoded image, without OpenCV path decoding.

    PIL decodes the file to RGB exactly as in C's pipeline (no EXIF rotation); this is the
    same RGB array EasyOCR's file-path branch gives the detector. The recogniser gets
    ``cv2.cvtColor(rgb, RGB2GRAY)``; EasyOCR's file-path branch instead decodes grey directly
    (``cv2.imread(..., IMREAD_GRAYSCALE)``), which can differ by a few grey levels and so
    shift some recognition confidences slightly (quantified by verify_ocr.py). This avoids
    cv2.imread failing on non-ASCII paths.
    """
    import cv2
    from PIL import Image
    with Image.open(path) as image:
        rgb = np.ascontiguousarray(np.asarray(image.convert("RGB")))
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    horizontal, free = reader.detect(rgb, **DETECT_SETTINGS)
    result = reader.recognize(grey, horizontal[0], free[0], **RECOGNIZE_SETTINGS)
    regions = [dict(box=[[float(x), float(y)] for x, y in box], text=str(text), conf=float(conf))
               for box, text, conf in result]
    return dict(width=int(rgb.shape[1]), height=int(rgb.shape[0]), regions=regions)


def _run_chunk(job):
    root, part, ids, files = job
    records = []
    start = time.monotonic()
    for image_id, relative in zip(ids, files):
        record = ocr_image(_READER, Path(root) / relative)
        record["image_id"] = image_id
        records.append(record)
    save_json(Path(part), dict(image_ids=ids, records=records))
    return part, len(records), time.monotonic() - start


# ---------------------------------------------------------------- main process
def prepare_models(model_dir):
    """Load (downloading if absent) the official EasyOCR weights; verify EasyOCR's own MD5s.

    If EasyOCR's urllib download fails (e.g. a TLS-intercepting proxy), fetch the two zips
    listed in easyocr.config with curl, unzip them into <cache>/easyocr and rerun.
    """
    import easyocr
    from easyocr.config import detection_models, recognition_models
    model_dir.mkdir(parents=True, exist_ok=True)
    easyocr.Reader(LANGUAGES, gpu=False, model_storage_directory=str(model_dir),
                   user_network_directory=str(model_dir), download_enabled=True, verbose=False)
    expected = {DETECTOR: detection_models["craft"]["md5sum"],
                RECOGNIZER: recognition_models["gen2"]["english_g2"]["md5sum"]}
    for name, md5 in expected.items():
        if hashlib.md5((model_dir / name).read_bytes()).hexdigest() != md5:
            raise ValueError(f"{name} does not match EasyOCR's published MD5")
    return {name: sha256(model_dir / name) for name in (DETECTOR, RECOGNIZER)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--images-root", type=Path, required=True)
    parser.add_argument("--sample", type=Path, default=Path("outputs/images/sample_manifest.csv"))
    parser.add_argument("--brands", type=Path, default=Path("brands.csv"))
    parser.add_argument("--output", type=Path, default=Path("outputs/images"))
    parser.add_argument("--cache", type=Path, default=Path(".model-cache"))
    parser.add_argument("--workers", type=int, default=4, help="parallel OCR processes")
    parser.add_argument("--threads", type=int, default=4, help="torch CPU threads per process")
    parser.add_argument("--limit", type=int, help="smoke checks only; use a separate output directory")
    args = parser.parse_args()
    if min(args.workers, args.threads) < 1 or (args.limit is not None and args.limit < 1):
        parser.error("workers, threads and limit must be positive")
    if args.limit is not None and args.output.resolve() == args.sample.parent.resolve():
        parser.error("a limited run cannot write official handoff files")

    rows = pd.read_csv(args.sample, dtype=str, keep_default_na=False)
    if rows.empty or rows["image_id"].duplicated().any() or not rows["image_id"].equals(rows["file"]):
        raise ValueError("sample must contain unique image_id == file rows")
    brands = pd.read_csv(args.brands, dtype=str, keep_default_na=False)
    brand_of = dict(zip(brands["slug"], brands["brand_name"]))
    if set(rows["slug"]) - set(brand_of):
        raise ValueError(f"slugs missing from brands file: {sorted(set(rows['slug']) - set(brand_of))}")
    if args.limit:
        rows = rows.head(args.limit)
    root = args.images_root.resolve()
    for relative in rows["file"]:
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"missing or unsafe sample path: {relative}")

    model_dir = args.cache / "easyocr"
    weights = prepare_models(model_dir)
    versions = {name: importlib.metadata.version(name) for name in
                ["easyocr", "torch", "torchvision", "opencv-python-headless", "numpy", "pandas", "pyarrow", "Pillow"]}
    settings = dict(sample_sha256=sha256(args.sample), image_ids=rows["image_id"].tolist(),
                    languages=LANGUAGES, weights_sha256=weights, detect=DETECT_SETTINGS,
                    recognize=RECOGNIZE_SETTINGS, versions=versions)
    fingerprint = hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()
    raw_dir = args.cache / "ocr_raw" / fingerprint
    raw_dir.mkdir(parents=True, exist_ok=True)
    save_json(raw_dir / "settings.json", settings)

    jobs = []
    for start in range(0, len(rows), CHUNK):
        batch = rows.iloc[start:start + CHUNK]
        part = raw_dir / f"{start:06d}.json"
        if part.exists():
            if json.loads(part.read_text(encoding="utf-8"))["image_ids"] != batch["image_id"].tolist():
                raise ValueError(f"checkpoint IDs differ: {part}")
            continue
        jobs.append((str(root), str(part), batch["image_id"].tolist(), batch["file"].tolist()))
    print(f"{len(rows)} images, {len(jobs)} chunks to run, cache {raw_dir}", flush=True)

    started = time.monotonic()
    done = len(rows) - sum(len(job[2]) for job in jobs)
    if jobs:
        with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker,
                                 initargs=(str(model_dir), args.threads)) as pool:
            futures = [pool.submit(_run_chunk, job) for job in jobs]
            for future in as_completed(futures):
                _, count, _ = future.result()  # re-raises any worker failure; completed chunks persist
                done += count
                print(f"ocr: {done}/{len(rows)} images; {time.monotonic() - started:.1f}s", flush=True)
    elapsed = time.monotonic() - started

    records = []
    for start in range(0, len(rows), CHUNK):
        records += json.loads((raw_dir / f"{start:06d}.json").read_text(encoding="utf-8"))["records"]
    if [r["image_id"] for r in records] != rows["image_id"].tolist():
        raise ValueError("cached OCR records do not match the sample order")
    table = pd.DataFrame([derive_features(r, brand_of[slug]) for r, slug in zip(records, rows["slug"])])
    table.insert(0, "image_id", rows["image_id"].to_numpy())
    for col in ["ocr_has_text", "ocr_has_brand_mention"]:
        table[col] = table[col].astype(np.int8)
    for col in ["ocr_n_regions", "ocr_n_chars", "ocr_n_regions_all"]:
        table[col] = table[col].astype(np.int32)
    table["ocr_text_area_share"] = table["ocr_text_area_share"].astype(np.float32)
    if not np.isfinite(table[FEATURE_COLUMNS].to_numpy(dtype=float)).all():
        raise ValueError("non-finite OCR features")

    args.output.mkdir(parents=True, exist_ok=True)
    out = args.output / "ocr_features.parquet"
    temporary = out.with_suffix(".tmp.parquet")
    table.to_parquet(temporary, index=False, compression="zstd")
    temporary.replace(out)
    confidences = np.array([r["conf"] for rec in records for r in rec["regions"]])
    run = dict(
        run_fingerprint=fingerprint, sample=args.sample.as_posix(), sample_sha256=settings["sample_sha256"],
        brands=args.brands.as_posix(), brands_sha256=sha256(args.brands), rows=len(table),
        library="EasyOCR (JaidedAI)", languages=LANGUAGES, gpu=False,
        detector=dict(file=DETECTOR, sha256=weights[DETECTOR], network="CRAFT"),
        recognizer=dict(file=RECOGNIZER, sha256=weights[RECOGNIZER], network="CRNN english_g2"),
        preprocessing="PIL open -> convert('RGB') (no EXIF transpose, no resize by us); detector gets RGB, "
                      "recogniser gets cv2 RGB2GRAY; EasyOCR resizes internally (canvas_size, mag_ratio)",
        detect=DETECT_SETTINGS, recognize=RECOGNIZE_SETTINGS, min_confidence=MIN_CONFIDENCE,
        retained_region_rule="conf >= min_confidence and text has >= 1 alphanumeric character",
        brand_match="whole-word phrase match of normalise(brand_name) in normalise(' '.join(retained texts))",
        workers=args.workers, threads_per_worker=args.threads, chunk=CHUNK, versions=versions,
        python=sys.version.split()[0], platform=platform.platform(), processor=platform.processor(),
        elapsed_seconds_this_invocation=round(elapsed, 1),
        summary=dict(
            images_with_text=int(table["ocr_has_text"].sum()),
            images_with_brand_mention=int(table["ocr_has_brand_mention"].sum()),
            raw_regions=int(len(confidences)),
            retained_regions=int(table["ocr_n_regions"].sum()),
            retained_chars=int(table["ocr_n_chars"].sum()),
            raw_confidence_quantiles={str(q): float(np.quantile(confidences, q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}
            if len(confidences) else {}),
        output_sha256=sha256(out),
    )
    save_json(args.output / "ocr_run.json", run)
    print(json.dumps({k: v for k, v in run.items() if k not in {"detect", "recognize"}}, indent=2))


if __name__ == "__main__":
    main()
