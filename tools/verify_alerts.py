"""Verify the alert-only files without access to the original X export."""
import collections
import datetime
import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
directory = ROOT/'phish-destroy'/'archive'
summary = json.loads((directory/'manifest.js').read_text('ascii').splitlines()[0].removeprefix('const archive = ').removesuffix(';'))
assert summary['handle'] == 'Phish_Destroy'
assert summary['fields'] == ['id', 'created_utc', 'domain', 'urlscan']
assert (directory/'posts.jsonl.gz').stat().st_size == summary['bytes']
sums = (directory/'SHA256SUMS').read_text('ascii').splitlines()
for name,line in zip(('posts.jsonl.gz','domains.txt','screenshots.txt.gz'), sums, strict=True):
    digest = hashlib.sha256((directory/name).read_bytes()).hexdigest()
    assert line == f'{digest}  {name}'
    if name == 'posts.jsonl.gz':
        assert digest == summary['sha256']

ids, names, links = set(), set(), set()
months = collections.Counter()
last = None
with gzip.open(directory/'posts.jsonl.gz', 'rt', encoding='ascii') as stream:
    for index, line in enumerate(stream):
        row = json.loads(line)
        assert list(row) == summary['fields']
        if index < len(summary['preview']):
            assert row == summary['preview'][index]
        assert re.fullmatch('[0-9]{15,22}',row['id']) and row['id'] not in ids
        ids.add(row['id'])
        datetime.datetime.strptime(row['created_utc'], '%Y-%m-%dT%H:%M:%SZ')
        key = row['created_utc'], int(row['id'])
        if last:
            assert last > key
        else:
            assert summary['end'] == row['created_utc'][:10]
        last = key
        months[key[0][:7]] += 1
        if row['domain']:
            assert re.fullmatch(r'[a-z0-9][a-z0-9.-]*\.[a-z0-9-]+',row['domain'])
            names.add(row['domain'])
        assert re.fullmatch(r'https://urlscan\.io/result/[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}/',row['urlscan'])
        links.add('https://urlscan.io/screenshots/'+row['urlscan'].split('/')[-2]+'.png')

assert last[0][:10] == summary['start']
assert months == summary['months'] and len(ids) == summary['total']
assert len(names) == summary['domains'] and len(links) == summary['scans']
assert (directory/'domains.txt').read_text('ascii').splitlines() == sorted(names)
with gzip.open(directory/'screenshots.txt.gz','rt',encoding='ascii') as f:
    assert f.read().splitlines() == sorted(links)
with gzip.open(ROOT/'archive'/'screenshots.txt.gz','rt',encoding='ascii') as f:
    old_links = set(f.read().splitlines())
old_names = set((ROOT/'archive'/'domains.txt').read_text('ascii').splitlines())
assert len(links-old_links) == summary['new_scans']
assert len(names-old_names) == summary['new_domains']
print(f'OK. {len(ids):,} alerts, {len(names):,} names, {len(links):,} scans, '
      f'{len(links & old_links):,} shared, {len(links | old_links):,} total distinct scans.')
