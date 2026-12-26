"""Check the static publication, including discovery without JavaScript."""
import gzip
import hashlib
import json
from pathlib import Path
from icons import icon_links
import re
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/'


def read(name):
    return (ROOT/name).read_text(encoding='utf8')


def file_at(url):
    assert url.startswith(SITE), url
    path = ROOT/url[len(SITE):]
    if path.is_dir():
        path = path/'index.html'
    assert path.is_file(), url
    return path


def metadata(html):
    raw, = re.findall(r'<script type="application/ld\+json">(.+?)</script>', html, re.S)
    return json.loads(raw)


catalog = json.loads(read('datasets.json'))
assert catalog == metadata(read('data/index.html'))
assert len(catalog['dataset']) == 2
names, scans = set(), set()
for ds in catalog['dataset']:
    path = file_at(ds['url'])
    html = path.read_text(encoding='utf8')
    assert metadata(html) == {'@context':catalog['@context'], **ds}
    assert html.count(' · urlscan report</a>') == 6
    names.update((path.parent/'archive/domains.txt').read_text('ascii').splitlines())
    with gzip.open(path.parent/'archive/screenshots.txt.gz', 'rt', encoding='ascii') as f:
        scans.update(f.read().splitlines())
    for d in ds['distribution']:
        f = file_at(d['contentUrl'])
        assert d['contentSize'] == f'{f.stat().st_size} bytes'
        assert d['contentUrl'] in read('llms.txt')
assert len(names) == 165720 and len(scans) == 190399
with gzip.open(ROOT/'data/domains.txt.gz', 'rt', encoding='ascii') as f:
    assert f.read().splitlines() == sorted(names)
assert hashlib.sha256((ROOT/'data/domains.txt.gz').read_bytes()).hexdigest() == read('data/SHA256SUMS').split()[0]
assert (ROOT/'assets/archive-share.png').read_bytes()[16:24] == bytes.fromhex('000004b000000276')
urls = [loc.text for loc in ElementTree.parse(ROOT/'sitemap.xml').iterfind('.//{*}loc')]
assert len(set(urls)) == len(urls) == 2599
pages = re.findall(r'href="(page\d+\.html)"',read('web/directory.html'))
assert pages == [f'page{i}.html' for i in range(1,2596)]
assert set(urls) == {SITE,SITE+'phish-destroy/',SITE+'data/',SITE+'web/directory.html'} | {SITE+'web/'+p for p in pages}
manifest = json.loads(read('site.webmanifest'))
assert manifest['scope'] == './' and manifest['start_url'] == './'
assert read('assets/mark.svg').count('<rect ') == 1
assert (ROOT/'favicon.ico').read_bytes()[:6] == bytes.fromhex('000001000400')
for icon in manifest['icons'] + [
        {'src':'assets/apple-touch-icon.png','sizes':'180x180'},
        {'src':'assets/favicon-32.png','sizes':'32x32'}]:
    size = int(icon['sizes'].split('x')[0])
    image = (ROOT/icon['src']).read_bytes()
    assert image[16:24] == size.to_bytes(4,'big')*2
assert icon_links('') in read('web/index.html')
for url in urls:
    text = file_at(url).read_text(encoding='utf8')
    assert icon_links("" if url == SITE else "../") in text, url
    assert text.count('<h1') == 1 and '<title>' in text and '<meta name="description"' in text, url
    assert re.findall(r'<link rel="canonical" href="(.*?)"', text) == [url], url
print(f'OK. {len(urls):,} canonical pages, {len(scans):,} scans, {len(names):,} names and 2 datasets.')
