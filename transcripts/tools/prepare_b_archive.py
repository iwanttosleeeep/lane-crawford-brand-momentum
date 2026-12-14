"""Prepare B's public derivative from an explicitly supplied local source export.

Usage: python transcripts/tools/prepare_b_archive.py /private/path/source.json
Never edits the input. Removes internal/admin records; keeps public text and tool
statuses/results with targeted redactions. The manifest documents exact scope.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import json
import re

PATTERNS = [
    ('home_path', r'(?:[A-Za-z]:\\+Users\\+[^\\\s"\'<>]+|/Users/[^/\s"\'<>]+|/home/[^/\s"\'<>]+)', '[LOCAL_HOME]'),
    ('email', r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}', '[REDACTED_EMAIL]'),
    ('token', r'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16})', '[REDACTED_CREDENTIAL]'),
    ('private_key', r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----', '[REDACTED_PRIVATE_KEY]'),
    ('private_document_url', r'https?://(?:drive|docs)\.google\.com/[^\s<>"\']+', '[PRIVATE_DOCUMENT_URL]'),
    ('private_media_url', r'https?://[^\s<>"\']*(?:scontent|cdninstagram)[^\s<>"\']*', '[PRIVATE_MEDIA_URL]'),
    ('url_credential', r'(https?://)[^/\s:@]+:[^/\s@]+@', r'\1[REDACTED]@'),
    ('query_secret', r'([?&](?:access_token|api_key|token|key)=)[^&\s"\']+', r'\1[REDACTED]'),
    ('binary_data_uri', r'data:(?:image|audio|video|application)/[^\s"\'<>]+', '[BINARY_DATA_OMITTED]'),
]


def sanitize(value, counts):
    if isinstance(value, str):
        for kind, pattern, replacement in PATTERNS:
            value, n = re.subn(pattern, replacement, value, flags=re.I if kind == 'query_secret' else 0)
            counts[kind] = counts.get(kind, 0) + n
        return value
    if isinstance(value, list):
        return [sanitize(v, counts) for v in value]
    if isinstance(value, dict):
        return {k: sanitize(v, counts) for k, v in value.items()}
    return value


def utc(record):
    value = record.get('time', {}).get('created')
    return datetime.fromtimestamp(value / 1000, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z') if value else 'unrecorded'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    raw = args.source.read_bytes()
    source = json.loads(raw)
    folder = Path(__file__).resolve().parents[1] / 'B'
    folder.mkdir(exist_ok=True)
    omitted = Counter()
    records = []
    for message in source['messages']:
        kind = message.get('type')
        if kind not in ['user', 'assistant', 'shell']:
            omitted['record_' + str(kind)] += 1
            continue
        # Whitelist content so model internals and attached-file metadata cannot
        # travel into the derivative through unfamiliar part types.
        if kind == 'assistant':
            content = []
            for part in message.get('content', []):
                if part.get('type') in ['text', 'tool']:
                    content.append(part)
                else:
                    omitted['part_' + str(part.get('type'))] += 1
            if not content:
                omitted['assistant_without_public_content'] += 1
                continue
            records.append({k: message[k] for k in ['id', 'time', 'type', 'agent', 'model', 'finish'] if k in message} | {'content': content})
        elif kind == 'user':
            records.append({k: message[k] for k in ['id', 'time', 'type', 'text'] if k in message})
        else:
            records.append({k: message[k] for k in ['id', 'time', 'type', 'command', 'status', 'exit', 'output'] if k in message})
    counts = Counter()
    info = {k: source['info'][k] for k in ['id', 'agent', 'model', 'time', 'title', 'outcome'] if k in source['info']}
    result = sanitize({'archive_type': 'sanitized_public_derivative', 'info': info, 'messages': records}, counts)
    json_path = folder / 'B_trends_baselines_and_c_review_session.json'
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    md = '# Member B — Trends, baselines and C review conversation\n\nReadable text from the sanitized OpenCode export. Original ordering is retained; timestamps are UTC. Tool activity is in the companion JSON. Historical claims/outputs are not current verification. Internal/admin records and reasoning are omitted; paths, email addresses and detected sensitive strings are redacted. Early Assignment 4 context remains as historical context.\n\n'
    count = 0
    for record in result['messages']:
        kind = record['type']
        text = record.get('text', '') if kind == 'user' else '\n'.join(p.get('text', '') for p in record.get('content', []) if p['type'] == 'text')
        if not text.strip():
            continue
        count += 1
        md += f"## {count:03d} · {utc(record)} · {kind}\n\n{text}\n\n"
    md_path = folder / 'B_trends_baselines_and_c_review_conversation.md'
    md_path.write_text('\n'.join(line.rstrip() for line in md.splitlines()).rstrip() + '\n')
    tools = [p for r in result['messages'] for p in r.get('content', []) if p['type'] == 'tool']
    manifest = {
        'member': 'B', 'source_path_at_base': 'docs/sessions/opencode-session-part-B',
        'source_commit': 'cc32b2513919988e4a15041c191b92ec7796d91e',
        'source_sha256': hashlib.sha256(raw).hexdigest(), 'source_bytes': len(raw),
        'source_records': len(source['messages']), 'public_records': len(records),
        'conversation_records': count, 'retained_tool_parts': len(tools),
        'tool_status_counts': dict(Counter(t.get('state', {}).get('status') for t in tools)),
        'omitted': dict(omitted), 'redactions': dict(counts),
        'outputs': [{'path': p.name, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [json_path, md_path]],
        'limitations': ['Public derivative, not an unmodified original export.', 'No rewrite of historical claims, errors, results or chronological order.', 'The source already contains compacted/missing history; removed summaries are not reconstructed.', 'Removing the old path does not erase earlier Git commits or cached copies.', 'Regex screening is not a guarantee against every form of sensitive information.'],
    }
    (folder / 'B_export_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: manifest[k] for k in ['public_records', 'conversation_records', 'retained_tool_parts', 'tool_status_counts', 'omitted', 'redactions']}, indent=2))


if __name__ == '__main__':
    main()
