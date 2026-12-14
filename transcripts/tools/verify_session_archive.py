"""Read-only checks of consolidated public transcripts and analytical preservation.
Run from any directory: python transcripts/tools/verify_session_archive.py
Uses immutable Git blobs and manifest digests, never imports analytical modules.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
from prepare_b_archive import sanitize

ROOT = Path(__file__).resolve().parents[2]
BASE = 'cc32b2513919988e4a15041c191b92ec7796d91e'
ANALYSIS = '054714dd89a3ef2b7f19adcbcbfdfc7d7a9ce670'


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def blob(ref, path):
    return git('show', ref + ':' + path)


def sha(data):
    return hashlib.sha256(data).hexdigest()


manifest_checks = 0
for member in 'ABCE':
    folder = ROOT / 'transcripts' / member
    assert (folder / 'README.md').is_file()
    manifest = json.loads((folder / f'{member}_export_manifest.json').read_text())
    outputs = [o for s in manifest['sessions'] for o in s['outputs']] if member == 'A' else manifest['outputs']
    for output in outputs:
        path = folder / output['path']
        assert path.is_relative_to(folder)
        raw = path.read_bytes()
        assert len(raw) == output['bytes'] and sha(raw) == output['sha256'], path
        manifest_checks += 1
        if path.suffix == '.jsonl':
            for line in raw.decode().splitlines():
                json.loads(line)
    # Current navigational links, as distinct from historical quoted links.
    for target in re.findall(r'\]\(([^)]+)\)', (folder / 'README.md').read_text()):
        if not re.match(r'https?://', target):
            assert (folder / target).exists(), target

# Check B against its original source without publishing that source again.
b = json.loads((ROOT / 'transcripts/B/B_trends_baselines_and_c_review_session.json').read_text())
assert len(b['messages']) == 263
assert all(m['type'] in ['user', 'assistant', 'shell'] for m in b['messages'])
assert all(p['type'] in ['text', 'tool'] for m in b['messages'] for p in m.get('content', []))
status = [p['state']['status'] for m in b['messages'] for p in m.get('content', []) if p['type'] == 'tool']
assert len(status) == 334 and status.count('error') == 4 and status.count('completed') == 330
source_b = json.loads(blob(BASE, 'docs/sessions/opencode-session-part-B'))
original_tools = [p for m in source_b['messages'] for p in m.get('content', []) if p['type'] == 'tool']
current_tools = [p for m in b['messages'] for p in m.get('content', []) if p['type'] == 'tool']
assert sanitize(original_tools, {}) == current_tools, 'B tool records differ beyond documented redactions'
manifest = json.loads((ROOT / 'transcripts/B/B_export_manifest.json').read_text())
assert sha(blob(BASE, manifest['source_path_at_base'])) == manifest['source_sha256']
assert not (ROOT / manifest['source_path_at_base']).exists()

# C recorded prose/execution bodies must match their reviewed upstream files;
# only stated privacy redactions and navigation may change.
c = ROOT / 'transcripts/C'
manifest = json.loads((c / 'C_export_manifest.json').read_text())
for item in manifest['renamed_files']:
    original = blob(manifest['source_commit'], 'transcripts/C/' + item['upstream_path'])
    assert sha(original) == item['upstream_sha256']
    current = (c / item['path']).read_bytes()
    if item['upstream_path'] == 'C_complete_session_transcript.md':
        assert sanitize(original.split(b'## 0001', 1)[1].decode(), {}) == current.split(b'## 0001', 1)[1].decode()
    elif item['upstream_path'].startswith('complete_parts/'):
        expected = original.replace(b'(../C_complete_session_transcript.md)', b'(../C_image_features_and_reviews_transcript.md)', 1)
        assert current.decode() == sanitize(expected.decode(), {})
    else:
        assert current.decode() == sanitize(original.decode(), {})
    header = re.split(r'^## \d+', current.decode(), maxsplit=1, flags=re.M)[0]
    for link in re.findall(r'\]\(([^)]+)\)', header):
        if not re.match(r'https?://', link):
            assert ((c / item['path']).parent / link).exists(), link

# E is an unchanged curated record, not silently converted to a raw transcript.
e = ROOT / 'transcripts/E'
manifest = json.loads((e / 'E_export_manifest.json').read_text())
assert blob(manifest['source_commit'], manifest['upstream_path']) == (e / manifest['outputs'][0]['path']).read_bytes()

# A output prose remains unchanged; allow the recorded privacy redaction in its ledger.
a = ROOT / 'transcripts/A'
manifest = json.loads((a / 'A_export_manifest.json').read_text())
for session in manifest['sessions']:
    for output in session['outputs']:
        original = blob('b6b3521bd343fc5f6ce1b23dfefc003d71e1d0ec', 'transcripts/A/' + output['path']).decode()
        current = (a / output['path']).read_text()
        if output['path'].endswith('.jsonl'):
            assert [json.loads(l) for l in current.splitlines()] == sanitize([json.loads(l) for l in original.splitlines()], {})
        else:
            assert current == original

# Screen parsed JSON values so doubled Windows escape sequences are covered.
scan_count = 0
for path in (ROOT / 'transcripts').rglob('*'):
    if not path.is_file() or path.suffix not in ['.md', '.json', '.jsonl']:
        continue
    raw = path.read_text()
    if path.suffix == '.json':
        content = json.loads(raw)
    elif path.suffix == '.jsonl':
        content = [json.loads(line) for line in raw.splitlines()]
    else:
        content = raw
    assert sanitize(content, {}) == content, f'Sensitive-pattern match: {path}'
    scan_count += 1

# All pre-existing non-transcript files remain byte-identical to current main.
base_paths = git('ls-tree', '-r', '--name-only', BASE).decode().splitlines()
for path in base_paths:
    if path == 'docs/sessions/opencode-session-part-B':
        continue
    assert (ROOT / path).read_bytes() == blob(BASE, path), path
analysis_paths = git('ls-tree', '-r', '--name-only', ANALYSIS).decode().splitlines()
numeric = [p for p in analysis_paths if Path(p).suffix.lower() in {'.csv', '.tsv', '.parquet', '.npz', '.npy', '.zip', '.xlsx', '.json'} and p != 'presentation/deck.json']
code = [p for p in analysis_paths if p.startswith('src/') and p.endswith('.py')]
for path in numeric + code + ['docs/dashboard/data.js']:
    assert (ROOT / path).read_bytes() == blob(ANALYSIS, path), path
# Do not apply git whitespace rules to verbatim imported historical prose.
git('diff', '--check')
print(json.dumps({'manifest_output_digests_checked': manifest_checks, 'public_files_screened': scan_count,
                  'B_tool_states_preserved': {'completed': 330, 'error': 4},
                  'C_recorded_bodies_preserved_except_privacy_redactions': True, 'E_record_bytes_preserved': True,
                  'A_records_preserved_except_privacy_redaction': True, 'numeric_files_unchanged': len(numeric),
                  'analysis_python_files_unchanged': len(code), 'other_main_files_unchanged': True}, indent=2))
