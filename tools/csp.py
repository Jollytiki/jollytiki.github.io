#!/usr/bin/env python3
"""Write a Content-Security-Policy <meta> tag into every HTML page.

Each page's inline <script> blocks are allowed by their SHA-256 hash, so any
script that didn't come from the page itself (an injected one) is blocked.
Run this after editing a page's inline script:

    python3 tools/csp.py          # update every page
    python3 tools/csp.py --check  # exit 1 if a page is out of date (CI runs this)
"""
import base64, hashlib, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Google Fonts for type, GoatCounter for the visit counter. Nothing else loads from off the site.
POLICY = [
    "default-src 'self'",
    "script-src 'self' {hashes} https://gc.zgo.at",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src https://fonts.gstatic.com",
    "img-src 'self' data: https://jollytiki.goatcounter.com",
    "connect-src https://jollytiki.goatcounter.com",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'none'",
]
SCRIPT = re.compile(r'<script(\s[^>]*)?>(.*?)</script>', re.S | re.I)
META = re.compile(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n?', re.I)
CHARSET = re.compile(r'<meta charset="[^"]*">\n', re.I)


def policy_for(html):
    hashes = []
    for attrs, body in SCRIPT.findall(html):
        attrs = attrs or ''
        if re.search(r'\bsrc\s*=', attrs):
            continue
        t = re.search(r'\btype\s*=\s*"([^"]*)"', attrs)
        if t and t.group(1).lower() not in ('', 'text/javascript', 'module'):
            continue  # data blocks such as application/ld+json never run
        digest = base64.b64encode(hashlib.sha256(body.encode('utf-8')).digest()).decode()
        hashes.append("'sha256-%s'" % digest)
    return '; '.join(POLICY).replace('{hashes}', ' '.join(hashes)).replace('  ', ' ')


def main():
    check = '--check' in sys.argv
    files = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '*.html'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    stale = []
    for name in files:
        path = ROOT / name
        html = path.read_text(encoding='utf-8')
        tag = '<meta http-equiv="Content-Security-Policy" content="%s">\n' % policy_for(html)
        stripped = META.sub('', html)
        m = CHARSET.search(stripped)
        if not m:
            print('%s: no <meta charset> to put the policy after' % name, file=sys.stderr)
            stale.append(name)
            continue
        new = stripped[:m.end()] + tag + stripped[m.end():]
        if new != html:
            stale.append(name)
            if not check:
                path.write_text(new, encoding='utf-8')
    if check and stale:
        print('Content-Security-Policy is out of date in: ' + ', '.join(stale), file=sys.stderr)
        print('Run: python3 tools/csp.py', file=sys.stderr)
        return 1
    if not check:
        print('Updated %d of %d pages.' % (len(stale), len(files)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
