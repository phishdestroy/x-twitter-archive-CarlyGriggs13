"""Render both collection pages and discovery files from verified local snapshots."""
import json
import gzip
import hashlib
from datetime import date
from html import escape
from pathlib import Path
from string import Template

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SITE = 'https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/'
REPO = 'https://github.com/phishdestroy/x-twitter-archive-CarlyGriggs13'
ORG = {'@type':'Organization', 'name':'PhishDestroy', 'url':'https://phishdestroy.io/'}
SECTIONS = ['', 'phish-destroy/']
FILES = {
    'posts.jsonl.gz': ('JSONL · gzip', 'application/gzip', 'Records'),
    'domains.txt': ('TXT', 'text/plain', 'Domain names'),
    'domains.csv.zip': ('CSV · ZIP', 'application/zip', 'Domain mentions and dates'),
    'screenshots.txt.gz': ('TXT · gzip', 'application/gzip', 'Screenshot links'),
}
LOGO = '<svg viewBox="0 0 36 36" aria-hidden="true"><path d="M18 2 32 7v10c0 8-8 14-14 17C12 31 4 25 4 17V7Z"/><circle cx="21" cy="11" r="3"/><path d="M21 14v6a5 5 0 0 1-10 0v-4l4 3"/></svg>'
template = Template((TOOLS/'reader.html').read_text(encoding='utf8'))


def save(name, text):
    path = ROOT/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip()+'\n', encoding='utf8', newline='\n')


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2).replace('<', r'\u003c')


def manifest(section):
    line = (ROOT/section/'archive/manifest.js').read_text(encoding='utf8').splitlines()[0]
    return json.loads(line.removeprefix('const archive = ').removesuffix(';'))


def dataset(section):
    a = manifest(section)
    who = '@'+a['handle']
    description = (f"{a['total']:,} phishing alerts posted by {who}. Each record contains the X post ID, "
                   "UTC timestamp, domain where identifiable and urlscan report URL. Post text is excluded."
                   if section else f"{a['total']:,} historical posts, replies and reposts from {who} on X (Twitter), "
                   "including reported domains, UTC timestamps, text and urlscan references.")
    resources = []
    for name, (kind, mime, label) in FILES.items():
        path = ROOT/section/'archive'/name
        if path.is_file():
            resources.append({'@type':'DataDownload', 'name':f'{who} · {label} ({kind})',
                'encodingFormat':mime,'contentSize':f'{path.stat().st_size} bytes',
                'contentUrl':SITE+section+'archive/'+name})
    return {'@type':'Dataset', '@id':SITE+section+'#dataset', 'url':SITE+section,
        'name':'PhishDestroy · '+who+' phishing '+('alert index' if section else 'report archive'),
        'description':description, 'creator':ORG, 'isAccessibleForFree':True, 'inLanguage':'en',
        'temporalCoverage':a['start']+'/'+a['end'], 'distribution':resources,
        'keywords':['phishing reports','domain history','urlscan','Twitter archive'],
        'isPartOf':{'@id':SITE+'data/#catalog'}}


datasets = [dataset(section) for section in SECTIONS]
catalog = {'@context':'https://schema.org','@type':'DataCatalog','@id':SITE+'data/#catalog',
    'name':'PhishDestroy phishing research datasets','url':SITE+'data/', 'creator':ORG,
    'description':'Two historical X collections with downloadable reports, domain lists and links to urlscan screenshots.',
    'dataset':datasets}


def head(prefix, section, title, description, schema):
    url = SITE + section
    title, description = escape(title), escape(description)
    return f'''<meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="referrer" content="no-referrer">
  <title>{title}</title>
  <meta name="description" content="{description}">
  <meta name="robots" content="index,follow,max-image-preview:large">
  <link rel="canonical" href="{url}">
  <link rel="icon" href="{prefix}assets/mark.svg" type="image/svg+xml">
  <link rel="alternate" type="application/ld+json" href="{prefix}datasets.json" title="PhishDestroy data catalog">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="PhishDestroy">
  <meta property="og:url" content="{url}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:image" content="{SITE}assets/archive-share.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="PhishDestroy · Phishing archives from two X accounts">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{SITE}assets/archive-share.png">
  <link rel="stylesheet" href="{prefix}reader.css">
  <script type="application/ld+json">{dump(schema)}</script>'''


