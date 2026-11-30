# Chronos sample-path prediction intervals

## Settings

- Model: `amazon/chronos-t5-small`, revision `a971ba21945c4f1796b17a91fe69214b5f4ad472`.
- Exact environment reported by B: Python 3.11.8,
  `torch==2.14.1+cpu`, `transformers==5.20.2`,
  `chronos-forecasting==2.3.2`; CPU/float32,
  one torch thread. Supporting package versions are in `requirements_runtime.txt`.
- Reuse `pretrained_ts_baseline.load_inputs`, `build_contexts` and `convert`.
  Each context is only that brand's observed months <= origin t, ordered by
  month, truncated to the last 512 values. Incomplete
  months are excluded using B's frozen flags. No future values, other brands'
  series or targets are model inputs.
- 100 sampled paths per brand-origin, horizon t+1..t+3, seed **2026** for
  Python/NumPy/torch, reset after model loading. Fixed origin-then-slug order;
  batches of 5. No fitting, tuning, test-based sample selection or interval adjustment.
- Stochastic decoding uses the pinned checkpoint's defaults: **top_k=50,
  top_p=1, temperature=1**. B used `top_k=1`, one path,
  seed 42 (greedy). **Sampling differs from B's greedy point forecast, so q50
  need not equal B's prediction.**

## Path conversion and quantiles

For each of the 100 paths separately:

```text
clipped_GT[s, h] = clip(raw_GT[s, h], 0, 100), h = 1, 2, 3
growth[s] = log1p(mean(clipped_GT[s, t+1..t+3])) - log1p(mean(actual_GT[t-2..t]))
q10, q50, q90 = empirical quantiles of the 100 growth[s] values
interval_width = q90 - q10
```

Monthly values are clipped **before** the three-month arithmetic mean; `log1p`
is applied to that mean. The denominator is actual past GT and is not clipped.
NumPy's linear quantile interpolation is used. Quantiles are taken after path
conversion, not by averaging monthly quantiles. `sample_paths.npz` preserves
raw/clipped paths, growth samples and row keys for offline verification.

## Test calibration (nominal central 80%)

Exactly 90 frozen test rows: 30 brands x origins May-July 2026. Coverage is the
share of observed `target_growth` inside the inclusive interval [q10, q90].
The rank association is Spearman(interval_width, abs(target_growth - q50)).

| scope | n_test | covered_rows | nominal_coverage | empirical_coverage | width_abs_error_spearman | q50_mae |
| --- | --- | --- | --- | --- | --- | --- |
| all_test | 90 | 44 | 0.800000 | 0.488889 | 0.219443 | 0.182793 |
| 2026-05 | 30 | 14 | 0.800000 | 0.466667 | 0.422469 | 0.186684 |
| 2026-06 | 30 | 17 | 0.800000 | 0.566667 | 0.306340 | 0.174736 |
| 2026-07 | 30 | 13 | 0.800000 | 0.433333 | -0.017575 | 0.186960 |

Overall empirical coverage is **48.89%**
(44/90), versus nominal 80%; width/error Spearman is
**0.219443**. These are empirical model sampling
intervals, not an 80% coverage guarantee. Calibration is measured, not used to
retune the intervals. Google Trends sampling/full-window normalisation and
finite Monte Carlo error remain limitations.

## Forecast origin 2026-10, descending q50

| slug | q10 | q50 | q90 | interval_width |
| --- | --- | --- | --- | --- |
| fortnum-mason | 0.178829 | 0.400990 | 0.558190 | 0.379361 |
| artemide | 0.237071 | 0.282793 | 0.303603 | 0.066532 |
| jellycat | 0.130321 | 0.213238 | 0.292795 | 0.162474 |
| tom-dixon | 0.009497 | 0.131897 | 0.239225 | 0.229729 |
| flos | 0.029260 | 0.112200 | 0.197959 | 0.168699 |
| astier-de-villatte | -0.007396 | 0.110232 | 0.201692 | 0.209088 |
| christofle | -0.039264 | 0.083301 | 0.177405 | 0.216669 |
| trudon | -0.038302 | 0.048248 | 0.095191 | 0.133493 |
| teenage-engineering | -0.057397 | 0.038460 | 0.127380 | 0.184777 |
| lego | -0.047931 | 0.037836 | 0.172108 | 0.220039 |
| marshall | -0.065659 | 0.037663 | 0.137001 | 0.202660 |
| aesop | -0.188908 | 0.016447 | 0.481801 | 0.670709 |
| polaroid | -0.229471 | -0.023709 | 0.179401 | 0.408872 |
| buccellati | -0.220055 | -0.067715 | 0.053720 | 0.273774 |
| sennheiser | -0.218972 | -0.078164 | 0.027199 | 0.246171 |
| bang-olufsen | -0.413629 | -0.087805 | 0.129724 | 0.543353 |
| louis-poulsen | -0.242527 | -0.094357 | 0.012093 | 0.254620 |
| anya-hindmarch | -0.191220 | -0.113511 | -0.032895 | 0.158325 |
| baccarat | -0.276903 | -0.118659 | 0.016373 | 0.293276 |
| oura | -0.217510 | -0.123221 | -0.056985 | 0.160525 |
| noritake | -0.278831 | -0.134034 | -0.027199 | 0.251631 |
| assouline | -0.253326 | -0.148362 | 0.076899 | 0.330225 |
| herman-miller | -0.280284 | -0.161361 | -0.009574 | 0.270710 |
| frette | -0.298830 | -0.162697 | -0.043077 | 0.255754 |
| knoll | -0.266669 | -0.163286 | -0.046916 | 0.219753 |
| nothing | -0.389589 | -0.206758 | -0.083148 | 0.306441 |
| kodak | -0.328098 | -0.207391 | -0.084111 | 0.243987 |
| jo-malone-london | -0.394736 | -0.228619 | -0.147450 | 0.247286 |
| stanley | -0.503933 | -0.228685 | -0.001913 | 0.502020 |
| vitra | -0.491251 | -0.381209 | -0.250478 | 0.240773 |

All 180 brand-origins (90 test and 90 forecast) are in `growth_quantiles.csv`.
The forecast origins are August-October 2026; no future observed target is
assumed for these rows. Calibration details and the October table are also saved
separately. Existing scripts, point predictions, model results and splits are unchanged.

## Run

Use Python 3.11.8 and B's exact pinned packages:

```bash
python -m pip install torch==2.14.1+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install chronos-forecasting==2.3.2 transformers==5.20.2 pandas scipy
python -B src/trends/chronos_quantiles.py
```

Model weights are downloaded at the fixed revision through Hugging Face and
are not committed. Runtime settings, input/code hashes, output hashes and
execution provenance are recorded in `metadata.json`.
