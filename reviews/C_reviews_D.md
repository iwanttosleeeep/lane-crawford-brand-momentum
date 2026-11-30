# C reviews D — independent review of PR #5

Reviewer: Member C, assisted by a fresh GPT/Codex review agent on 30 November 2026. This reviewer did not participate in D's Claude implementation conversation. Repository `README.md` (including Sections 2–7) and `AGENTS.md` supplied the review contract. D's own reports were inspected as claims to check, not used as independent evidence.

**Result: no material correctness finding in the submitted core image/OCR aggregation or optional post-activity outputs.** The checks below independently verify the complete aggregation, not merely a few selected rows. An eight-image independent OCR rerun with matching preprocessing reproduces all integer features exactly and all six features within 1e-6. This verifies the checked subset, not recognition accuracy or full-dataset inference repeatability.

## Versions and scope

PR #5 head: `b86d30350a1464e1ba9e64486fd402f44274d3b5`; merge: `7345bc97ee0f68269bbdc20fdea1050b9ab6d8c5`. Checked checkout: main `81502fbfe11231ff50991c8be18e1cc088ed6e95`. `git diff --name-only b86d30350a1464e1ba9e64486fd402f44274d3b5 HEAD -- src/images src/instagram outputs/images outputs/instagram` returns no paths: the reviewed D scripts and outputs are identical to the PR head.

Read `src/images/extract_ocr.py`, `verify_ocr.py`, `build_monthly_features.py`, `src/instagram/build_post_activity.py`; inspected the sample/coverage, CLIP/YOLO/OCR Parquets, monthly Parquet, origin availability CSV, post export and activity CSV, run records, notes, checks, and feature dictionaries. Optional four-brand OCR inference was not reviewed or claimed as delivered; the configurable paths and documented commands are present.

## Independent executable checks

The independent verifier [check_D.py](check_D.py) imports no D implementation and does not overwrite submitted outputs. It reconstructs each expected statistic from the input files. Machine evidence, exact SHA-256 values, environment, and complete missing-month list are in [C_reviews_D_checks.json](C_reviews_D_checks.json).

Command, from this checkout (PowerShell):

```powershell
& 'C:/Users/Lenovo/Documents/ChatGPT/lane-crawford-brand-momentum/project-final-c/.venv-c/Scripts/python.exe' reviews/check_D.py --images-root C:/Users/Lenovo/Documents/images/images
```

Executed successfully, exit 0, using Python 3.12.14, pandas 3.0.1, NumPy 2.3.5.

| Check independently performed | Observed result |
| --- | --- |
| Frozen sample keys and metadata | 5,863 unique `image_id == file`; unique slug/month/post; all handles map to `brands.csv`; at most 10 posts per month |
| Actual local sampled image bytes vs A's manifest | 5,863/5,863 SHA-256 matches; sampled handle/post/slide/month/timestamp metadata also agree |
| Source manifest identity | 22,882 rows; SHA-256 `5f15fd97dd8ec091b6aea6c71b953e29f993d68f6615f9f81fab2a9bac1bb74c`, agreeing with D's provenance note |
| Model keys and numeric schema | Each model contains exactly the same 5,863 IDs, no duplicates/extras/missing rows, all finite numeric features; 520 CLIP, 81 YOLO, 6 OCR fields |
| Monthly grid | Exactly 750 unique rows, 30 brands × 25 months, 2024-11 through 2026-11; all 607 model feature columns retained |
| FULL numeric aggregation | All 446,145 observed-month numeric cells (735 × 607), independently reconstructed with float64 NumPy means: maximum absolute error **0** |
| Missingness | 15 empty brand-months retained; all 9,105 corresponding feature cells are NaN; counts/availability flags 0; no fabricated zero content |
| Counts/source coverage/timestamps | Every monthly sample count, model count, availability flag, source-image/post count, first and last timestamp agrees with the input sample/coverage |
| UTC and end-of-month availability | Every image belongs to its timestamp's UTC month; all 570 origin rows Jan 2025–Jul 2026 independently recomputed; 548 complete three-month windows; all latest publication times before the next month's start |
| Incomplete November 2026 | Correctly flagged for every brand and excluded from the locked historical origins by construction |
| OCR internal consistency | Correct integer/binary dtypes and domains; regions ≤ raw regions; has-text iff retained regions > 0; brand mention implies text; area share in [0,1] |
| OCR totals from actual table | 2,285 images with text; 507 brand hits; 17,181 raw regions; 11,146 retained regions; 95,285 retained non-whitespace characters |
| Optional post-activity FULL reconstruction | 12,164 unique posts; 750 monthly rows; all counts, means, medians, transform-before-mean log1p likes, video shares, hashtag means and timestamps agree after D's declared six-significant-digit CSV serialization |
| Post-activity missingness | 459 missing likes retained; 737 observed months, 13 absent months remain NA; statuses: 707 observed, 30 observed-partial, 10 before-first-observed, 3 unverified gaps |
| Shared sample vs full post export | All 5,863 sampled slug/post keys found in export; no separate candidate brands mixed into core activity data |

