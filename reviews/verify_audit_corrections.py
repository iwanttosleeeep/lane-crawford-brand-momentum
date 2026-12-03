"""Read-only preservation checks for the 3 December audit correction set.

Run: python reviews/verify_audit_corrections.py
Uses Git's immutable base blobs, not a newly generated result as the reference.
Never imports analysis modules or runs models. JSON results go to stdout.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import ast
import html
import json
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = '054714dd89a3ef2b7f19adcbcbfdfc7d7a9ce670'


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def digest(data):
    return sha256(data).hexdigest()


allowed = set('''AGENTS.md
README.md
docs/dashboard/README.md
docs/dashboard/index.html
outputs/interpretation/business_interpretation.md
outputs/models/README.md
outputs/trends/README.md
presentation/README.md
presentation/Brand_Momentum_Presentation.pdf
presentation/Group14_Presentation_Script.docx
presentation/dashboard_scatter.png
presentation/deck.json
presentation/index.html
reviews/A_response_to_C.md
reviews/B_response_to_D.md
reviews/E_response_to_C.md
reviews/README.md
src/collection/README.md'''.splitlines())
order = json.loads((ROOT / 'presentation/deck.json').read_text())['order']
allowed.update(f'presentation/slides/{slug}.html' for slug in order)
paths = git('ls-tree', '-r', '--name-only', BASE).decode().splitlines()
original = {p: git('show', f'{BASE}:{p}') for p in paths}
current = {p: (ROOT / p).read_bytes() for p in paths}  # missing file fails
changed = sorted(p for p in paths if original[p] != current[p])
assert set(changed) <= allowed, f'Unexpected changed files: {set(changed) - allowed}'
new_allowed = {'AUDIT_RESOLUTION.md', 'PROJECT_SCOPE_AND_REPRODUCIBILITY.md',
               'presentation/tools/render_presentation.mjs',
               'presentation/tools/sync_script.py', 'reviews/verify_audit_corrections.py'}
# Include additions already staged/committed, so this also guards the merged tree.
new_files = (set(git('ls-files').decode().splitlines()) |
             set(git('ls-files', '--others', '--exclude-standard').decode().splitlines())) - set(paths)
assert new_files <= new_allowed, f'Unexpected new files: {new_files - new_allowed}'
protected = sorted(set(paths) - allowed)
for p in protected:
    assert digest(original[p]) == digest(current[p]), p
numerical = sorted(p for p in paths if Path(p).suffix.lower() in
                   {'.csv', '.tsv', '.parquet', '.npz', '.npy', '.zip', '.xlsx', '.json'}
                   and p != 'presentation/deck.json')
assert all(original[p] == current[p] for p in numerical)
analysis_code = sorted(p for p in paths if p.startswith('src/') and p.endswith('.py'))
assert all(original[p] == current[p] for p in analysis_code)
assert original['docs/dashboard/data.js'] == current['docs/dashboard/data.js']
# The deck's sole metadata change is a prose section description.
old_deck = json.loads(original['presentation/deck.json'])
new_deck = json.loads(current['presentation/deck.json'])
new_deck['sections']['s4']['description'] = old_deck['sections']['s4']['description']
assert old_deck == new_deck
meta = json.loads(current['outputs/index/metadata.json'])
for p, expected in meta['input_sha256'].items():
    assert digest((ROOT / p).read_bytes()) == expected, f'Historical input digest: {p}'
# Check all placeholders, including the script's table and instruction paragraphs.
wp = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
script = 'presentation/Group14_Presentation_Script.docx'

def doc_content(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        return ET.fromstring(z.read('word/document.xml')), z.read('word/styles.xml')

old_doc, old_styles = doc_content(original[script])
new_doc, new_styles = doc_content(current[script])
text_of = lambda element: ''.join(t.text or '' for t in element.iter(wp + 't'))
placeholders = lambda text: Counter(re.findall(r'\[(?:Name|Member names)\]', text))
assert placeholders(text_of(old_doc)) == placeholders(text_of(new_doc))
# python-docx may reorder XML namespace attributes/quotes on serialization.
def xml_tree(element):
    return (element.tag, dict(element.attrib), (element.text or '').strip(),
            [xml_tree(child) for child in element])

assert xml_tree(ET.fromstring(old_styles)) == xml_tree(ET.fromstring(new_styles)), 'Script styles changed'
for tag in ['pPr', 'rPr', 'tblPr', 'sectPr']:
    assert [xml_tree(e) for e in old_doc.iter(wp + tag)] == [xml_tree(e) for e in new_doc.iter(wp + tag)], tag
for p in ['presentation/slides/cover.html', 'presentation/index.html']:
    assert placeholders(original[p].decode()) == placeholders(current[p].decode())
# Script and generated HTML carry the current notes, allowing the script intro/demo split.
paras = new_doc.find(wp + 'body').findall(wp + 'p')
script_text = ' '.join(text_of(p) for p in paras)
combined = current['presentation/index.html'].decode()
for slug in order:
    source = (ROOT / 'presentation/slides' / f'{slug}.html').read_text()
    raw = re.search(r'<aside>(.*?)</aside>', source, re.S)[1]
    note = html.unescape(re.sub('<[^>]+>', '', raw))
    assert raw in combined, f'Combined HTML stale: {slug}'
    if slug == 'cover':
        note = note.removeprefix('Hello, we are Group 14. ')
    elif slug == 'dashboard':
        parts = note.split('. ')
        assert '. '.join(parts[:2]) + '.' in script_text
        note = '. '.join(parts[2:])
    assert note in script_text, f'Script stale: {slug}'
# Parse code without importing modules, and check whitespace errors.
for p in analysis_code + ['presentation/tools/sync_script.py', 'reviews/verify_audit_corrections.py']:
    ast.parse((ROOT / p).read_text(encoding='utf-8-sig'), filename=p)
git('diff', '--check', BASE)
manifest = ''.join(f'{digest(current[p])}  {p}\n' for p in protected)
print(json.dumps({
    'base_commit': BASE,
    'tracked_baseline_files': len(paths),
    'changed_baseline_files': changed,
    'unchanged_baseline_files': len(paths) - len(changed),
    'protected_files_checked': len(protected),
    'protected_manifest_sha256': digest(manifest.encode()),
    'numerical_archives_and_json_files_unchanged': len(numerical),
    'analysis_python_files_unchanged': len(analysis_code),
    'historical_index_input_digests_match': len(meta['input_sha256']),
    'dashboard_data_js_unchanged': True,
    'script_styles_and_member_placeholders_preserved': True,
    'all_slide_notes_match_script_and_combined_html': True,
    'python_syntax_and_git_diff_check': 'passed',
}, indent=2))
