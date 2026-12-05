"""Assemble site/index.html from src/index.src.html.

Fills in the exercise manifest and the map of model files. Outside Claude the page loads each
model from site/glb/<slug>.glb and keeps your records in the browser (localStorage).

Usage: python3 tools/make_page.py [--test-hook] [--assets artifact/asset-urls.json] [--glb64]
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'src', 'index.src.html'), encoding='utf-8').read()
manifest = json.load(open(os.path.join(ROOT, 'src', 'manifest.json')))
assets = {m['slug']: 'glb/' + m['slug'] + '.glb' for m in manifest}
for slug, rel in assets.items():
    assert os.path.exists(os.path.join(ROOT, 'site', rel)), 'missing model: ' + rel
if '--assets' in sys.argv:      # Claude artifact build: map of slug -> /_blob/<id> from upload_asset
    assets = json.load(open(sys.argv[sys.argv.index('--assets') + 1]))
if '--glb64' in sys.argv:       # fallback copies the artifact page fetches when an asset URL fails
    import base64
    os.makedirs(os.path.join(ROOT, 'site', 'glb64'), exist_ok=True)
    for m in manifest:
        raw = open(os.path.join(ROOT, 'site', 'glb', m['slug'] + '.glb'), 'rb').read()
        open(os.path.join(ROOT, 'site', 'glb64', m['slug'] + '.txt'), 'w').write(base64.b64encode(raw).decode())
# translations: src/i18n/<lang>.json, each a map from the English text to the translation
i18n = {}
for f in sorted(os.listdir(os.path.join(ROOT, 'src', 'i18n'))):
    if f.endswith('.json'):
        i18n[f[:-5]] = {k: v for k, v in json.load(open(os.path.join(ROOT, 'src', 'i18n', f), encoding='utf-8')).items() if not k.startswith('@')}
page = src.replace('/*MANIFEST*/', json.dumps(manifest, separators=(',', ':'))).replace('/*ASSETS*/', json.dumps(assets, separators=(',', ':'))).replace('/*I18N*/', json.dumps(i18n, ensure_ascii=False, separators=(',', ':')))
PWA = ('<link rel="manifest" href="app.webmanifest">\n<meta name="theme-color" content="#1D6B58">\n'
       '<link rel="icon" href="icon-192.png">\n<link rel="apple-touch-icon" href="icon-192.png">\n'
       '<meta name="apple-mobile-web-app-capable" content="yes">')
# standalone build (GitHub Pages etc.): installable app that works offline; the artifact build leaves this out
page = page.replace('<!--PWA-->', '' if '--assets' in sys.argv else PWA)
if '--test-hook' not in sys.argv:
    page = re.sub(r'\nwindow\.__t=\{[^\n]*\n', '\n', page)
open(os.path.join(ROOT, 'site', 'index.html'), 'w', encoding='utf-8').write(page)
print('site/index.html written:', len(manifest), 'exercises,', len(page), 'bytes')