def nav(prefix, reader=True):
    actions = '''<button id="theme" type="button" aria-label="Switch theme"><svg><use href="#moon"/></svg></button>
    <button class="solid" id="get"><svg><use href="#download"/></svg> Download<span> data</span></button>''' if reader else f'<a class="solid" href="{prefix}index.html">Search archive</a>'
    about = '<button class="link" id="about">About</button>' if reader else ''
    return f'''<header class="top">
  <nav class="bound" aria-label="Main">
    <a class="brand" href="{prefix}index.html">{LOGO} PhishDestroy</a>
    <div class="navlinks">{about}
      <a href="{prefix}data/index.html">Data guide</a>
      <a class="optional" href="{prefix}web/directory.html">Report index</a>
      <a class="gh" href="{REPO}">GitHub ↗</a>
    </div>
    {actions}
  </nav>
</header>'''


def foot(prefix):
    return f'''<footer class="foot bound"><span>PhishDestroy · Historical reports · Dates in UTC</span>
    <div class="footlinks"><a href="{prefix}data/index.html">Data guide</a>
    <a href="{prefix}web/directory.html">Report index</a><a href="{prefix}datasets.json">JSON-LD</a>
    <a href="{prefix}llms.txt">llms.txt</a><a href="{REPO}">GitHub</a>
    <a href="https://t.me/destroy_phish">Telegram</a><a href="https://x.com/Phish_Destroy">X</a>
    <a href="https://mastodon.social/@phishdestroy">Mastodon</a></div></footer>'''


def landing(section, ds):
    a = manifest(section)
    first, last = [date.fromisoformat(a[k]) for k in ('start','end')]
    scans = a['scans'] if section else json.loads((ROOT/'archive/gallery.js').read_text(encoding='utf8')
        .removeprefix('const gallery = ').strip().removesuffix(';'))['total']
    handle = a['handle']
    prefix = '../' if section else ''
    if section:
        title = 'Phishing alerts from @Phish_Destroy | PhishDestroy'
        desc = 'Search 36,414 PhishDestroy alerts from 2021 to 2025 by date, domain or urlscan ID. Download the scan index and 32,740 domain names.'
        headline = 'Phishing alerts.'
        subhead = 'See the scans.'
        lede = 'Find the screenshot behind an alert from <strong>@Phish_Destroy</strong>. Search by domain, post ID or urlscan report.'
        limitations = 'Only original, standard alert posts with a media attachment and one identifiable scan are included. We omitted text, usernames mentioned in posts and original media. A blank domain means the name could not be extracted reliably.'
        unit = 'alerts'
        accounts = '<a id="collection" href="../index.html">@CarlyGriggs13</a><strong aria-current="page">@Phish_Destroy</strong>'
    else:
        title = 'Phishing report archive on X | PhishDestroy'
        desc = 'Search 163,921 historical X posts from @CarlyGriggs13. Browse urlscan screenshots, trace domain mentions and download the data in TXT, CSV or JSONL.'
        headline = 'Phishing reports.'
        subhead = 'See what we saw.'
        lede = 'Search the <strong>@CarlyGriggs13</strong> Twitter archive. Find a domain, read the original warning and open its urlscan report.'
        limitations = 'The gallery groups repeated reports by scan ID and includes 267 extra references from post text and earlier collections. We excluded 37 withheld records. Public mentions and shortened links remain in the text.'
        unit = 'records'
        accounts = '<strong aria-current="page">@CarlyGriggs13</strong><a id="collection" href="phish-destroy/index.html">@Phish_Destroy</a>'
    peak = max(a['months'],key=a['months'].get)
    peak_label = date.fromisoformat(peak+'-01').strftime('%b %Y') + f" · {a['months'][peak]:,}"
    span = (last.year-first.year)*12 + last.month-first.month
    def month_at(offset):
        year, month = divmod(first.month-1 + round(span*offset/3),12)
        return date(first.year+year, month+1, 1).strftime('%b %Y')
    years = [month_at(i) for i in range(4)]
    examples = []
    for r in a['preview']:
        if r['urlscan']:
            name = escape(r['domain'].replace('.','[.]') or 'Scan '+r['urlscan'].split('/')[-2][:8])
            examples.append(f'<li><time datetime="{r["created_utc"]}">{r["created_utc"][:10]}</time> · '
                            f'<a href="{r["urlscan"]}">{name} · urlscan report</a> · '
                            f'<a href="https://x.com/{handle}/status/{r["id"]}">X post {r["id"]}</a></li>')
    links = []
    for item in ds['distribution']:
        name = item['contentUrl'].split('/')[-1]
        kind, _, label = FILES[name]
        id_attr = {'posts.jsonl.gz':' id="raw"','domains.txt':' id="hostnames"'}.get(name,'')
        file_name = ('Phish_Destroy-' if section else '')+name
        size = (ROOT/section/'archive'/name).stat().st_size/1e6
        links.append(f'<a class="solid"{id_attr} href="archive/{name}" download="{file_name}">{label} · {kind} · {size:.1f} MB</a>')
    summary = f"{first:%d %b %Y} to {last:%d %b %Y} UTC · "+ds['description']
    resources = f'<a href="{prefix}data/index.html">Compare both datasets</a><a href="archive/domains.txt">Domain list</a><a href="archive/posts.jsonl.gz">Download JSONL</a><a href="archive/SHA256SUMS">Checksums</a>'
    home = template.substitute(head=head(prefix,section,title,desc,{'@context':'https://schema.org',**ds}),
        navigation=nav(prefix), accounts=accounts, prefix=prefix, headline=headline, subhead=subhead,
        lede=lede,unit=unit, unit_label='Alerts' if section else 'Records',post_label='Alerts' if section else 'Posts',
        total=f"{a['total']:,}",domains=f"{a['domains']:,}",scans=f'{scans:,}',peak=peak_label,
        years=''.join(f'<span>{v}</span>' for v in years),count_label=f'{scans:,} screenshots',
        handle=handle,summary=summary,limitations=limitations,resources=resources,
        extra_script='' if section else '<script defer src="archive/gallery.js"></script>',
        examples='<ul class="samples">'+''.join(examples[:6])+'</ul>',
        story=(TOOLS/('story-alerts.html' if section else 'story-archive.html')).read_text(encoding='utf8').strip(),
        download_note='These files contain historical observations. Check current evidence before blocking a domain.',
        raw=links[0],other_files='\n  '.join(links[1:]),footer=foot(prefix))
    save(section+'index.html',home)
    if not section:
        save('web/index.html',home.replace('<head>', '<head>\n  <base href="../">'))


