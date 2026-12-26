"""Rebuild permanent, linkable HTML pages from the previous public snapshot and new records."""
import gzip
import io
import json
import re
import subprocess
import zipfile
from html import escape, unescape
from pathlib import Path
from icons import icon_links

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'web'
SITE='https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/'
UUID=r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}'
SCAN=re.compile(r'urlscan\.io/(?:result|screenshots)/('+UUID+')')
TAG=re.compile(r'(?<!\w)[#@]\w+')
old=zipfile.ZipFile(io.BytesIO(subprocess.check_output(
    ['git','archive','--format=zip','87cca1ee19f1d5df3257008ed59d2121af2e6a01','web'],cwd=ROOT)))
meta=json.loads((ROOT/'archive/gallery.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
extra=dict(meta['extra'])
scans={}
with gzip.open(ROOT/'archive/posts.jsonl.gz','rt',encoding='utf8') as src:
    for line in src:
        r=json.loads(line)
        if r['urlscan']:
            scans.setdefault(r['urlscan'].split('/')[-2],r)
known=set(scans)|set(extra)
assert len(known)==meta['total']
groups=[]
used=set()
for n in range(1,1610):
    text=old.read('web/'+('index' if n==1 else f'page{n}')+'.html').decode()
    cards=[]
    for section in text.split('<h3 ')[1:]:
        cid=re.search(r'ID: (\d+)',section)[1]
        keys=SCAN.findall(section)
        key=keys[0] if keys else ''
        if key:
            assert key in known
            used.add(key)
        title=unescape(section.split('</h3>')[0].split('>',1)[1])
        host=re.search(r'https?://([\w.-]+)',title)
        tags=re.findall(r'<span [^>]*>([#@]\w+)</span>',section)
        cards.append((key,cid,host[1] if host else '',tags))
    groups.append(cards)
assert sum(map(len,groups))==80405
more=[(key,'','',[]) for key in [*scans,*extra] if key not in used]
groups.extend(more[i:i+80] for i in range(0,len(more),80))
count=len(groups)
print('Preserved',len(used),'reports. Added',len(more),'on',count,'total pages.',flush=True)


def card(key,cid,host,tags):
    r=scans.get(key,{})
    domain=r.get('domain') or host or extra.get(key) or ''
    title=escape(domain.replace('.','[.]') or ('Scan '+key[:8] if key else 'Archive record '+cid))
    tokens=list(dict.fromkeys(tags+TAG.findall(r.get('text',''))))
    date=r.get('created_utc','')[:10]
    ident='Archive ID '+cid if cid else 'X ID '+r['id'] if r else 'Additional reference'
    heading=f'<h2>{title}</h2><small>{ident} · {date or "Date unknown"}</small>'
    image=(f'<a href="https://urlscan.io/result/{key}/" target="_blank" rel="noopener noreferrer">'
           f'<img loading="lazy" alt="Snapshot of {title}" src="https://urlscan.io/screenshots/{key}.png"></a>') if key else ''
    labels=' '.join(escape(t) for t in tokens)
    if key:
        foot=f'<a href="../index.html#view=gallery&amp;q={key}">View in gallery ↗</a>'
    else:
        foot='<small>No scan reference</small>'
    return f'<article>{heading}{image}<p>{labels}</p>{foot}</article>\n'


def navigation(n):
    links=[]
    for i in sorted({1,count,*range(max(1,n-3),min(count,n+3)+1)}):
        links.append(f'<b>{i}</b>' if i==n else f'<a href="page{i}.html">{i}</a>')
    return '<div class="pagination">'+' '.join(links)+'</div>'


sitemap=[SITE, SITE+'phish-destroy/', SITE+'data/', SITE+'web/directory.html']
for n,rows in enumerate(groups,1):
    name=f'page{n}.html'
    canonical=SITE+'web/'+name
    sitemap.append(canonical)
    body=''.join(card(*row) for row in rows)
    preview=', '.join(re.findall(r'<h2>([^<]+)</h2>',body)[:3])
    nav=navigation(n)
    page=f'''<!doctype html>
<html lang="en" data-theme="night"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PhishDestroy · Phishing reports {n} · {preview[:66]}</title>
<meta name="description" content="Archive page {n}. Historical reports including {preview[:130]}.">
<meta name="referrer" content="no-referrer"><link rel="canonical" href="{canonical}">
{icon_links("../")}
<link rel="stylesheet" href="../reader.css"><link rel="stylesheet" href="pages.css"><script defer src="pages.js"></script></head>
<body><header><nav class="bound"><a class="brand" href="../index.html">PhishDestroy</a><a href="../index.html#view=domains">Domains</a><a href="../index.html#view=posts">Posts</a><a href="../index.html">Search &amp; export ↗</a></nav></header>
<main class="bound"><h1>Report archive · {n} / {count}</h1>{nav}<section>{body}</section>{nav}</main></body></html>'''
    (WEB/name).write_text(page,encoding='utf8',newline='\n')
(ROOT/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+
    ''.join(f'<url><loc>{url}</loc></url>\n' for url in sitemap)+'</urlset>\n',encoding='utf8',newline='\n')
home=(ROOT/'index.html').read_text(encoding='utf8')
home=home.replace('<head>','<head>\n  <base href="../">')
(WEB/'index.html').write_text(home,encoding='utf8',newline='\n')
print('Page bytes',sum(f.stat().st_size for f in WEB.glob('*.html')))