The 15 missing image months include Marshall March 2025 and Nothing November 2025, beyond the headline early-account gaps. Missing image content is distinct from missing post activity: there are 15 missing image months versus 13 absent post-export months. This is preserved correctly and is not evidence that either account posted zero times.

CSV rounding causes at most 0.5 likes in the exported like mean/median, 0.0039131 comments in the comment mean, and 4.84e-7 in video share; each value matches formatting with `%.6g` exactly. These are documented serialization losses, not aggregation errors (`src/instagram/build_post_activity.py:169`).

## Code and leakage assessment

- `src/images/build_monthly_features.py:128` starts from C's frozen sample and left-joins one-to-one by image ID. Model availability is counted separately; missing model rows stay NaN before aggregation. Lines 145–183 retain the complete coverage grid and compute per-model arithmetic means over valid images. Current submitted inputs have no missing model results; failure/missing-row paths were inspected, not experimentally fault-injected.
- `src/images/extract_ocr.py:75` and `:88` implement case/diacritic/punctuation/whitespace normalization, confidence ≥0.30 and an alphanumeric rule, then whole-word full-brand phrase matching. The table stores numerical summaries without transcriptions. Stylized logos, English-only recognition, partial multi-word names and common-word brand false positives remain measurement limitations. A phrase hit should not be treated as proven precision or recall without labelled ground truth.
- `src/images/build_monthly_features.py:234` validates publication timing. D applies no fitted PCA, imputer, scaler, target-derived selection or rolling future window. The independent verifier checks each t−2..t origin explicitly. This establishes publication-date validity, not that the retrospective scraped set was exhaustively observable at each historical date. Source completeness and later edits remain limitations.
- `outputs/instagram/README.md` explicitly restricts cumulative likes/comments measured in November 2026 to descriptive use and states that lagging does not repair historical leakage. These columns do not enter D's image feature Parquet. Post counts are only conditional activity proxies; caption hashtags/collaboration indicators may have changed since publication. E must retain the locked split, fit preprocessing within folds and make any decision to use activity separately. E's model execution is outside this C→D review.

## Independent raw-image OCR inference evidence

The parent reviewer independently executed [check_D_ocr.py](check_D_ocr.py); numerical per-image evidence is [C_reviews_D_ocr_checks.json](C_reviews_D_ocr_checks.json). The final harness imports no D implementation. It freshly loads official English detector/recognizer weights, verifies both SHA-256 identities against D's run record, reads the actual local sampled images, calls public `Reader.detect(RGB)` and `Reader.recognize(RGB2GRAY)` with the recorded parameters, and independently calculates all six numerical features. It does not read D's private raw OCR cache.

Command from this checkout:

```powershell
& 'C:/Users/Lenovo/Documents/ChatGPT/lane-crawford-brand-momentum/project-final-c/.venv-c/Scripts/python.exe' reviews/check_D_ocr.py --images-root C:/Users/Lenovo/Documents/images/images
```

The final run checked **8/8 images with exact agreement on all five integer/binary fields** (`ocr_has_text`, retained regions, characters, brand mention, raw regions), and **8/8 with all six fields agreeing within absolute tolerance 1e-6**. Maximum absolute feature difference is **5.244942313797907e-9**, confined to float32-stored text-area share rounding. Both text/brand binary indicators agree in every checked case.

Selection is deterministic: the first saved no-text image, then for each of Aesop, Bang & Olufsen, Jo Malone London, Nothing, Oura, Jellycat and Fortnum & Mason the first saved brand-hit image, with the densest-text image as fallback if no hit exists. This is a small purposive check, not a random accuracy estimate or labelled recognition benchmark.

