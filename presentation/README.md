# Final presentation

Slides for the 10-minute presentation (video due 7 Dec, live 11 Dec). 14 slides at 1920×1080, with speaker notes.

| File | What it is |
| --- | --- |
| `Brand_Momentum_Presentation.pdf` | Ready-to-present PDF, one slide per page (no notes). |
| `index.html` | All slides in one page with the speaker notes under each slide. Open in a browser; print it (landscape, background graphics on) to get a PDF. |
| `slides/<id>.html` | Source for each slide. Speaker notes are in the `<aside>` at the end of each file. |
| `deck.css` | Shared styles: palette (the dashboard's four quadrant colours), fonts (Cormorant Garamond for titles and big numbers, DM Sans for text), layout classes. |
| `deck.json` | Slide order and section list. |
| `dashboard_scatter.png` | Dashboard screenshot used on slide 11. |
| `tools/build_index.py` | Rebuilds `index.html` from the sources. |

## Editing

1. Edit `slides/<id>.html` or `deck.css`. Each slide is a `<section>` sized 1920×1080 with 128 px side padding; keep the bottom-right corner clear for the face camera.
2. Rebuild the combined page: `python presentation/tools/build_index.py presentation`
3. Re-export the PDF by printing `index.html`, or ask the coding agent to re-render it with Playwright.

The slides were first built as a Claude Slides artifact. Edits made here do not flow back into that artifact, so treat this folder as the master copy from now on.

## Before recording

- Replace `[Member names]` on the cover (`slides/cover.html`).
- Enable GitHub Pages (Settings → Pages → main, /docs) so the dashboard link on slide 11 works for the live demo.
- Every number on the slides comes from frozen outputs in `outputs/`; if an output changes, update the slide and its notes together.
