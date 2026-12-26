"""Collect unique report references from the published snapshot and older collections."""
import hashlib
import io
import zipfile
import csv
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UUID = r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}'
SCAN = re.compile(r'https://urlscan\.io/(?:result|screenshots)/(' + UUID + ')', re.I)
HOST = re.compile(r'(?:[a-z0-9_-]+\[\.\])+(?:xn--[a-z0-9-]+|[a-z]{2,63})\b', re.I)
known, extra, domains, notes = set(), {}, {}, {}
text_links = {}
with gzip.open(ROOT/'archive/posts.jsonl.gz', 'rt', encoding='utf8') as source:
    for line in source:
        r = json.loads(line)
        if r['urlscan']:
            known.add(r['urlscan'].split('/')[-2])
        if 'urlscan.io/' in r['text']:
            for key in SCAN.findall(r['text']):
                text_links[key] = r['domain']
        if r['domain']:
            name = r['domain']
            entry = domains.setdefault(name, [0,r['created_utc'],r['created_utc']])
            entry[0] += 1
            entry[1] = r['created_utc']
            reg = re.search(r'^Registrar:\s*([^\r\n]+)', r['text'], re.M)
            registered = re.search(r'^Registered:\s*(\d{4}-\d{2}-\d{2}T\d\d:\d\d:\d\dZ)', r['text'], re.M)
            if reg and registered and 'Domain: '+name.replace('.', '[.]') in r['text']:
                notes.setdefault(name,[reg[1],registered[1],r['id']])
for key, name in text_links.items():
    if key not in known:
        extra[key] = name
old = (ROOT/'tweets_with_screenshots.txt').read_text(encoding='utf8')
for section in re.split(r'\n\s*\n',old):
    for key in SCAN.findall(section):
        if key not in known and key not in extra:
            host = HOST.search(section)
            extra[key] = host[0].replace('[.]','.').lower() if host and len(set(SCAN.findall(section)))==1 else ''
for path in [ROOT/'CarlyGriggs13_tweets.csv', ROOT/'tweetfeed', *sorted((ROOT/'web').glob('*.html'))]:
    for key in SCAN.findall(path.read_text(encoding='utf8')):
        if key not in known:
            extra.setdefault(key,'')
assert len(known)==155015 and not known.intersection(extra)
assert all(re.fullmatch(UUID,k) for k in known | set(extra))
out = dict(total=len(known)+len(extra), extra=list(extra.items()), notes=notes)
(ROOT/'archive/gallery.js').write_text('const gallery = '+json.dumps(out, ensure_ascii=False, separators=(',',':'))+';\n',encoding='utf8',newline='\n')
print('Unique reports',out['total'],'additional references',len(extra),'domain data',len(domains),len(notes))
print('Unmatched legacy names',sum(not x for x in extra.values()))


def write_downloads():
    directory = ROOT/'archive'
    names = sorted(domains)
    (directory/'domains.txt').write_text('\n'.join(names) + '\n', encoding='ascii', newline='\n')
    fields = ['domain', 'records', 'first_mention_utc', 'last_mention_utc',
              'registrar_as_posted', 'registered_utc_as_posted', 'source_post_id']

    def cell(value):
        if isinstance(value, str) and (value.lstrip().startswith(('=', '+', '-', '@'))
                                       or re.fullmatch(r'\d{15,}', value)):
            return "'" + value
        return value

    with zipfile.ZipFile(directory/'domains.csv.zip', 'w') as container:
        info = zipfile.ZipInfo('domains.csv')
        info.compress_type = zipfile.ZIP_DEFLATED
        with container.open(info, 'w') as raw, io.TextIOWrapper(raw, encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
            writer.writerow(fields)
            for name in names:
                row = [name, *domains[name], *notes.get(name, ['', '', ''])]
                writer.writerow(map(cell, row))

    with (directory/'screenshots.txt.gz').open('wb') as raw, gzip.GzipFile(
            filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=6) as stream:
        for key in sorted(known | set(extra)):
            stream.write(f'https://urlscan.io/screenshots/{key}.png\n'.encode('ascii'))

    files = ['posts.jsonl.gz', 'domains.txt', 'domains.csv.zip', 'screenshots.txt.gz']
    with (directory/'SHA256SUMS').open('w', encoding='ascii', newline='\n') as sums:
        for name in files:
            digest = hashlib.sha256((directory/name).read_bytes()).hexdigest()
            sums.write(f'{digest}  {name}\n')


write_downloads()
