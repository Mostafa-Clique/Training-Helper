# Techniques used

## 1. Figure rig (`generator/rig.py`)

- **Coordinates**: Y up, figure faces +Z, figure's left is +X, metres.
- **Skeleton**: 16 rigid bones: pelvis → abdomen → chest → head; chest → upper arm → forearm → hand (×2); pelvis → thigh → shin → foot (×2). Sizes are set for 172 cm (thigh 0.42, shin 0.415, upper arm 0.29, forearm 0.26).
- **No skinning**. Each bone carries its own mesh; joint spheres hide the gaps. This keeps the GLB simple (node animation only) at the cost of a mannequin look.
- **Pose spec**: pelvis position and rotation, three spine Euler triples, and for each limb either an IK target or FK angles.
  - IK targets can be given in several spaces: `world`, `sh` (world-aligned offset from the shoulder), `chest`, `pelvis`, `hip`. A target may be a weighted list of these, which is what makes blending between "hand hanging" and "hand on the floor" work.
  - Each limb has a pole direction that says where the elbow or knee points.
  - Hands and feet either follow the limb or take an explicit world rotation (flat on the floor, tucked toes, pointed toes), with a mix weight.
- **Analytic two-bone IK** (`ik2`). Because planted hands and feet are world targets, they stay fixed while the body moves.
- **Helpers**: `blend` (pose interpolation, slerp for rotations), `bez` (quadratic Bézier through a control pose, used for stepping motions), `mirror` (left/right swap, used for the second half of alternating exercises), `seq` (smoothstep keys for scalars).
- **Numerical solves** where geometry is awkward: bisection on pelvis pitch so shoulders stay over the hands in cat-cow and bird-dog, and on spine side-bend in the side plank.
- **Baking**: sample the pose function at 30 fps, convert world bone frames to local quaternions, force sign continuity between frames, and reuse frame 0 as the last frame so loops close.

## 2. Meshes and the GLB file

- **Meshes** are lofted elliptical sections (`loft`), ellipsoids and boxes. Winding is fixed by a signed-volume check; normals are area-weighted vertex normals.
- **Materials**: skin, shirt, shorts, shoe, sole, hair, eye, plus mat, wood and wall for props. Left and right limbs share geometry.
- **GLB written by hand** (`write_glb`): JSON chunk + BIN chunk, one bufferView per accessor, float32 positions and normals, uint16 indices, one animation with LINEAR samplers (rotation for 16 nodes, translation for the pelvis).
- **Validation** (`generator/build.py`): parses each file again and checks header, chunk padding, accessor bounds, POSITION min/max, unit normals and quaternions, increasing key times, and node tree integrity. A `Player` class evaluates the animation the way a viewer would.
- **Contact sheets**: a painter's-algorithm renderer in Pillow draws 6 frames from two angles into `build/sheets/`. It also reports the lowest body point (floor penetration) and any IK target a limb could not reach.

## 3. 3D viewer (in `src/index.src.html`)

- **Plain WebGL 1, no library.** Parses GLB, builds buffers, walks the node tree, samples channels (lerp for translation, normalized lerp for rotation).
- **Shading**: hemisphere ambient + key and fill directional lights + small specular and rim, gamma at output.
- **Shadow**: all meshes are drawn again flattened onto the floor with a projection matrix; the stencil buffer stops overlapping parts from darkening twice.
- **Camera**: orbit by drag, pinch or buttons to zoom, arrow keys, preset angles. `touch-action: pan-y` keeps vertical page scrolling working on phones.
- **External clock**: `viewer.setClock(fn)` lets the session timer drive animation time, so pause, restart and rep counting stay in step with the figure. `viewer.mount(el)` moves the one canvas between the plan view and the day view.
- **Theme**: colours come from CSS variables and are re-read when the theme changes.

## 4. Session timer (the `player` module)

- `buildDay(g)` turns day `g` into steps. `parseRx` reads strings such as `3 × 8`, `2 × 15 s each side`, `3 × 15, 2 s squeeze`.
- Step types: `prep` (get ready), `work` (reps, timed hold, or open-ended stopwatch), `rest` (plain, or active "easy march" in block 1 intervals).
- **Rep work is timed as reps × loop length** of that exercise's animation. Exercises that alternate sides contain both sides in one loop, so "8 each side" is 8 loops.
- Time is taken from `performance.now()` differences, not from tick counts, so a throttled tab stays accurate.
- Each finished step stores a result (reps or seconds); the day summary is built from those.
- In-progress state is saved to `localStorage` every 3 s for resume. Beeps use Web Audio, unlocked on the Start click. The screen wake lock is requested where the browser allows it.

## 5. Records and sync

- **State shape**: `{base: {w, waist, pu, pl, sq, ts}, days: {"12": {done, date, dur, effort, w, steps, note, sum[], cp{pu,pl,sq,waist}, ts}}}`.
- **Local first**: every change is written to `localStorage` key `m12.state` and rendered at once.
- **Then synced**: if `claude.use("user")` and `claude.use("db")` both resolve, the page reads the document `data/users/<user id>/plan`, merges by per-day timestamp (newer wins), and writes back, one write at a time, debounced by 1.2 s. That path is private to the viewer.
- Every page shows a status line: "Saved to your account…" or "Saved on this device only."
- Outside Claude (the standalone build) there is no `window.claude`, so records stay on the device.

## 6. Dashboard charts

- Hand-built SVG, drawn at the container's pixel width and redrawn on resize.
- One data colour (blue `#257de0` light, `#338ced` dark, checked with a palette validator in both themes). Targets are a neutral grey band, never a second hue.
- Status uses an icon plus a label (On track, Behind, Ahead), never colour alone.
- Hover or tap shows a tooltip; the weight chart also shows a crosshair. Every chart's numbers also appear in a table.
- Weight status compares the latest logged weight with the target range interpolated to that day.

## 7. Publishing to the Claude artifact

- The artifact is published from files: `index.html` plus `glb64/<slug>.txt`.
- `.glb` is not an extension the host serves as a page file. The 23 models were uploaded as **assets** (served at `/_blob/<id>`, listed in `artifact/asset-urls.json`). The page tries the asset first and falls back to the base64 text copy.
- Declared capabilities: `{assets: {}, db: {}, user: {}}`. A capability must be declared before publishing code that uses it.
- Page constraints that shaped the code: no `alert`/`confirm` (restart uses a tap-again confirm), no downloads started by the page, only `#name` hashes for routing, storage wrapped in `try/catch`.
- Fonts: Barlow and Barlow Condensed from Google Fonts, with system fallbacks.
