# New-brand image features (CLIP, YOLO, OCR)

This folder contains A's image features for four candidate brands: `baggu`, `dusen-dusen`, `our-place` and `owala` (see `new_brands.csv`). **Do not use these brands for model training, hyperparameter tuning or model selection.** They are held out for Part E's final application of the trained model.

## Inputs and coverage

- Sampling: seed 42, at most 10 posts per brand-month, first slide per post. Source: 1,567 downloaded valid images, excluding six failed downloads. The frozen sample contains **280 images**.
- The source image collection begins in **2026-02**. The output grid covers **2024-11 through 2026-11** (four brands × 25 months = **100 rows**); **2024-11 through 2026-01 are 60 genuinely missing brand-months**, not months with zero visual activity. November 2026 is an incomplete collection month.
- A used C's `src/images/sample_images.py` and `src/images/extract_features.py` for CLIP and YOLO. The Colab run used Python 3.13; CLIP/YOLO versions were torch 2.8.0+cpu, transformers 4.57.1 and ultralytics 8.3.230.
- OCR used `src/images/extract_ocr.py`: EasyOCR 1.7.2, English, CPU, 2 workers and 1 thread per worker. The original OCR run logs/cache were **not archived**. No OCR spot-check verification was performed; the integration and row-count checks passed.

## Files

| File | Purpose |
| --- | --- |
| **`monthly_image_features.parquet`** | **Part E's main input**: integrated monthly CLIP, YOLO and OCR numeric features, 100 brand-month rows |
| `clip_features.parquet` | CLIP features for 280 sampled images (512 embedding dimensions + eight semantic scores) |
| `yolo_features.parquet` | YOLO counts for the same 280 images |
| `ocr_features.parquet` | Six EasyOCR numeric features for the same 280 images; no raw recognized text |
| `sample_manifest.csv` | Frozen image IDs and metadata for joining and reproducing feature extraction |
| `sample_coverage.csv` | Brand-month sampling coverage and explicit missing months, needed to regenerate the monthly table |
| `README.md` | Method, limitations and downstream usage |

Auxiliary inference-run logs, spot-check reports and sample audit outputs are not retained in this folder.

## Integration and checks

`src/images/build_monthly_features.py` joins the three per-image tables against `sample_manifest.csv` by `image_id` and aggregates by `slug` and month. The final Colab check confirmed **280 OCR rows**, **100 monthly rows**, **four distinct brands**, and **no duplicate (slug, month) pairs**. Numeric feature values were not independently re-audited after upload. There is no PCA, scaling or imputation at this stage.

To recreate the monthly table from the retained source tables, run from the repository root:

```bash
python src/images/build_monthly_features.py \
  --input-dir outputs/new_brands/images \
  --output-dir outputs/new_brands/images \
  --brands new_brands.csv
```

## Handoff to E

Use `outputs/new_brands/images/monthly_image_features.parquet` together with separately prepared Google Trends histories for these four brands. Join by **slug and month**. For a forecast at the end of month `t`, use only data available by `t`, preserving missing months and incomplete-month indicators. Apply only the fitted preprocessing and model learned from the original **30 training brands**, never the candidate brands themselves.
