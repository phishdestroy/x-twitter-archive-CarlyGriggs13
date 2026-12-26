"""Create an offline, static archive from the unpacked CarlyGriggs13 export."""
import argparse
import collections
import email.utils
import gzip
import hashlib
import json
import re
from datetime import timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HANDLE = 'CarlyGriggs13'
FIELDS = ['id', 'created_utc', 'type', 'domain', 'urlscan', 'text', 'reply_to', 'media_count']
SENSITIVE = re.compile(r'([?&](?:amp;)?(?:password|token|api_key|apikey|secret|access_token|auth|session|sessionid|jwt|signature|private_key)=)[^&#\s]+', re.I)
HOST = re.compile(r'(?<![a-z0-9_.-])((?:[a-z0-9_-]+\[\.\])+(?:xn--[a-z0-9-]+|[a-z]{2,63}))(?![a-z0-9_-])', re.I)
SCAN = re.compile(r'https://urlscan\.io/result/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})/?', re.I)


def read_part(path, name):
    prefix, body = path.read_text(encoding='utf-8-sig').split('=', 1)
    if not re.fullmatch(r'window\.YTD\.' + name + r'\.part\d+', prefix.strip()):
        raise ValueError(f'Unexpected header in {path.name}')
    return json.loads(body.strip().removesuffix(';'))


def record(t):
    key = t['id_str']
    if not re.fullmatch('[0-9]{15,22}', key):
        raise ValueError('Invalid post ID')
    date = email.utils.parsedate_to_datetime(t['created_at']).astimezone(timezone.utc)
    text = SENSITIVE.sub(r'\1[redacted]', t['full_text'])
    reply = t.get('in_reply_to_status_id_str', '')
    kind = 'repost' if text.startswith('RT @') else 'reply' if reply else 'post'
    host = HOST.search(text)
    domain = host[1].lower().replace('[.]', '.') if host else ''
    scan = ''
    for link in t.get('entities', {}).get('urls', []):
        match = SCAN.fullmatch(link.get('expanded_url', ''))
        if match:
            scan = 'https://urlscan.io/result/' + match[1] + '/'
            break
    media = t.get('extended_entities', t.get('entities', {})).get('media', [])
    return [key, date.strftime('%Y-%m-%dT%H:%M:%SZ'), kind, domain, scan, text, reply, len(media)]


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def build(source):
    src = source / 'data'
    if read_part(src/'account.js', 'account')[0]['account']['username'] != HANDLE:
        raise ValueError('Wrong X account')
    headers = [item['tweet']['tweet_id'] for item in read_part(src/'tweet-headers.js', 'tweet_headers')]
    parts = [src/'tweets.js', *sorted(p for p in src.iterdir() if re.fullmatch(r'tweets-part\d+\.js', p.name))]
    rows, restricted = [], []
    seen = set()
    for part in parts:
        print('Reading', part.name, flush=True)
        for item in read_part(part, 'tweets'):
            t = item['tweet']
            if t['id_str'] in seen:
                raise ValueError('Duplicate post')
            seen.add(t['id_str'])
            if t.get('withheld_in_countries'):
                restricted.append(t['withheld_in_countries'])
                continue
            rows.append(record(t))
    if seen != set(headers) or len(headers) != len(seen):
        raise ValueError('Post IDs do not match tweet-headers.js')
    rows.sort(key=lambda row: (row[1], int(row[0])), reverse=True)
    print(len(seen), 'verified;', len(restricted), 'withheld;', len(rows), 'included')
    data = ROOT/'archive'
    data.mkdir(exist_ok=True)
    months = collections.defaultdict(list)
    domains = {}
    for row in rows:
        months[row[1][:7]].append(row)
        if row[3]:
            entry = domains.setdefault(row[3], [0, row[1], row[1]])
            entry[0] += 1
            entry[1] = row[1]
    summary = dict(handle=HANDLE, fields=FIELDS, total=len(rows), withheld=len(restricted),
                   start=rows[-1][1][:10], end=rows[0][1][:10], domains=len(domains),
                   scans=sum(bool(row[4]) for row in rows), hosts=sum(bool(row[3]) for row in rows),
                   redacted=sum('[redacted]' in row[5] for row in rows),
                   types=collections.Counter(row[2] for row in rows),
                   months={key:len(group) for key,group in months.items()})
    with (data/'posts.jsonl.gz').open('wb') as f, gzip.GzipFile(fileobj=f, mode='wb', mtime=0, compresslevel=6) as out:
        for row in rows:
            out.write((encode(dict(zip(FIELDS, row))) + '\n').encode())
    archive = data/'posts.jsonl.gz'
    summary['bytes'] = archive.stat().st_size
    summary['sha256'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    print(summary)
    summary['preview'] = [dict(zip(FIELDS, row)) for row in rows[:20]]
    (data/'manifest.js').write_text('const archive = ' + encode(summary) + ';\n', encoding='utf8', newline='\n')
    (data/'SHA256SUMS').write_text(summary['sha256'] + '  posts.jsonl.gz\n', encoding='ascii', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    build(parser.parse_args().source)