| Checked image | Result |
| --- | --- |
| `aesop/DC1n-QDtFer_0.jpg` | All integer fields exact; all six fields within 1e-6 |
| `aesop/DB80l0RxBan_0.jpg` | Same |
| `bangolufsen/DLVNTdktvtI_0.jpg` | Same |
| `jomalonelondon/DCJ28q4tsN5_0.jpg` | Same; character count 16 reproduced |
| `nothing/DDrb6gJTZWn_0.jpg` | Same |
| `ouraring/DCFeRCfN9Og_0.jpg` | Same; character count 153 reproduced |
| `jellycat/DH5Xz3OMJhu_0.jpg` | Same |
| `fortnums/DCls0bWPgCn_0.jpg` | Same |

Local environment: Python 3.12.14, EasyOCR 1.7.2, torch 2.8.0+cpu, torchvision 0.23.0+cpu, OpenCV 5.1.0.95, NumPy 2.3.5, Pillow 13.0.0. D records Python 3.10.11, the same EasyOCR and weights, torch 2.14.0+cpu, torchvision 0.29.0+cpu, OpenCV 4.11.0.86, NumPy 2.1.3 and Pillow 12.3.0. Agreement holds for this subset despite those differences; this is not proof of environment independence across all images. D records the original versions and preprocessing. The observed results do not require a version fallback or changes to D's saved output.

An initial reviewer harness used `Reader.readtext(RGB ndarray)`, whose EasyOCR 1.7.2 ndarray branch applies **BGR2GRAY**, differing from D's documented RGB2GRAY. It produced one-character differences on two images. The reviewer corrected the harness to match the documented detector/recognizer inputs; both differences disappeared. This was a resolved reviewer-method issue, not a finding against D. The final linked evidence records the corrected run.

The review did not rerun all 5,863 forward passes, independently rederive the private full raw-region cache, or reproduce D's author-run 16-image check. The eight-case match establishes numerical agreement under the documented method on those cases, not OCR ground-truth accuracy.

## Findings, author fixes and limits

No P0–P2 issue was established in the submitted D artifacts. No implementation fixes were made or requested during this review; D-owned source and existing outputs were preserved. The numerical handoff is verified within the scope above. The eight-case independent OCR rerun also passes within the stated tolerance. Full-dataset OCR inference repeatability and recognition accuracy were not established by this small check.

Not independently re-extracted: original private Apify JSON exports; source-provided numeric post export provenance is therefore a boundary of this review. Not rerun: all 5,863 OCR forward passes, C's CLIP/YOLO inference, new-brand OCR, or downstream forecasting. This report does not claim that independent preprocessing removes retrospective collection limitations or that image features improve held-out predictions.

## Reproducibility fingerprints

Exact SHA-256 for every input, relevant D script and principal output is recorded in the JSON evidence. Principal identities:

The hashes below identify the actual local checkout bytes. `origin_image_availability.csv` has 571 CRLF line endings in this Windows checkout: its local SHA-256 is `333ebd...`, while normalizing this **text CSV** to LF gives `ac91e357943d162826ce995c132f077d8af96340aff6247bb06df64edf78d8c9`. That LF hash equals both the Git blob and D's `integration_checks.json` recorded output hash. This is a checkout newline conversion, not an altered numeric result or a stale integration output. Binary Parquets were compared byte-for-byte without text normalization.

| Artifact | SHA-256 |
| --- | --- |
| Frozen sample | `34a39dd2b5829aa7b13edd5e9b7f285966757322a769f9124ffd056f6cea939d` |
| OCR features | `c9ac3929f7c4bee35e07c9b37b719efe631f8e2d4c480f38554fcd63bf0368ef` |
| Monthly image features | `67eff27ccd1c1083f2c157ef406849b8ce3ccf6ea0804d7fdc99f003708064d0` |
| Origin availability | `333ebd93ff13c65394665cb016f5c83e2d7f533e77916223b638a458d45c9938` |
| Source numeric post export | `98e502df7ef70bf5365d5eff1854964c1b73613576c26566c18582e5614141ee` |
| Monthly post activity | `88e39cf865ef36cf92b84e0986ac0d11fd6407c0d959bc8ec29881d245982472` |
