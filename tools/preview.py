"""Loopback-only reader. Never expose the unpacked export as a document root."""
import argparse
import gzip
import json
import mimetypes
import re
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FILES = {'index.html','reader.js','reader.css','archive/manifest.js','archive/gallery.js',
         'archive/domains.txt','archive/domains.csv.zip','archive/screenshots.txt.gz',
         'archive/posts.jsonl.gz','archive/SHA256SUMS','web/index.html','web/pages.css','web/pages.js','sitemap.xml'}
FILES.update({'data/index.html','data/domains.txt.gz','data/SHA256SUMS','web/directory.html','assets/archive-share.png',
              'assets/mark.svg','datasets.json','llms.txt','favicon.ico','site.webmanifest',
              'assets/favicon-32.png','assets/apple-touch-icon.png','assets/icon-192.png',
              'assets/icon-512.png','assets/maskable-512.png'})
FILES.update('phish-destroy/'+name for name in (
    'index.html','archive/manifest.js','archive/posts.jsonl.gz','archive/domains.txt',
    'archive/screenshots.txt.gz','archive/SHA256SUMS'))
attachments = {}


class Reader(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path[1:] or 'index.html'
        if path == 'data/':
            path = 'data/index.html'
        elif path == 'web/':
            path = 'web/index.html'
        elif path == 'phish-destroy/':
            path = 'phish-destroy/index.html'
        if path in FILES or re.fullmatch(r'web/page\d{1,5}\.html', path):
            target = ROOT / path
        elif path.startswith('attachment/'):
            target = attachments.get(path[11:])
        else:
            target = None
        if not target or not target.is_file() or target.is_symlink():
            self.send_error(404)
            return
        mime = 'application/gzip' if target.suffix == '.gz' else mimetypes.guess_type(target)[0]
        if target.suffix == '.webmanifest':
            mime = 'application/manifest+json'
        self.send_response(200)
        self.send_header('Content-Type', mime or 'application/octet-stream')
        self.send_header('Content-Length', str(target.stat().st_size))
        self.send_header('Cache-Control','no-cache')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        with target.open('rb') as f:
            shutil.copyfileobj(f,self.wfile)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--export',type=Path)
    parser.add_argument('--port',type=int,default=18746)
    args = parser.parse_args()
    if args.export:
        ids = set()
        with gzip.open(ROOT/'archive/posts.jsonl.gz','rt',encoding='utf8') as f:
            for line in f:
                r=json.loads(line)
                if r['urlscan'] and r['type']=='post' and r['media_count']==1:
                    ids.add(r['id'])
        for f in (args.export/'data'/'tweets_media').iterdir():
            post=f.name.split('-')[0]
            if post in ids and f.suffix.lower() in {'.jpg','.png','.jpeg'}:
                attachments[post]=f
    ThreadingHTTPServer(('127.0.0.1',args.port),Reader).serve_forever()
