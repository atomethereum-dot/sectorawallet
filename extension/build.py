#!/usr/bin/env python3
"""Builds the Sectora Wallet Chrome extension (Manifest V3) from the same index.html that serves getsectora.app.

    python3 extension/build.py          -> extension/dist/sectora-wallet/ and extension/dist/sectora-wallet-<version>.zip

Chrome extensions cannot run code written inside the HTML, so every inline <script> is moved to its own file.
The Content Security Policy moves from the <meta> tag to manifest.json, without 'unsafe-inline' for scripts."""
import json, os, re, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'dist', 'sectora-wallet')
TEST = '--test' in sys.argv   # solo para pruebas locales: expone el estado de la app a las pruebas automaticas


def main():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">\n?', html)
    assert m, 'CSP meta not found'
    web_csp = m.group(1)
    html = html.replace(m.group(0), '')
    # cosas solo de la web: manifest de la app web y pantallas de arranque de iPhone
    html = re.sub(r'<link rel="(manifest|apple-touch-startup-image|apple-touch-icon)"[^>]*>\n?', '', html)
    # cada <script> sin src pasa a su propio archivo
    os.makedirs(OUT, exist_ok=True)
    shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'js'))
    n = 0

    def move(mm):
        nonlocal n
        code = mm.group(1)
        if TEST and '(async function start() { try {' in code:
            code = code.replace('(async function start() { try {', open(os.path.join(HERE, 'test-hook.js'), encoding='utf-8').read().strip() + '\n(async function start() { try {', 1)
        n += 1
        name = f'js/page-{n}.js'
        open(os.path.join(OUT, name), 'w', encoding='utf-8').write(code)
        return f'<script src="{name}"></script>'

    html = re.sub(r'<script>(.*?)</script>', move, html, flags=re.S)
    assert '<script>' not in html
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(html)

    # politica de seguridad de la extension: la de la web, sin 'unsafe-inline' para scripts
    d = {}
    for part in web_csp.split(';'):
        part = part.strip()
        if part:
            k, *v = part.split()
            d[k] = v
    d['script-src'] = ["'self'"]
    d['worker-src'] = ["'self'"]
    d['object-src'] = ["'none'"]
    d.pop('upgrade-insecure-requests', None)
    csp = '; '.join(' '.join([k] + v) for k, v in d.items())

    man = open(os.path.join(HERE, 'manifest.template.json'), encoding='utf-8').read().replace('__CSP__', csp)
    man_j = json.loads(man)
    open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(man_j, indent=2, ensure_ascii=False) + '\n')

    for f in ['ethers.umd.min.js', 'wc.js', 'jsqr.js', 'background.js']:
        shutil.copy(os.path.join(HERE if f == 'background.js' else ROOT, f), os.path.join(OUT, f))
    for d_ in ['i18n', 'tokens']:
        shutil.copytree(os.path.join(ROOT, d_), os.path.join(OUT, d_))
    shutil.copytree(os.path.join(HERE, 'icons'), os.path.join(OUT, 'icons'))
    for f in ['wc-license.md']:
        if os.path.exists(os.path.join(ROOT, f)):
            shutil.copy(os.path.join(ROOT, f), os.path.join(OUT, f))

    zp = os.path.join(HERE, 'dist', f"sectora-wallet-{man_j['version']}{'-test' if TEST else ''}.zip")
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, _, files in sorted(os.walk(OUT)):
            for f in sorted(files):
                p = os.path.join(base, f)
                z.write(p, os.path.relpath(p, OUT))
    print(f'{n} scripts moved to files · {OUT} · {zp}')


main()
