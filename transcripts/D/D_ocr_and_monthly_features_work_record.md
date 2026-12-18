# Part D — Reconstructed Work Record

> Part D was completed with assistance from Claude Code. The original session export is unavailable. This reconstruction summarizes documented commands and recorded results. It contains no verbatim dialogue. No commands were rerun for this reconstruction.

[Part D PR #5](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/pull/5) · [Commit `7345bc9`](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/commit/7345bc97ee0f68269bbdc20fdea1050b9ab6d8c5)

## 1. Extract OCR features from Part C’s frozen sample

**Documented command**

```bash
python src/images/extract_ocr.py --images-root "<images root>"
```

**Recorded result.** EasyOCR 1.7.2 ran on CPU over all 5,863 images in Part C’s frozen sample. The run took about 3 hours and 41 minutes. The resulting `outputs/images/ocr_features.parquet` contains one row per `image_id` and six numeric OCR features. The table omits recognized text. The run recorded 2,285 images with at least one retained text region. [OCR run notes](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/blob/7345bc97ee0f68269bbdc20fdea1050b9ab6d8c5/outputs/images/ocr_notes.md)

## 2. Verify the OCR output

**Documented command**

```bash
python src/images/verify_ocr.py --images-root "<images root>"
```

**Recorded result.** The schema and consistency checks passed. Fresh inference reproduced the cached output for all 16 quality-control images. In a separate comparison with EasyOCR’s `readtext(file_path)` API, detection boxes matched on all 16 images, and all six feature values matched on 15 of the 16. The run notes attribute the difference to grayscale decoding. [OCR checks](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/blob/7345bc97ee0f68269bbdc20fdea1050b9ab6d8c5/outputs/images/ocr_checks.json)

## 3. Build and hand off the monthly image features for Part E

**Documented command**

```bash
python src/images/build_monthly_features.py
```

**Recorded result.** The script joined CLIP, YOLO, and OCR features one-to-one on `image_id`. All three inputs covered the same 5,863 images, with zero missing IDs. The script averaged features over valid images by brand and month and wrote `outputs/images/monthly_image_features.parquet`. The table covers 30 brands over 25 months, for 750 rows. The 15 brand-months without valid images retain `NaN` feature values. The handoff includes a feature dictionary and timestamp checks for forecasting. [Integration checks](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/blob/7345bc97ee0f68269bbdc20fdea1050b9ab6d8c5/outputs/images/integration_checks.md)

## 4. Build the supplementary Instagram activity table

**Documented command**

```bash
python src/instagram/build_post_activity.py
```

**Recorded result.** The script aggregated 12,164 unique posts into `outputs/instagram/monthly_post_activity.csv`, with 750 brand-month rows. Likes and comments were cumulative counts observed at collection time and were designated for descriptive use only. [Post-activity checks](https://github.com/iwanttosleeeep/lane-crawford-brand-momentum/blob/7345bc97ee0f68269bbdc20fdea1050b9ab6d8c5/outputs/instagram/post_activity_checks.md)
