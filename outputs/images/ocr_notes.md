# D — OCR run notes

Workstream D, 28 Nov 2026. Pretrained **EasyOCR English**, inference only (no fine-tuning), run on
**exactly** the 5,863 rows of C's frozen `sample_manifest.csv`. Machine-readable record:
[`ocr_run.json`](ocr_run.json); verification: [`ocr_checks.json`](ocr_checks.json), [`ocr_qc.csv`](ocr_qc.csv);
schema: [`feature_dictionary.md`](feature_dictionary.md) §1; monthly join: [`integration_checks.md`](integration_checks.md).

**Reproducibility clarification (after D→B review):** see [hash conventions](hash_conventions.md) for the verified Windows CRLF working-copy hashes in the original OCR and integration records, corresponding committed LF hashes, and the unchanged LF-pinned sample manifest. The generated records and run fingerprint are preserved.

## 1. Model, weights and software

| Item | Value |
| --- | --- |
| Library | EasyOCR 1.7.2 (JaidedAI), `Reader(['en'], gpu=False)`, CPU |
| Detector | CRAFT, `craft_mlt_25k.pth`, SHA-256 `4a5efbfb48b4081100544e75e1e2b57f8de3d84f213004b14b85fd4b3748db17` |
| Recogniser | CRNN `english_g2.pth`, SHA-256 `e2272681d9d67a04e2dff396b6e95077bc19001f8f6d3593c307b9852e1c29e8` |
| Weight integrity | fetched once by EasyOCR if absent, then MD5-checked against the values shipped in `easyocr.config` before every run (abort on mismatch); the OCR worker processes run with downloads disabled |
| Software | Python 3.10.11, torch 2.14.0+cpu, torchvision 0.29.0+cpu, opencv-python-headless 4.11.0.86, numpy 2.1.3, pandas 2.2.3, pyarrow 25.0.1, Pillow 12.3.0 |
| Hardware / runtime | Intel 12th-gen laptop CPU, 4 processes x 4 torch threads; **13,252 s wall (3 h 41 min, 0.44 images/s)** for 5,863 images |

C used torch 2.8.0 / Python 3.12 for CLIP/YOLO; OCR is a separate model, so versions are recorded
rather than matched. Every brand uses identical OCR settings.

## 2. Preprocessing and settings

- **Decode:** PIL `Image.open(...).convert("RGB")` — the same decode as C's CLIP/YOLO pipeline, no EXIF
  transpose, no resizing or cropping by us. EasyOCR resizes internally (`canvas_size=2560`, `mag_ratio=1.0`).
- **Inference:** `reader.detect(rgb)` then `reader.recognize(grey, ...)`, i.e. the two stages of
  `readtext`, with EasyOCR's **default** detection/recognition parameters (greedy decoder,
  `text_threshold=0.7`, `low_text=0.4`, `link_threshold=0.4`, `min_size=20`, `paragraph=False`; full list in
  `ocr_run.json`). The recogniser's grey image is `cv2.cvtColor(rgb, RGB2GRAY)`.
  This wrapper exists because `cv2.imread` cannot open the non-ASCII Windows paths used here.
- **Retained region rule (fixed before the run):** recognition confidence **>= 0.30** and at least one
  letter or digit. EasyOCR has no default cut-off; 0.30 drops the lowest-confidence fragments
  (raw-region confidence quartiles: 0.17 / 0.59 / 0.95). `ocr_n_regions_all` keeps the unfiltered count
  so E or a reviewer can check sensitivity without re-running OCR.
- **Brand mention:** `brand_name` from the brands file and the space-joined retained text are both
  normalised (NFKD, accents dropped, case-folded, any non-alphanumeric incl. `&` -> space, whitespace
  collapsed); a mention is a **whole-word phrase match** (`Bang & Olufsen` -> `bang olufsen`).

## 3. Results (30 brands, 5,863 images)

| Quantity | Value |
| --- | ---: |
| Images with retained text (`ocr_has_text = 1`) | 2,285 (39.0%) |
| Images with a brand mention | 507 (8.6%) |
| Raw / retained regions | 17,181 / 11,146 |
| Retained non-whitespace characters | 95,285 |
| Median text-area share among images with text | 2.4% of the image |

Text prevalence varies strongly by brand and is part of the visual signal: e.g. Oura 96% of sampled
images have text (app screenshots), LEGO 81%, Jellycat 79%, versus Buccellati 9%, Knoll 10%, Artemide 10%.
Brand-mention rates range from 0% (Trudon) to 45% (Aesop) and 36% (Oura).

## 4. Verification (`python src/images/verify_ocr.py`)

