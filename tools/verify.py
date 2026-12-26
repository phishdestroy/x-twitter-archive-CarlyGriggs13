"""Verify the published files without access to the private X export."""
import collections
import gzip
import hashlib
import json
import re
from pathlib import Path

directory = Path(__file__).resolve().parents[1] / 'archive'
file = directory / 'posts.jsonl.gz'
summary = json.loads((directory/'manifest.js').read_text(encoding='utf8').removeprefix('const archive = ').strip().removesuffix(';'))
digest = hashlib.sha256(file.read_bytes()).hexdigest()
assert digest == summary['sha256']
assert file.stat().st_size == summary['bytes']
assert (directory/'SHA256SUMS').read_text().split() == [digest, file.name]

ids, domains = set(), set()
months, types = collections.Counter(), collections.Counter()
last = None
hosts = scans = masked = 0
sensitive = re.compile(r'[?&](?:amp;)?(?:password|token|api_key|apikey|secret|access_token|auth|session|sessionid|jwt|signature|private_key)=([^&#\s]+)', re.I)
with gzip.open(file, 'rt', encoding='utf8') as stream:
    for index, line in enumerate(stream):
        row = json.loads(line)
        assert list(row) == summary['fields']
        if index < len(summary['preview']):
            assert row == summary['preview'][index]
        assert row['id'].isdigit() and row['id'] not in ids
        ids.add(row['id'])
        key = row['created_utc'], int(row['id'])
        if last is None:
            assert key[0][:10] == summary['end']
        else:
            assert last > key
        last = key
        months[key[0][:7]] += 1
        types[row['type']] += 1
        if '[redacted]' in row['text']:
            masked += 1
        if '?' in row['text']:
            assert all(value == '[redacted]' for value in sensitive.findall(row['text']))
        if row['domain']:
            hosts += 1
            domains.add(row['domain'])
            assert row['domain'].replace('.', '[.]') in row['text'].lower()
        if row['urlscan']:
            scans += 1
            assert re.fullmatch(r'https://urlscan\.io/result/[0-9a-f-]{36}/', row['urlscan'], re.I)

assert len(ids) == summary['total'] and last[0][:10] == summary['start']
assert len(domains) == summary['domains'] and hosts == summary['hosts']
assert scans == summary['scans'] and masked == summary['redacted']
assert months == summary['months'] and types == summary['types']
print(f'OK. {len(ids):,} records, {len(domains):,} domains, {scans:,} reports, SHA-256 {digest}')
