"""Verify the published files without access to the private X export."""
import collections
import csv
import io
import zipfile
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
checksums = (directory/'SHA256SUMS').read_text(encoding='ascii').splitlines()
expected_files = ['posts.jsonl.gz', 'domains.txt', 'domains.csv.zip', 'screenshots.txt.gz']
assert len(checksums) == len(expected_files)
for name, line in zip(expected_files, checksums):
    assert line == hashlib.sha256((directory/name).read_bytes()).hexdigest() + '  ' + name
gallery = json.loads((directory/'gallery.js').read_text(encoding='utf8').removeprefix('const gallery = ').strip().removesuffix(';'))
references = {key for key, _ in gallery['extra']}
dates = {}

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
            hit = dates.setdefault(row['domain'], [0, key[0], key[0]])
            hit[0] += 1
            hit[1] = key[0]
            assert row['domain'].replace('.', '[.]') in row['text'].lower()
        if row['urlscan']:
            scans += 1
            references.add(row['urlscan'].split('/')[-2])
            assert re.fullmatch(r'https://urlscan\.io/result/[0-9a-f-]{36}/', row['urlscan'], re.I)

assert len(ids) == summary['total'] and last[0][:10] == summary['start']
assert len(domains) == summary['domains'] and hosts == summary['hosts']
assert scans == summary['scans'] and masked == summary['redacted']
assert months == summary['months'] and types == summary['types']

names = sorted(domains)
assert (directory/'domains.txt').read_bytes() == ('\n'.join(names)+'\n').encode('ascii')
assert all(re.fullmatch(r'[a-z0-9_-]+(?:\.[a-z0-9_-]+)+', name) for name in names)
with zipfile.ZipFile(directory/'domains.csv.zip') as z:
    assert z.namelist() == ['domains.csv']
    with z.open('domains.csv') as raw, io.TextIOWrapper(raw, encoding='utf-8-sig', newline='') as stream:
        records = csv.reader(stream)
        assert next(records) == ['domain','records','first_mention_utc','last_mention_utc',
                                  'registrar_as_posted','registered_utc_as_posted','source_post_id']
        for name, record in zip(names, records, strict=True):
            count, first, last_seen = dates[name]
            note = gallery['notes'].get(name, ['', '', ''])
            expected = [name, str(count), first, last_seen, *note]
            assert [v.removeprefix("'") for v in record] == expected
assert len(references) == gallery['total']
with gzip.open(directory/'screenshots.txt.gz', 'rt', encoding='ascii') as stream:
    for key, line in zip(sorted(references), stream, strict=True):
        assert line == f'https://urlscan.io/screenshots/{key}.png\n'
print(f'OK. {len(names):,} TXT and CSV entries, {len(references):,} screenshot URLs, four checksums')
print(f'OK. {len(ids):,} records, {len(domains):,} domains, {scans:,} reports, SHA-256 {digest}')
