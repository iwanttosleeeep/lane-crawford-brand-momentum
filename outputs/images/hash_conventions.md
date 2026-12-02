# D — input hash and line-ending conventions

Documentation follow-up to the observation in [D's independent review of B](../../reviews/D_reviews_B.md) (PR #20). Checked against committed files at `359514b8685a0de26a90e01ae50665643cd7a0f5`. This note was added by the project coordinator's AI assistant, not attributed to D as a new run.

The original [OCR run record](ocr_run.json) and [integration checks](integration_checks.md) record SHA-256 of the bytes read in the Windows working copy. Git's `core.autocrlf=true` can produce CRLF line endings for text files while the repository stores LF. This changes the byte-level digest without changing CSV values. The frozen sample manifest is explicitly pinned to LF in [`.gitattributes`](../../.gitattributes).

## Verified SHA-256 values

| File | Committed LF bytes | CRLF working-copy equivalent | Original recorded convention |
| --- | --- | --- | --- |
| `brands.csv` | `89cb00e794ef8e00f99b304fff728b5c7a21aceb13914c9126c303171b5855fe` | `1684489c41d5a8aa2b60987a519a94111f49bf0c779e4ab2677d4878fd7b7f3e` | CRLF (OCR and integration) |
| `outputs/images/sample_coverage.csv` | `f68a044132929076f6b2f5c27114890131c60e3092e7ee757408f81b0c9815b2` | `e6f2a5fa875fe6886ca47b5121b081408db2349ea90ae62a288a86535183f28c` | CRLF (integration) |
| `outputs/images/sample_manifest.csv` | `34a39dd2b5829aa7b13edd5e9b7f285966757322a769f9124ffd056f6cea939d` | Not used; LF pinned | LF (OCR and integration) |

The SHA-256 values were independently calculated from the fetched committed UTF-8 file contents, checking byte lengths against the Git tree (3,196; 23,158; 732,814 bytes). The CRLF equivalents were calculated by converting line endings in memory. All three historical input hashes match their recorded conventions exactly. No input file was rewritten.

## Reproduce from the repository root

```python
import hashlib
import subprocess

for path in (
    "brands.csv",
    "outputs/images/sample_coverage.csv",
    "outputs/images/sample_manifest.csv",
):
    raw = subprocess.check_output(["git", "show", "HEAD:" + path])
    lf = raw.replace(b"\r\n", b"\n")
    crlf = lf.replace(b"\n", b"\r\n")
    print(path)
    print("Committed SHA-256:", hashlib.sha256(raw).hexdigest())
    if not path.endswith("sample_manifest.csv"):
        print("CRLF equivalent:", hashlib.sha256(crlf).hexdigest())
```

For historical reproduction, replace `HEAD` with the reviewed commit above. Use the original working-copy convention when comparing historical digests; use committed-content hashes for cross-platform verification. Binary Parquet files are not subject to this text-line-ending conversion.

## Scope

This resolves the documentation-only hash-convention follow-up. The original generated `ocr_run.json`, `integration_checks.md`, `integration_checks.json`, run fingerprint, source files, feature tables and model results remain unchanged. No OCR inference, feature aggregation or model training was repeated. The original [C→D review](../../reviews/C_reviews_D.md) remains intact.
