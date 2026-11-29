# New-brand image features

Image features for four candidate brands in `new_brands.csv`: `baggu`, `dusen-dusen`, `our-place`, and `owala`.

## Data

- **Sample:** 280 images from 1,567 valid downloaded images, using seed 42, up to 10 posts per brand-month, and the first slide per post.
- **Coverage:** 2024-11 to 2026-11 (4 brands × 25 months = 100 rows). Images were collected from 2026-02 onward; 2024-11 to 2026-01 therefore have missing image features. November 2026 is a partial collection month.
- **Extraction:** CLIP and YOLO via `src/images/extract_features.py`; EasyOCR 1.7.2 (English, CPU) via `src/images/extract_ocr.py`. All three use the same `sample_manifest.csv`.

## Files

| File | Contents |
| --- | --- |
| `monthly_image_features.parquet` | Integrated CLIP, YOLO and OCR features: 100 brand-month rows; **main input for Part E** |
| `clip_features.parquet` | 280 per-image CLIP embeddings (512 dimensions) and eight semantic scores |
| `yolo_features.parquet` | 280 per-image YOLO detection-count features |
| `ocr_features.parquet` | 280 per-image OCR numeric features |
| `sample_manifest.csv` | Frozen image sample and IDs |
| `sample_coverage.csv` | Brand-month sample coverage and missing-month flags |

The three per-image feature tables were joined on `image_id` and aggregated by `slug` and month using `src/images/build_monthly_features.py`. Validation confirmed 280 OCR rows, 100 monthly rows, four brands, and no duplicate `(slug, month)` keys. No imputation, scaling or PCA was applied.

To regenerate the monthly table:

```bash
python src/images/build_monthly_features.py \
  --input-dir outputs/new_brands/images \
  --output-dir outputs/new_brands/images \
  --brands new_brands.csv
```

## Use in Part E

Combine `monthly_image_features.parquet` with the new brands' Google Trends histories by `slug` and month. Use only information available by each forecast origin, preserving missing months. **The four candidate brands must not be used for training or tuning**; apply the model and preprocessing fitted on the original 30 brands.
