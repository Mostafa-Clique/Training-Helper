# Training Helper

A 12-week bodyweight training plan as a single web page: the full plan with animated 3D exercise models, a timed page for each of the 84 days (pause, continue, restart, resume after an interruption), a log for each day, and a dashboard with progress against the goals.

**Live site:** https://mostafa-clique.github.io/Training-Helper/

Records are kept in your browser. Use **Dashboard → Back up your records** to save a backup file and to load it on another device. The site can be installed to a phone's home screen and works offline after the first visit.

## Layout

| Folder | What it holds |
|---|---|
| `site/` | The deployed site: `index.html`, 23 models in `glb/`, offline service worker, app manifest and icons |
| `src/` | Page source (`index.src.html`) and the exercise manifest |
| `generator/` | Python figure rig, the 23 exercise animations and the hand-written GLB exporter |
| `tools/` | `make_page.py` builds `site/index.html`; `browser_check.py` is a headless smoke test |
| `docs/` | The plan, work log, techniques and review notes from the first build |

## Build and test

```
python3 generator/build.py          # only when animations change: writes site/glb/*.glb and src/manifest.json (needs numpy, scipy, Pillow)
python3 tools/make_page.py          # writes site/index.html
python3 tools/browser_check.py /path/to/chrome   # smoke test (needs the playwright Python package)
python3 -m http.server --directory site 8000     # then open http://localhost:8000
```

Pushing changes under `site/` to `main` redeploys GitHub Pages through `.github/workflows/pages.yml`. When the models change, bump `VERSION` in `site/sw.js` so phones drop the old offline copy.
