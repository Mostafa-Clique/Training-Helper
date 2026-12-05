# Training Helper: handoff package

Everything produced so far for the 12-week training plan, packaged so another Claude chat can continue the work. Written 5 December 2026.

## Read in this order

1. `docs/PLAN.md`: the full plan exactly as the page shows it (blocks, sets and reps by week, targets, checkpoint test, food and steps, cues for all 23 exercises, day-by-day index).
2. `docs/WORKLOG.md`: the steps completed, in order, with the decisions taken at each one.
3. `docs/TECHNIQUES.md`: how each part was built (figure rig, GLB writer, 3D viewer, session timer, storage, charts, publishing).
4. `docs/REVIEW.md`: what was tested, what was found and fixed, what is still unverified, and ideas for next steps.

## What exists

| Thing | Where |
|---|---|
| Published page (private to the owner) | https://claude.ai/artifact/DgdtfTSZ9gzqdK82U1mkPf (artifact slug `66b667da-78b7-4ac7-89a2-6b452466c2ae`) |
| Page source, one file | `src/index.src.html` (placeholders `/*MANIFEST*/` and `/*ASSETS*/`) |
| Standalone build of the page | `site/index.html` + `site/glb/*.glb` (works on any static host; records stay in the browser) |
| 23 animated models | `site/glb/<slug>.glb`, glTF 2.0 binary, one looping animation each |
| Figure, poses and GLB writer | `generator/rig.py`, `generator/exercises.py`, `generator/build.py` |
| Page assembly and smoke test | `tools/make_page.py`, `tools/browser_check.py` |
| Asset addresses used by the published page | `artifact/asset-urls.json` |

## The user in one paragraph

(No name is kept in this public repository.)

Adult male, 172 cm, 112 kg at the start, good muscle base with belly fat. Day 0: 5 push-ups, 25 s plank. He asked for a plan that is not generic, 30 minutes a day, 12 weeks in 28-day blocks with a check every 4 weeks. He chose: bodyweight only, 5 sessions + 2 easy days a week, no joint problems. He then asked for a timed page per day with pause, continue and restart, a way to record each day, and a dashboard with numbers and charts against his goals. His age is not known; the food calculator uses 35 as a placeholder.

## Rebuild from source

```
python3 generator/build.py          # writes site/glb/*.glb, src/manifest.json, build/sheets/*.png
python3 tools/make_page.py          # writes site/index.html (standalone: loads glb/<slug>.glb)
python3 tools/browser_check.py /path/to/chrome   # optional smoke test, needs Playwright
python3 -m http.server --directory site 8000     # then open http://localhost:8000
```

Python needs `numpy`, `scipy` and `Pillow`. Nothing else is required; the page has no JavaScript dependencies.

## Republish to the Claude artifact

See "Publishing" in `docs/TECHNIQUES.md`. Short version: `python3 tools/make_page.py --assets artifact/asset-urls.json --glb64`, then publish `site/index.html` (and `site/glb64/*.txt` if models changed) to the artifact with capabilities `{assets:{}, db:{}, user:{}}`. If a model changes, upload the new `.glb` as an asset and update `artifact/asset-urls.json`.
