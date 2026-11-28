"""Verify the per-image OCR table against the frozen sample, the raw cache and fresh inference.

Checks: exact image_id order/uniqueness vs sample; schema, dtypes, value ranges and
internal consistency; every feature re-derived from the cached raw regions; output hash;
a fresh re-inference of deterministic QC images (repeatability); and equivalence of the
wrapper used in extract_ocr.py with EasyOCR's public ``Reader.readtext(file_path)``.
Writes ``ocr_qc.csv`` (numbers only) and ``ocr_checks.json`` next to the table.

    python src/images/verify_ocr.py --images-root "<extracted images root>"
"""

import argparse
import json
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
    args = p.parse_args()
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
    rows, same_regions, same_official = [], 0, 0
    tmp = Path(tempfile.mkdtemp(prefix="ocrqc_"))
    try:
        for i in chosen:
            image_id = sample.at[i, "image_id"]
            cached = records[i]
            fresh = ocr_image(reader, args.images_root / image_id)
            same = [(r["text"], round(r["conf"], 4)) for r in fresh["regions"]] == \
                   [(r["text"], round(r["conf"], 4)) for r in cached["regions"]]
            same_regions += same
            # EasyOCR's own file-path API (ASCII temp copy so cv2.imread can open it).
            ascii_copy = tmp / f"img{i}.jpg"
            shutil.copyfile(args.images_root / image_id, ascii_copy)
            official = reader.readtext(str(ascii_copy), **{k: v for k, v in {**DETECT_SETTINGS, **RECOGNIZE_SETTINGS}.items()
                                                           if k not in {"reformat", "optimal_num_chars"}})
            official_regions = [(str(t), round(float(c), 4)) for _, t, c in official]
            same_official += official_regions == [(r["text"], round(r["conf"], 4)) for r in fresh["regions"]]
            f = table.loc[i]
            rows.append(dict(image_id=image_id, slug=sample.at[i, "slug"], ocr_n_regions_all=int(f.ocr_n_regions_all),
                             ocr_n_regions=int(f.ocr_n_regions), ocr_n_chars=int(f.ocr_n_chars),
                             ocr_has_brand_mention=int(f.ocr_has_brand_mention),
                             rerun_identical=int(same), official_readtext_identical=int(official_regions ==
                             [(r["text"], round(r["conf"], 4)) for r in fresh["regions"]])))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    pd.DataFrame(rows).to_csv(args.output / "ocr_qc.csv", index=False, lineterminator="\n")
    checks.update(qc_images=len(chosen), qc_rerun_identical=same_regions, qc_official_readtext_identical=same_official)
    checks["rows"] = len(table)
    checks["output_sha256"] = run["output_sha256"]
    (args.output / "ocr_checks.json").write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))
    if same_regions != len(chosen) or same_official != len(chosen):
        raise SystemExit("QC re-inference differed; see ocr_qc.csv")


if __name__ == "__main__":
    main()
