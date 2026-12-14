# Final report

`Group14_Report.pdf` is the submitted IEEE-format report (A4, 4 pages): Introduction, Data Processing, Data Analytics and Algorithms, Experimental Results, Business Value and Conclusion.

| File | Content |
| --- | --- |
| `Group14_Report.pdf` | Compiled report |
| `report.tex` | LaTeX source (IEEEtran conference class) |
| `fig_*.pdf` | The six figures, drawn from frozen repository outputs |
| `make_figs.py` | Script that regenerates the figures |

Rebuild:

```bash
python report/make_figs.py . report      # from the repository root; needs pandas and matplotlib
cd report && latexmk -pdf report.tex     # needs a TeX distribution with IEEEtran
```

Every number in the report comes from committed files under `outputs/`; no analysis was rerun for the report.
