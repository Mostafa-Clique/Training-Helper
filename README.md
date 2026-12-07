# Training Helper

A 12-week bodyweight training plan as a single web page: the full plan with animated 3D exercise models, a timed page for each of the 84 days (pause, continue, restart, resume after an interruption), a log for each day, and a dashboard with progress against the goals.

**Live site:** https://mostafa-clique.github.io/Training-Helper/

**Languages:** English, العربية (right to left), Français, Español. **Themes:** match device, pine light, pine night, sand, slate night, high contrast. Both are under **Settings** in the top bar.

Records are kept in your browser. Use **Dashboard → Back up your records** to save a backup file and to load it on another device. The site can be installed to a phone's home screen and works offline after the first visit.

## Layout

| Folder | What it holds |
|---|---|
| `site/` | The deployed site: `index.html`, 23 models in `glb/`, offline service worker, app manifest and icons |
| `src/` | Page source (`index.src.html`), the exercise manifest, and translations in `src/i18n/<lang>.json` |
| `generator/` | Python figure rig, the 23 exercise animations and the hand-written GLB exporter |
| `tools/` | `make_page.py` builds `site/index.html`; `browser_check.py` is a headless smoke test |
| `docs/` | The plan, work log, techniques and review notes from the first build; `STEPS.md` covers daily steps in the phone app |
| `ios/`, `android/` | The phone app projects (Capacitor), with the app's own step readers: `StepsPlugin.swift` for Apple Health, `StepsPlugin.kt` for Health Connect |

## Build and test

```
python3 generator/build.py          # only when animations change: writes site/glb/*.glb and src/manifest.json (needs numpy, scipy, Pillow)
python3 tools/make_page.py          # writes site/index.html
python3 tools/browser_check.py /path/to/chrome   # smoke test (needs the playwright Python package)
python3 -m http.server --directory site 8000     # then open http://localhost:8000
```

Pushing changes under `site/` to `main` redeploys GitHub Pages through `.github/workflows/pages.yml`. When the models change, bump `VERSION` in `site/sw.js` so phones drop the old offline copy.

## Phone app and daily steps

The same page also ships as a phone app built with Capacitor (`package.json`, `capacitor.config.json`). After you allow it, the app reads your daily step totals from Apple Health or Health Connect and fills the steps on your days. The website cannot read step counts, so there you type them. Scope, build steps and what needs a developer account are in `docs/STEPS.md`. Privacy: `site/privacy.html`.

## Translations

`src/i18n/ar.json`, `fr.json` and `es.json` map the English text on the page to its translation. Any string without an entry shows in English, so a new feature never breaks a language. Placeholders such as `{n}` and HTML tags like `<b>` must stay in the translation. Arabic plural forms use the extra keys ending in `(two)`, `(few)` and `(many)`. Numbers keep Latin digits in every language so they match the inputs and the timer. Arabic loads Cairo and IBM Plex Sans Arabic from Google Fonts; no other outside code is used.