for section, ds in zip(SECTIONS, datasets):
    landing(section, ds)
save('datasets.json',dump(catalog))
save('assets/mark.svg',LOGO.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="white" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" ').replace('<path','<rect width="36" height="36" rx="9" fill="#255ff3" stroke="none"/><path'))



names = set().union(*((ROOT/section/'archive/domains.txt').read_text('ascii').splitlines() for section in SECTIONS))
combined = ROOT/'data/domains.txt.gz'
combined.parent.mkdir(exist_ok=True)
with combined.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as z:
    z.write(('\n'.join(sorted(names))+'\n').encode('ascii'))
save('data/SHA256SUMS',hashlib.sha256(combined.read_bytes()).hexdigest()+'  domains.txt.gz')


def article(section, title, desc, content, schema):
    meta = head('../', section, title+' | PhishDestroy', desc, schema)
    name = section + 'index.html' if section.endswith('/') else section
    save(name, f'''<!doctype html>
<html lang="en"><head>
  {meta}
</head><body>
{nav('../',False)}
<main class="bound research">
  {content}
</main>
{foot('../')}
</body></html>''')


pages = sorted((ROOT/'web').glob('page[0-9]*.html'), key=lambda p: int(p.stem[4:]))
links = [SITE, SITE+'phish-destroy/', SITE+'data/', SITE+'web/directory.html']
links += [SITE+'web/'+p.name for p in pages]
save('sitemap.xml','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+
     ''.join(f'<url><loc>{url}</loc></url>\n' for url in links)+'</urlset>')
groups = []
for i in range(0,len(pages),100):
    group = pages[i:i+100]
    items = ''.join(f'<a href="{p.name}">{p.stem[4:]}</a>' for p in group)
    opened = ' open' if i == 0 else ''
    groups.append(f'<details{opened}><summary>Pages {i+1}–{i+len(group)}</summary><div class="range-links">{items}</div></details>')

article('web/directory.html', 'Phishing report index for @CarlyGriggs13',
        'Browse all numbered pages of the PhishDestroy screenshot archive. Each entry links to its original urlscan report.',
        f'''<div class="eyebrow">@CarlyGriggs13 · Static gallery</div>
  <h1>Report <span>index</span></h1>
  <p>Browse {len(pages):,} pages without running the search application. We kept the original page numbers so older citations still work. Use the <a href="../index.html">search page</a> for chronological sorting and domain filters.</p>
  <section><h2>Choose a page</h2>{''.join(groups)}</section>''',
        {'@context':'https://schema.org','@type':'CollectionPage','url':SITE+'web/directory.html',
         'name':'PhishDestroy report index','about':{'@id':SITE+'#dataset'}})

notes = [
    'This collection includes replies and reposts. We excluded 37 withheld records. The gallery also preserves 267 scan references from text and older collections. The CSV groups mentions by domain.',
    'We kept original alerts with the standard phishing alert heading, attached media and one identifiable scan. We excluded replies, reposts, private correspondence and free text. In 204 alerts the domain field is empty.'
]
limitations = 'These are historical reports. A mention does not establish who controls a domain today. Check current evidence before taking action. Screenshots are served by urlscan and may become unavailable.'
intro = 'Across both collections there are 190,399 distinct urlscan reports and 165,720 distinct domain names. The collections share 847 scan IDs. Count each scan ID once when combining the galleries.'
fields = 'Read id as a string to preserve every digit. created_utc is the post time in UTC. domain is the name extracted from the post, when available. urlscan links to the scan result. Only the full archive includes type, text, reply_to and media_count.'
dates = 'First and last mention dates refer to posts. They do not tell you when a domain was registered. Only one repost explicitly supplies a registrar and registration date. We have not independently verified that claim.'
citation = 'Credit PhishDestroy and the source account. Include the post ID, UTC date, urlscan report URL and access date. For bulk analyses, also record the file name and SHA-256 digest.'
md = ['# PhishDestroy | Phishing report archives', '', '> '+intro, '', limitations, '',
      f'- [Combined unique domains, gzip]({SITE}data/domains.txt.gz)', f'- [Field guide]({SITE}data/)',f'- [DataCatalog and Dataset metadata]({SITE}datasets.json)',
      f'- [Static report index]({SITE}web/directory.html)',f'- [Source and methodology]({REPO})']
blocks = []
for section, ds, note in zip(SECTIONS,datasets,notes):
    a = manifest(section)
    account = '@'+a['handle']
    info = f"{a['start']} to {a['end']} UTC · {a['domains']:,} domain names"
    md.extend(['','## '+account,'',ds['description'],info,'',note,'',f'- [Search {account}]({ds["url"]})'])
    items = []
    for d in ds['distribution']:
        name = d['contentUrl'].split('/')[-1]
        md.append(f'- [{name}]({d["contentUrl"]})')
        items.append(f'<a href="../{section}archive/{name}" download>{name}</a>')
    items.append(f'<a href="../{section}archive/SHA256SUMS">Checksums</a>')
    md.append(f'- [SHA-256]({SITE}{section}archive/SHA256SUMS)')
    blocks.append(f'''<section><div class="eyebrow">{info}</div>
    <h2><a href="../{section}index.html">{account} ↗</a></h2>
    <p>{ds['description']}</p><p>{note}</p>
    <div class="resource-links">{''.join(items)}</div></section>''')
md.extend(['','## Fields','',fields,'',dates,'','## Citation','',citation])
save('llms.txt','\n'.join(md))
article('data/', 'Phishing datasets and download guide',
        'Download two PhishDestroy X datasets with domains, dates and urlscan IDs. Compare coverage, read field definitions and cite the source records.',
        f'''<div class="eyebrow">Research data · X / Twitter</div>
  <h1>Phishing datasets<br><span>and download guide</span></h1>
  <p>{intro}</p><p>{limitations}</p>
  <div class="resource-links"><a href="domains.txt.gz" download>Both accounts · {len(names):,} domains · TXT.gz · {combined.stat().st_size/1e6:.1f} MB</a><a href="SHA256SUMS">Checksum</a></div>
  {''.join(blocks)}
  <section><h2>Working with the data</h2>
    <details open><summary>How do I read the records?</summary>
      <p>Decompress posts.jsonl.gz and parse each line as one JSON object. {fields}</p></details>
    <details><summary>Where are the registration dates?</summary><p>{dates}</p></details>
    <details><summary>How do I cite an observation?</summary><p>{citation}</p></details>
    <details><summary>Can I export my search results?</summary><p>Choose a collection, enter a domain or a scan ID and select Export. CSV, TXT, JSON and JSONL include all matching pages.</p></details>
    <div class="resource-links"><a href="../datasets.json">JSON-LD catalog</a><a href="../llms.txt">Plain text guide</a><a href="{REPO}">Build scripts and methodology</a></div>
  </section>''',catalog)
