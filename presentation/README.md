# Final presentation

Fourteen slides at 1920×1080 with speaker notes, revised locally on 3 December 2026 for the audit corrections. Video submission: 7 December; presentation: 11 December (10 minutes plus 5 minutes Q&A). The sources, combined HTML, PDF, script and dashboard screenshot are synchronized. The owner approved this package for release on 3 December. The release PR records merge and deployment verification. References in the preserved script to reviewing locally describe the preparation workflow; use the public page only after checking the released version.

| File | Purpose |
| --- | --- |
| `Brand_Momentum_Presentation.pdf` | Regenerated presentation, one slide per page without notes. |
| `index.html` | Combined slides with speaker notes below each slide. |
| `slides/<id>.html` | Authoritative slide text and speaker notes in each `<aside>`. |
| `Group14_Presentation_Script.docx` | Six-page script, synchronized to the notes, with existing formatting and member placeholders preserved. |
| `deck.css`, `deck.json` | Existing design and slide order; analytical values are not calculated here. |
| `dashboard_scatter.png` | Refreshed local dashboard card, including Chronos-width, seasonal and unconfirmed-topic cautions. |
| `tools/build_index.py` | Combines slide sources into the HTML deck. |
| `tools/sync_script.py` | Synchronizes the existing script paragraphs while retaining their formatting and member placeholders. Requires `python-docx`. |
| `tools/render_presentation.mjs` | Uses Playwright/Chromium to capture the local dashboard and export the PDF; checks dashboard interactions and counts. |

## Rebuilding presentation files

From the repository root:

```bash
python presentation/tools/build_index.py presentation
python presentation/tools/sync_script.py
node presentation/tools/render_presentation.mjs
```

The renderer needs `playwright` and Chromium. `PRESENTATION_CHROME_PATH` can select an installed Chrome executable; `NODE_PATH` can locate an existing Node dependency bundle. It uses an isolated headless browser, not a personal browser profile. Google Fonts and the dashboard's existing external resources must load; inspect the rendering log and pages. The DOCX can be rendered with LibreOffice for page-by-page inspection. These commands change only presentation deliverables and do not run analysis or rebuild frozen dashboard data.

The original Claude Slides artifact is historical; this folder is the master copy. Preserve the original palette, fonts and layout when editing. Keep source notes, script and PDF consistent after any later name/text changes.

## Evidence and interpretation

Slides 7–9 follow the caption audit, B's uncertainty table and the frozen index validation. Image arms showed no demonstrated gain on this test; intervals spanning zero do not establish equivalence. Caption labels were not forecast predictors. Negative continuation/index correlations do not validate peak avoidance. Slide 10's groups support questions for buyer review, conditional on local sales and inventory evidence. Slide 12 uses the rolling Trends candidate comparison, distinct from the fixed-training multimodal comparison. Exact values remain in the existing outputs; see [audit resolution](../AUDIT_RESOLUTION.md) and [scope/reproduction boundaries](../PROJECT_SCOPE_AND_REPRODUCIBILITY.md).

## Before recording

- The correction set is approved. Member placeholders are intentionally unchanged at the owner's request; fill them when authorized.
- Rehearse. The script estimates **8:59 at 150 spoken words/minute, including a 40-second dashboard demo**. This is not a measured rehearsal and leaves limited allowance for transitions.
- Use the corrected local dashboard for review. Demonstrate Fortnum & Mason and Aesop's warning. The existing public Pages site worked during the audit; use the released version in the video only after checking the release PR’s deployment evidence.
- Check projector readability and camera placement. All 14 PDF pages and six script pages were rendered and visually checked for this correction set.
- Complete recording/submission and the maximum-four-page IEEE report separately. AI session transcripts and conversation links are not required submissions under the owner's clarification.
