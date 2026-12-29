#!/usr/bin/env python3
"""Write link-preview (Open Graph) tags into every page, plus sitemap.xml.

Titles and descriptions come from each page's own <title> and description.
Pages marked noindex (redirects) are left out. Run this after adding a page
or changing its title or description:

    python3 tools/seo.py          # update every page and sitemap.xml
    python3 tools/seo.py --check  # exit 1 if anything is out of date
"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = 'https://jollytiki.com/'
IMAGE = SITE + 'img/preview.png'  # 1200 x 630

TITLE = re.compile(r'<title>(.*?)</title>', re.S)
DESC = re.compile(r'<meta name="description" content="([^"]*)">\n')
OLD = re.compile(r'<link rel="canonical"[^>]*>\n|<meta (?:property="og:|name="twitter:)[^>]*>\n')


def tags(name, url, title, desc):
    kind = 'article' if name.startswith('notes/') else 'website'
    return ''.join(line + '\n' for line in [
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:type" content="{kind}">',
        '<meta property="og:site_name" content="Jolly Tiki">',
        f'<meta property="og:title" content="{title}">',
        f'<meta property="og:description" content="{desc}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{IMAGE}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:alt" content="Jolly Tiki: survey tools and field notes">',
        '<meta name="twitter:card" content="summary_large_image">',
    ])


def main():
    check = '--check' in sys.argv
    names = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '*.html'],
                           cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    stale, urls = [], []

    def save(path, new):
        old = path.read_text(encoding='utf-8') if path.exists() else None
        if new != old:
            stale.append(str(path.relative_to(ROOT)))
            if not check:
                path.write_text(new, encoding='utf-8')

    for name in sorted(names, key=lambda n: (n != 'index.html', n)):
        path = ROOT / name
        html = path.read_text(encoding='utf-8')
        if re.search(r'<meta name="robots" content="[^"]*noindex', html):
            continue
        body = OLD.sub('', html)
        title, desc = TITLE.search(body), DESC.search(body)
        if not title or not desc:
            sys.exit(f'{name}: needs a <title> and a <meta name="description">')
        url = SITE if name == 'index.html' else SITE + name
        urls.append(url)
        text = re.sub(r' \| Jolly Tiki$', '', title[1].strip()).replace('"', '&quot;')
        save(path, body[:desc.end()] + tags(name, url, text, desc[1]) + body[desc.end():])

    save(ROOT / 'sitemap.xml',
         '<?xml version="1.0" encoding="UTF-8"?>\n'
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
         + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')

    if check and stale:
        print('Out of date: ' + ', '.join(stale) + '\nRun: python3 tools/seo.py', file=sys.stderr)
        return 1
    print(f'{len(urls)} pages in the sitemap, {0 if check else len(stale)} files updated.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