| Check | Result |
| --- | --- |
| `image_id` set **and order** identical to `sample_manifest.csv`; no duplicates | passed (asserted) |
| Sample-manifest and output SHA-256 equal those recorded in `ocr_run.json` | passed (asserted) |
| Types, ranges, internal consistency (`has_text == n_regions > 0`, `n_regions <= n_regions_all`, mention ⇒ text, area share in [0, 1]) | passed (asserted) |
| All 5,863 rows re-derived from the cached raw regions | max abs diff 2.5e-8 (float32 rounding) |
| Fresh re-inference of 16 deterministic QC images (seed 42, one per brand in turn) | 16 / 16 identical text, confidence and boxes |
| Same 16 images through EasyOCR's public `readtext(file_path)` | boxes identical 16 / 16; `has_text` and brand mention agree 16 / 16; all six features identical 15 / 16; exact text+confidence identical 11 / 16 |

The `readtext(file_path)` differences are expected and small. EasyOCR's own file-path branch builds
the recogniser's grey image with `cv2.imread(..., IMREAD_GRAYSCALE)` instead of `RGB2GRAY` of the
decoded RGB (max grey-level difference 24 on these images). The detector input is the same, hence identical
boxes, but some recognition confidences move slightly. The one feature-level difference is a
dense-text Fortnum & Mason image with 26 vs 25 retained regions.

**Images used:** the 5,863 sampled files were extracted from A's `images.zip` (group Drive) by
HTTP range requests for only the sampled members, each member CRC-32-checked. **5,863 / 5,863** files
then matched the SHA-256 in A's download manifest (`manifest_trudon.csv`, 22,882 rows, SHA-256
`5f15fd97dd8ec091b6aea6c71b953e29f993d68f6615f9f81fab2a9bac1bb74c`), and no extra images were present.

## 5. Limitations

- **Brand mention is a lower bound (recall, not precision, is the issue).** A local manual look at the
  matched text for nine brands (incl. the common-word names Nothing, Stanley, Marshall, Knoll, Flos,
  Vitra) found the hits to be genuine brand references (wordmarks, product labels, collaboration credits).
  Stylised logos and scripts are often misread (e.g. Marshall's script logo, Aesop on curved bottles), so
  they are not matched; multi-word names need every word (`Jo Malone London` is missed if only "Jo Malone"
  is legible; `B&O` does not count for Bang & Olufsen).
- **Common-word names** (Nothing, Stanley, Marshall, Knoll) can in principle match ordinary words or
  names. No false positive was seen in the inspected hits, but this was not exhaustively audited.
- **English model only:** text in Chinese, Japanese or other non-Latin scripts is not read, or is read
  as noise.
- OCR features describe the **first slide of the capped sample** (at most 10 posts per brand-month), not
  all Instagram content. Brand-months without images stay NaN in the monthly table — never zero.
- No transcribed text is committed. Raw regions (text, confidence, boxes) stay in the git-ignored
  `.model-cache/ocr_raw/<run_fingerprint>/` and are needed only to re-derive features or resume a run.

## 6. Exact commands

Run from the repository root; `<images root>` is the extracted image folder containing `aesop/`,
`vitra/`, ... (here `../images_data/images`). Install `easyocr==1.7.2`; weights go to `.model-cache/easyocr/`.

```bash
# 30-brand core run (resumable: re-running skips cached chunks of the same run fingerprint)
python src/images/extract_ocr.py --images-root "<images root>"
python src/images/verify_ocr.py --images-root "<images root>"
python src/images/build_monthly_features.py

# A's new-brand rerun (kept separate under outputs/new_brands; never pooled with the 30 brands)
python src/images/extract_ocr.py --images-root "<new-brand images root>" \
    --sample outputs/new_brands/images/sample_manifest.csv --brands new_brands.csv \
    --output outputs/new_brands/images
python src/images/verify_ocr.py --images-root "<new-brand images root>" \
    --output outputs/new_brands/images --brands new_brands.csv
python src/images/build_monthly_features.py --input-dir outputs/new_brands/images \
    --output-dir outputs/new_brands/images --brands new_brands.csv
```

The new-brand aggregation command was smoke-tested against A's committed new-brand CLIP/YOLO handoff
(280 images, 100 brand-months, recompute error 0) using a placeholder OCR table written outside the repo.
The new-brand OCR itself needs A's new-brand image files, which are not in this checkout.
Optional flags: `--workers`/`--threads` (CPU parallelism; the 8-thread QC re-inference reproduced the
4-thread run exactly),
`--cache` (raw-region and weight cache), `--qc-tmp` for `verify_ocr.py` (an ASCII-only temp folder;
the default picks one automatically).
