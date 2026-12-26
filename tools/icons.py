"""Shared bookmark metadata. Run directly with Pillow and Playwright to refresh icon files."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGO = ('<svg viewBox="0 0 36 36" aria-hidden="true">'
        '<path d="M18 2 32 7v10c0 8-8 14-14 17C12 31 4 25 4 17V7Z"/>'
        '<circle cx="21" cy="11" r="3"/><path d="M21 14v6a5 5 0 0 1-10 0v-4l4 3"/></svg>')


def icon_links(prefix):
    return f'''<link rel="icon" href="{prefix}favicon.ico" sizes="16x16 32x32 48x48 64x64">
  <link rel="icon" href="{prefix}assets/favicon-32.png" sizes="32x32" type="image/png">
  <link rel="icon" href="{prefix}assets/mark.svg?v=2" sizes="any" type="image/svg+xml">
  <link rel="apple-touch-icon" sizes="180x180" href="{prefix}assets/apple-touch-icon.png">
  <link rel="manifest" href="{prefix}site.webmanifest">
  <meta name="theme-color" content="#255ff3">
  <meta name="apple-mobile-web-app-title" content="PhishDestroy">'''


def artwork(padding=3, rounded=True):
    width = 36+2*padding
    radius = 10 if rounded else 0
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {width}">'
            f'<rect width="{width}" height="{width}" rx="{radius}" fill="#255ff3"/>'
            f'<g transform="translate({padding} {padding})" fill="none" stroke="white" '
            'stroke-width="2.9" stroke-linejoin="round" stroke-linecap="round">'
            + LOGO.split('>',1)[1].removesuffix('</svg>') + '</g></svg>')


def export():
    import os
    from io import BytesIO
    from PIL import Image
    from playwright.sync_api import sync_playwright

    assets = ROOT/'assets'
    (assets/'mark.svg').write_text(artwork()+'\n', encoding='utf8', newline='\n')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM_EXE"))
        page = browser.new_page(viewport={'width':1024, 'height':1024})

        def raster(svg):
            page.set_content('<style>body{margin:0}svg{display:block;width:100%}</style>'+svg)
            return Image.open(BytesIO(page.screenshot(omit_background=True))).convert('RGBA')

        favicon = raster(artwork())
        tile = raster(artwork(7, False)).convert('RGB')
        masked = raster(artwork(10, False)).convert('RGB')
        browser.close()
    favicon.save(ROOT/'favicon.ico', sizes=[(n,n) for n in (16,32,48,64)])
    for source, file, size in [
        (favicon,'favicon-32',32), (tile,'apple-touch-icon',180), (tile,'icon-192',192),
        (tile,'icon-512',512), (masked,'maskable-512',512)
    ]:
        source.resize((size,size),Image.Resampling.LANCZOS).save(assets/(file+'.png'),optimize=True)


if __name__ == '__main__':
    export()
