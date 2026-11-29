# New-brand image features: CLIP, YOLO, OCR and monthly integration

This folder contains A's image-feature handoff for the four candidate brands in `new_brands.csv`: `baggu`, `dusen-dusen`, `our-place` and `owala`. These brands are **held out from model training, hyperparameter tuning and model selection**. Part E can use their features only for applying the final model to new brands.

## Source, sample and coverage

A reused C's unchanged `src/images/sample_images.py` and `src/images/extract_features.py`, with seed **42**, up to **10 posts per brand-month**, and the **first slide per post**. The source was A's new-brand image download from February 2026 onward: **1,567 valid images**, with **6 failed downloads excluded**. The frozen sample contains **280 images**.

CLIP/YOLO used the same pinned model-library versions as C (torch `2.8.0+cpu`, transformers `4.57.1`, ultralytics `8.3.230`), but ran on Python 3.13 in Colab rather than C's Python 3.12. `verify_features.py` was run with its hard-coded spot-check brands locally changed to the four candidates (that local edit was not committed); the recorded CLIP/YOLO integrity checks passed.

The monthly output spans **2024-11 through 2026-11**, giving **4 brands × 25 months = 100 rows**. The 60 brand-months from **2024-11 through 2026-01** have no downloaded images and must remain **missing**, not be interpreted as zero visual activity. The image download starts in **2026-02**. **2026-11 is a partial collection month**, not a completed month.

## OCR and integration

A ran `src/images/extract_ocr.py` on the same frozen 280-image sample in Google Colab, using **EasyOCR 1.7.2, English, CPU, 2 workers and 1 thread per worker**. The resulting `ocr_features.parquet` contains one row per image with six numeric features: text presence, retained text-region count, character count, brand-mention indicator, all-region count and text-area share. It does **not** contain transcribed captions or OCR text.

Then A ran `src/images/build_monthly_features.py`, joining CLIP, YOLO and OCR by `image_id` against the frozen `sample_manifest.csv` and aggregating them by `slug × month`. Empty months retain missing (NaN) features, with availability and image-count indicators. **No PCA, scaling, imputation or fitted transformation is performed at this stage**; those belong inside Part E's training folds.

The Colab handoff check passed: **280 OCR image rows, 100 monthly rows, four brands and no duplicate `(slug, month)` keys**. The separate OCR spot-check script `verify_ocr.py` was not rerun for the new brands; this is a structural/integration check, not a claim of manual transcription accuracy.

## Committed files

| File | Purpose |
| --- | --- |
| `sample_manifest.csv` | Frozen 280-image sample and image IDs used across models |
| `sample_coverage.csv` | Per-brand/month image eligibility, selection and missing-month coverage |
| `sample_exclusions.csv` | The six excluded downloads |
| `sample_checks.json` | Sampling provenance and integrity checks |
| `clip_features.parquet` | Per-image CLIP embeddings (512 dimensions) and eight semantic scores |
| `yolo_features.parquet` | Per-image YOLO class counts and total detections |
| `feature_run.json` | CLIP/YOLO model versions, settings and checksums |
| `feature_checks.json`, `feature_qc.csv` | CLIP/YOLO checks and sampled QC |
| `ocr_features.parquet` | Per-image EasyOCR numeric features (280 rows) |
| **`monthly_image_features.parquet`** | **Integrated CLIP + YOLO + OCR image features (100 brand-month rows); Part E's primary image input** |

## Reproduction (from repository root)

Run with the downloaded image files available locally at `<images-root>`. OCR model weights must also be available or downloadable.

```bash
python src/images/extract_ocr.py \
    --images-root "<images-root>" \
    --sample outputs/new_brands/images/sample_manifest.csv \
    --brands new_brands.csv \
    --output outputs/new_brands/images \
    --workers 2 --threads 1

python src/images/build_monthly_features.py \
    --input-dir outputs/new_brands/images \
    --output-dir outputs/new_brands/images \
    --brands new_brands.csv
```

## Use by Part E

Read **`outputs/new_brands/images/monthly_image_features.parquet`** alongside the separately prepared new-brand Google Trends history. Join by **`slug`** and month, using only data available by each forecast origin. Preserve missing visual history and the partial-month flag. Apply a model and preprocessing pipeline fitted on the original 30 brands; **never train or tune on these four candidate brands**. The per-image files and checks are retained for auditability, not because E needs to re-extract features.
