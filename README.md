# Brand Momentum for Lane Crawford Home & Lifestyle

STAT6207 Applied Deep Learning, The Chinese University of Hong Kong · Group 14 · Topic 2: Lane Crawford Brand Discovery

Can public signals tell Lane Crawford's buyers which Home & Lifestyle brands will gain or lose search momentum over the next three months? And do pretrained vision models applied to brands' official Instagram images improve a forecast built from Google Trends alone?

**Deliverables:** [report (PDF)](report/Group14_Report.pdf) · [presentation slides (PDF)](presentation/Brand_Momentum_Presentation.pdf) · [dashboard](https://iwanttosleeeep.github.io/lane-crawford-brand-momentum/dashboard/) · [business interpretation](outputs/interpretation/business_interpretation.md)

## Key results

All models are evaluated on the same held-out test: 30 brands × 3 forecast origins (May–July 2026) = 90 brand-months.

| Model | Test MAE |
| --- | ---: |
| Ridge, Trends only, longer history | 0.189 |
| Chronos-T5-small, zero-shot | 0.192 |
| **Ridge, Trends only** | **0.204** |
| + CLIP embedding | 0.205 |
| Predict no change | 0.230 |
| + CLIP + YOLO | 0.240 |
| Training mean | 0.244 |
| Growth continuation | 0.404 |

- **Search history ranks brands in the right direction.** The Trends-only Ridge correlates +0.47 (95% brand-bootstrap interval 0.19 to 0.67) with realised growth.
- **Image features showed no demonstrated gain.** Adding CLIP changed MAE by +0.001 (interval −0.004 to +0.006); adding YOLO raised it by 0.036 (interval excludes zero).
- **A single momentum score did not validate.** An exploratory PCA index of current signals correlated −0.38 with what followed, so the watchlist keeps current search and forecast direction separate.
- **Watchlist for November 2026 – January 2027:** 4 Sustained, 11 Peak risk, 8 Rebound candidates, 7 Cooling. Aesop, Artemide and Jo Malone London are flagged because their Trends topic shifts are not confirmed by plain-name searches.

Limits: the outcome is search interest, not sales; data are worldwide, not Hong Kong; the test covers three summer months; the 30 brands are a purposive sample. Details in the report and [PROJECT_SCOPE_AND_REPRODUCIBILITY.md](PROJECT_SCOPE_AND_REPRODUCIBILITY.md).

## Pipeline

```
Instagram posts (Apify) ──► image sample ──► CLIP · YOLO · OCR ──► brand-month image features ─┐
Google Trends (worldwide) ──► targets & split ──► Trends features ─────────────────────────────┼──► Ridge / Chronos ──► evaluation
Captions ──► zero-shot topics · announcement signal (descriptive) ─────────────────────────────┘                    │
                                                                       watchlist · momentum index · dashboard ◄─────┘
```

**Target.** For brand *b* at month-end origin *t*: log(1 + mean Trends over t+1..t+3) − log(1 + mean Trends over t−2..t).

**Split.** Train origins Jan 2025 – Feb 2026 (420 rows); Mar–Apr 2026 purged so no training outcome window overlaps a test outcome window; test origins May–Jul 2026 (90 rows). Hyperparameters are tuned with calendar-grouped, purged, expanding-window cross-validation inside the training period.

**Pretrained models (inference only).** CLIP ViT-B/32, YOLO11n, EasyOCR, Chronos-T5-small, DeBERTa-v3 zero-shot, Qwen2.5-3B-Instruct.

## Data

| Data | Location |
| --- | --- |
| 30 brands, handles and Trends terms | [`brands.csv`](brands.csv); candidate brands in [`new_brands.csv`](new_brands.csv) |
| Google Trends, worldwide monthly (Nov 2021 – Oct 2026) | [`Google Trends.zip`](Google%20Trends.zip), cleaned in [`outputs/trends/`](outputs/trends/) |
| Instagram post metadata, numeric only (12,164 posts) | [`data/instagram/`](data/instagram/) |
| Image features: CLIP, YOLO, OCR by brand-month | [`outputs/images/`](outputs/images/) |
| Raw images (22,850 files, ~3.7 GB) | Group shared drive (not in Git; see the submission link) |

Raw Apify exports, images and large embeddings are kept out of Git. Collection settings are in [`src/collection/`](src/collection/).

## Repository layout

| Folder | Contents |
| --- | --- |
| [`report/`](report/) | Final IEEE report, LaTeX source and figure script |
| [`presentation/`](presentation/) | Slides (PDF), slide sources and speaker notes |
| [`docs/dashboard/`](docs/dashboard/) | Static dashboard served by GitHub Pages |
| [`src/`](src/) | Code by stage: `collection`, `trends`, `images`, `instagram`, `models`, `index`, `dashboard` |
| [`outputs/`](outputs/) | Frozen results: `trends`, `images`, `models`, `index`, `new_brands`, `interpretation`, `dashboard` |
| [`data/instagram/`](data/instagram/) | Post metadata and caption analysis outputs |
| [`reviews/`](reviews/) | Independent cross-reviews between members and owner responses |
| [`transcripts/`](transcripts/) | AI session records by member |

Each output folder has its own README with methods, row counts and checks.

## Reproducing

Each stage's README lists its commands and environment: [Trends](src/trends/README.md), [image features](outputs/images/clip_yolo_notes.md), [OCR and integration](outputs/images/ocr_notes.md), [models](outputs/models/README.md), [index](outputs/index/README.md), [dashboard](docs/dashboard/README.md), [report](report/README.md). Results are frozen; the audit record is in [AUDIT_RESOLUTION.md](AUDIT_RESOLUTION.md).

## Team

CHEN Enqi · GONG Xiyue · LIU Lingwen · ZHANG Jingxuan · ZHANG Yihui

Workstreams: **A** data collection, index, dashboard and business synthesis; **B** Google Trends, targets, baselines and Chronos; **C** image sample, CLIP and YOLO; **D** OCR, monthly integration and post activity; **E** multimodal models, evaluation and forecasts. Each workstream was reviewed by another member ([reviews](reviews/README.md)).

**AI assistance.** Claude, ChatGPT/Codex and OpenCode were used for coding, review and drafting. Every reported number comes from the committed outputs. Session records are in [`transcripts/`](transcripts/).

The detailed working handbook used during the project (interfaces, protocols, timeline) is in [PROJECT_HANDBOOK.md](PROJECT_HANDBOOK.md).
