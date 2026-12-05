# Review: what was checked, what was fixed, what is open

## Checked

| Check | Result |
|---|---|
| All 23 GLB files parse and pass the structural validator | Pass |
| Every animation viewed as a contact sheet from two angles | Pass after the fixes below |
| Plan page in headless Chrome at 1280 px light and 390 px dark | No script errors, no sideways scroll |
| Model loading by asset path and by the base64 fallback | Both work on a local server |
| `buildDay` for all 84 days | Every step has a valid duration; timed sessions come to 19–32 minutes |
| Timer: start, pause, continue, restart step, skip, jump, finish | Works; pause holds the clock still |
| Leave mid-session and return | Resume banner appears at the right step |
| Save a day, then dashboard with 30 days of test data | Tiles, goals table and all 7 charts render |
| Chart colour against both surfaces | Passes the palette validator |

## Found and fixed

- **Incline push-up**: the head passed through the chair's backrest at the bottom. The prop is now a bench with no back.
- **Push-up elbows** flared close to 90°. The elbow pole now points further back (about 45°).
- **Walkout** started in a deep crouch. It now starts from a forward fold and passes through a hips-high pike.
- **Squat thrust**: the trailing knee touched the floor mid-step. The step is lifted higher.
- **Reverse lunge** was shallow; the bottom position is lower.
- **Mountain climber**: the foot scraped the floor on the way in; it is lifted.
- **Phone layout** scrolled sideways because of a definition-list grid; it is now stacked.
- **Viewer** showed black until the first frame when off-screen; it now draws once on load.
- **Canvas** overflowed its box in the day view; it is now absolutely positioned inside the box.
- **Day summary** listed skipped moves as "0:00"; only work actually done is listed.
- **Publishing** refused `.glb` files; they were moved to assets with a base64 fallback.

## Not verified

- **The published page itself.** It could not be opened from the build environment. Everything above was tested on a local server.
- **Sync to the owner's account** (`db` + `user`). The code follows the documented API but was never run against the real service. The status line on each page tells the user which mode he is in.
- **Beeps and screen wake lock** inside the artifact frame. Both are wrapped in `try/catch`, so the worst case is silence or a screen that dims.
- **Real devices.** Only desktop Chrome under emulation was used.

## Known limits

- The figure is a stylised mannequin with hand-set keyframes, not motion capture.
- Soft tissue is not modelled, so the belly clips a few centimetres into the floor in prone positions.
- Rep pace is fixed by each animation loop (for example 3.2 s per push-up, 6.4 s per dead-bug rep per side). There is no pace control yet.
- The side plank animation shows one side only; the timer labels "first side" and "second side".
- The calculator's age is a placeholder (35). The user has not given his age.
- Logged reps come from the timer. There is no field to correct reps per set by hand.
- The artifact card has no thumbnail, because pages that use the database get no automatic screenshot.
- One headless-only oddity: screenshots of a partly scrolled WebGL canvas showed garbage in the hidden strip. Geometry checks were correct; it looks like a software-rendering artefact, not a page bug.

## Ideas for continuing

1. Confirm sync on the published page from two devices; fix if the status line stays on "this device only".
2. Add a pace setting (slower, normal, faster) that scales animation time and step duration together.
3. Let the user edit reps per set after a session, and chart weekly push-up volume.
4. Mirror the side plank for the second side.
5. Add a thumbnail image for the artifact card.
6. Ask for his age and set it as the calculator default.
7. After Checkpoint 1, tune block 2 push-up sets from his real result (the plan assumes 8–10).
8. Put the code in the `Mostafa-Clique/Training-Helper` repository. The layout in this package (`generator/`, `src/`, `tools/`, `site/`) was prepared for it; nothing has been pushed. The repository is public and the page names the user and his body numbers, so decide first whether to make it private or remove them.
