"""Make a separate, metadata-only index of @Phish_Destroy's templated public alerts."""
import argparse
from collections import Counter
from datetime import timezone
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import json
from pathlib import Path
import re

from build import ROOT, read_part, encode

HANDLE = 'Phish_Destroy'
DEST = ROOT / 'phish-destroy' / 'archive'
FIELDS = ['id', 'created_utc', 'domain', 'urlscan']
HEAD = re.compile(r'[🚨⛔️🆘\s]*#?phishing alert[⛔️🚨🆘\s]*', re.I)
SCAN = re.compile(r'https?://urlscan\.io/result//?([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})/?', re.I)
HOST = re.compile(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]+)')


def extract(t):
    # Only the alert heading, declared site and existing public report are relevant.
    if (t.get('withheld_in_countries') or t.get('in_reply_to_status_id_str')
            or t.get('in_reply_to_user_id_str') or t.get('in_reply_to_screen_name')
            or t.get('truncated') or not t['entities'].get('media')):
        return None
    lines = t['full_text'].splitlines()
    if len(lines) < 2 or not HEAD.fullmatch(lines[0]):
        return None
    urls = [q.get('expanded_url', '') for q in t['entities'].get('urls', [])]
    scans = {m[1].lower() for url in urls if (m := SCAN.fullmatch(url))}
    if len(scans) != 1:
        return None
    # Never export a path, query, user name or an address found in incidental text.
    second = next((line.strip() for line in lines[1:] if line.strip()), '').lstrip('🌐🔗 ').strip()
    site = re.split(r'[/?:#\s]', re.sub(r'^h(?:tt|xx)ps?://', '', second, flags=re.I), 1)[0]
    name = site.lower().replace('[.]', '.').removesuffix('.')
    if '[.]' not in site or len(name) > 253 or not HOST.fullmatch(name):
        name = ''
    if not re.fullmatch(r'[0-9]{15,22}', t['id_str']):
        raise ValueError('Invalid post ID')
    date = parsedate_to_datetime(t['created_at']).astimezone(timezone.utc)
    return dict(id=t['id_str'], created_utc=date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                domain=name, urlscan='https://urlscan.io/result/'+scans.pop()+'/')


def build(source):
    src = source / 'data'
    if read_part(src/'account.js','account')[0]['account']['username'] != HANDLE:
        raise ValueError('Expected the Phish_Destroy export')
    headers = [r['tweet']['tweet_id'] for r in read_part(src/'tweet-headers.js','tweet_headers')]
    parts = [src/'tweets.js', *sorted(p for p in src.iterdir() if re.fullmatch(r'tweets-part\d+\.js', p.name))]
    rows, seen = [], set()
    for part in parts:
        for item in read_part(part, 'tweets'):
            tweet = item['tweet']
            key = tweet['id_str']
            if key in seen:
                raise ValueError('Duplicate record')
            seen.add(key)
            row = extract(tweet)
            if row:
                rows.append(row)
    if len(headers) != len(seen) or set(headers) != seen:
        raise ValueError('Mismatch between headers and post IDs')
    rows.sort(key=lambda r:(r['created_utc'],int(r['id'])), reverse=True)
    if not rows:
        raise ValueError('No matching alerts')
    scans = {r['urlscan'].split('/')[-2] for r in rows}
    names = {r['domain'] for r in rows if r['domain']}
    previous = ROOT/'archive'
    with gzip.open(previous/'screenshots.txt.gz', 'rt', encoding='ascii') as f:
        original_scans = {line.strip().split('/')[-1].removesuffix('.png') for line in f}
    original_names = set((previous/'domains.txt').read_text(encoding='ascii').splitlines())
    DEST.mkdir(parents=True, exist_ok=True)
    listing = DEST/'posts.jsonl.gz'
    with listing.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=6) as out:
        for row in rows:
            out.write((encode(row)+'\n').encode('ascii'))
    (DEST/'domains.txt').write_text('\n'.join(sorted(names))+'\n', encoding='ascii', newline='\n')
    with (DEST/'screenshots.txt.gz').open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=6) as out:
        for key in sorted(scans):
            out.write(f'https://urlscan.io/screenshots/{key}.png\n'.encode('ascii'))
    sums = {f:hashlib.sha256((DEST/f).read_bytes()).hexdigest()
            for f in ('posts.jsonl.gz','domains.txt','screenshots.txt.gz')}
    (DEST/'SHA256SUMS').write_text(''.join(f'{d}  {f}\n' for f,d in sums.items()), encoding='ascii', newline='\n')
    summary = dict(handle=HANDLE, fields=FIELDS, total=len(rows), domains=len(names),
                   start=rows[-1]['created_utc'][:10], end=rows[0]['created_utc'][:10],
                   scans=len(scans), new_scans=len(scans-original_scans), new_domains=len(names-original_names),
                   bytes=listing.stat().st_size, sha256=sums[listing.name])
    print('Checked', len(seen), 'headers. No domain in', sum(not r['domain'] for r in rows), 'rows')
    print(summary)
    summary['months'] = Counter(r['created_utc'][:7] for r in rows)
    summary['preview'] = rows[:30]
    (DEST/'manifest.js').write_text('const archive = '+encode(summary)+';\n'
        'const gallery = {total: archive.scans, extra: [], notes: {}};\n', encoding='ascii', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    build(parser.parse_args().source)
