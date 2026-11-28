"""Verify the per-image OCR table against the frozen sample, the raw cache and fresh inference.

Checks: exact image_id order/uniqueness vs sample; schema, dtypes, value ranges and
internal consistency; every feature re-derived from the cached raw regions; output hash;
a fresh re-inference of deterministic QC images (repeatability); and agreement (boxes must match;
regions and features reported) of extract_ocr.py with EasyOCR's public ``Reader.readtext(file_path)``.
Writes ``ocr_qc.csv`` (numbers only) and ``ocr_checks.json`` next to the table.

    python src/images/verify_ocr.py --images-root "<extracted images root>"
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_ocr import (CHUNK, DETECT_SETTINGS, FEATURE_COLUMNS, LANGUAGES, RECOGNIZE_SETTINGS,  # noqa: E402
                         derive_features, ocr_image, sha256)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--images-root", type=Path, required=True)
    p.add_argument("--output", type=Path, default=Path("outputs/images"))
    p.add_argument("--sample", type=Path)
    p.add_argument("--brands", type=Path, default=Path("brands.csv"))
    p.add_argument("--cache", type=Path, default=Path(".model-cache"))
    p.add_argument("--n-qc", type=int, default=16)
    p.add_argument("--qc-tmp", type=Path,
                   help="ASCII-only folder for the temporary copies passed to readtext(file_path); "
                        "cv2.imread cannot open non-ASCII Windows paths. Default: system temp if its path "
                        "is ASCII, else %%PUBLIC%%")
    args = p.parse_args()
    qc_tmp_parent = args.qc_tmp
    if qc_tmp_parent is None:
        qc_tmp_parent = Path(tempfile.gettempdir())
        if not str(qc_tmp_parent).isascii() and os.environ.get("PUBLIC", "").isascii():
            qc_tmp_parent = Path(os.environ["PUBLIC"])
    if not str(qc_tmp_parent).isascii():
        raise SystemExit(f"--qc-tmp must be an ASCII-only path, got {qc_tmp_parent}")
    sample_path = args.sample or args.output / "sample_manifest.csv"
    sample = pd.read_csv(sample_path, dtype=str, keep_default_na=False)
    brands = pd.read_csv(args.brands, dtype=str, keep_default_na=False)
    brand_of = dict(zip(brands["slug"], brands["brand_name"]))
    table = pd.read_parquet(args.output / "ocr_features.parquet")
    run = json.loads((args.output / "ocr_run.json").read_text(encoding="utf-8"))
    checks = {}

    assert table.columns.tolist() == ["image_id", *FEATURE_COLUMNS], table.columns.tolist()
    assert table["image_id"].tolist() == sample["image_id"].tolist(), "IDs/order differ from sample"
    assert not table["image_id"].duplicated().any()
    assert sha256(args.output / "ocr_features.parquet") == run["output_sha256"]
    assert sha256(sample_path) == run["sample_sha256"]
    assert np.isfinite(table[FEATURE_COLUMNS].to_numpy(dtype=float)).all()
    assert table[["ocr_has_text", "ocr_has_brand_mention"]].isin([0, 1]).all().all()
    assert (table[["ocr_n_regions", "ocr_n_chars", "ocr_n_regions_all"]] >= 0).all().all()
    assert table["ocr_text_area_share"].between(0, 1).all()
    assert (table["ocr_has_text"] == (table["ocr_n_regions"] > 0)).all()
    assert (table["ocr_n_regions"] <= table["ocr_n_regions_all"]).all()
    assert ((table["ocr_n_regions"] == 0) <= (table["ocr_n_chars"] == 0)).all()
    assert (table["ocr_has_brand_mention"] <= table["ocr_has_text"]).all()
    checks["schema_and_consistency"] = "passed"

    raw_dir = args.cache / "ocr_raw" / run["run_fingerprint"]
    records = []
    for start in range(0, len(sample), CHUNK):
        records += json.loads((raw_dir / f"{start:06d}.json").read_text(encoding="utf-8"))["records"]
    rederived = pd.DataFrame([derive_features(r, brand_of[s]) for r, s in zip(records, sample["slug"])])
    diff = np.abs(rederived[FEATURE_COLUMNS].to_numpy(float) - table[FEATURE_COLUMNS].to_numpy(float)).max()
    assert diff < 1e-6, diff
    checks["rederived_from_cache_max_abs_diff"] = float(diff)

    # Deterministic QC images: one per brand cycling, spread over the sample (seed 42).
    rng = np.random.default_rng(42)
    slugs = sorted(sample["slug"].unique())
    chosen = [rng.choice(sample.index[sample["slug"] == slugs[i % len(slugs)]]) for i in range(args.n_qc)]
    import easyocr
    import torch
    torch.set_num_threads(8)
    reader = easyocr.Reader(LANGUAGES, gpu=False, model_storage_directory=str(args.cache / "easyocr"),
                            user_network_directory=str(args.cache / "easyocr"),
                            download_enabled=False, verbose=False)
    def key(regions):
        return [(r["text"], round(r["conf"], 4)) for r in regions]

    def boxes(regions):
        return [[[round(x, 2), round(y, 2)] for x, y in r["box"]] for r in regions]

    import cv2
    from PIL import Image
    readtext_kwargs = {k: v for k, v in {**DETECT_SETTINGS, **RECOGNIZE_SETTINGS}.items()
                       if k not in {"reformat", "optimal_num_chars"}}
    rows = []
    tmp = Path(tempfile.mkdtemp(prefix="ocrqc_", dir=qc_tmp_parent))
    try:
        for i in chosen:
            image_id, slug = sample.at[i, "image_id"], sample.at[i, "slug"]
            cached = records[i]
            fresh = ocr_image(reader, args.images_root / image_id)
            # EasyOCR's own file-path API (ASCII temp copy so cv2.imread can open it).
            ascii_copy = tmp / f"img{i}.jpg"
            shutil.copyfile(args.images_root / image_id, ascii_copy)
            official = reader.readtext(str(ascii_copy), **readtext_kwargs)
            official_rec = dict(width=fresh["width"], height=fresh["height"],
                                regions=[dict(box=[[float(x), float(y)] for x, y in b], text=str(t), conf=float(c))
                                         for b, t, c in official])
            with Image.open(ascii_copy) as im:
                grey_ours = cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2GRAY).astype(int)
            grey_official = cv2.imread(str(ascii_copy), cv2.IMREAD_GRAYSCALE).astype(int)
            f_ours = derive_features(fresh, brand_of[slug])
            f_off = derive_features(official_rec, brand_of[slug])
            f = table.loc[i]
            rows.append(dict(
                image_id=image_id, slug=slug, ocr_n_regions_all=int(f.ocr_n_regions_all),
                ocr_n_regions=int(f.ocr_n_regions), ocr_n_chars=int(f.ocr_n_chars),
                ocr_has_brand_mention=int(f.ocr_has_brand_mention),
                rerun_identical=int(key(fresh["regions"]) == key(cached["regions"])
                                    and boxes(fresh["regions"]) == boxes(cached["regions"])),
                official_grey_max_abs_diff=int(np.abs(grey_ours - grey_official).max()),
                official_boxes_identical=int(boxes(official_rec["regions"]) == boxes(fresh["regions"])),
                official_regions_identical=int(key(official_rec["regions"]) == key(fresh["regions"])),
                official_features_identical=int(all(abs(f_ours[c] - f_off[c]) < 1e-9 for c in FEATURE_COLUMNS)),
                official_n_regions=f_off["ocr_n_regions"], official_n_chars=f_off["ocr_n_chars"],
                official_has_brand_mention=f_off["ocr_has_brand_mention"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    qc = pd.DataFrame(rows)
    qc.to_csv(args.output / "ocr_qc.csv", index=False, lineterminator="\n")
    checks.update(
        qc_images=len(chosen),
        qc_rerun_identical=int(qc.rerun_identical.sum()),
        qc_official_boxes_identical=int(qc.official_boxes_identical.sum()),
        qc_official_regions_identical=int(qc.official_regions_identical.sum()),
        qc_official_features_identical=int(qc.official_features_identical.sum()),
        qc_official_has_text_agree=int(((qc.ocr_n_regions > 0) == (qc.official_n_regions > 0)).sum()),
        qc_official_brand_mention_agree=int((qc.ocr_has_brand_mention == qc.official_has_brand_mention).sum()),
        qc_official_max_abs_diff_n_regions=int((qc.ocr_n_regions - qc.official_n_regions).abs().max()),
        qc_official_grey_max_abs_diff=int(qc.official_grey_max_abs_diff.max()),
        qc_official_note=("readtext(file_path) decodes the recogniser's grey image with cv2.imread(IMREAD_GRAYSCALE); "
                          "extract_ocr.py uses cvtColor(PIL RGB, RGB2GRAY). Detector input is the same RGB array, so "
                          "boxes must match; recognition confidences may shift slightly."))
    checks["rows"] = len(table)
    checks["output_sha256"] = run["output_sha256"]
    (args.output / "ocr_checks.json").write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))
    if checks["qc_rerun_identical"] != len(chosen):
        raise SystemExit("Fresh re-inference differed from the cache; see ocr_qc.csv")
    if checks["qc_official_boxes_identical"] != len(chosen):
        raise SystemExit("Detected boxes differ from EasyOCR readtext(file_path); see ocr_qc.csv")


if __name__ == "__main__":
    main()
