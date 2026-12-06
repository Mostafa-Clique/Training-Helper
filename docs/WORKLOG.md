# Work log: steps completed

All work was done in one chat on 5 December 2026.

## Request 1: the plan and the animated models

1. **Asked three questions before building**, because exercise choice depends on them: equipment (answer: none, bodyweight), days per week (answer: 5 sessions + 2 easy days), joint pain (answer: none).
2. **Designed the program**: three 28-day blocks (Foundation, Build, Push). Push-ups start on an incline because 5 is his limit, move to full push-ups in block 2, add volume in block 3. No jumping anywhere. Week 4 of each block is lighter and ends with a test on days 27, 55 and 83. Full content is in `PLAN.md`.
3. **Set targets** from his baseline: push-ups 5 → 18–20, plank 25 s → 90 s, weight 112 → 102–105 kg (0.5–0.8 kg a week), waist −8 to −10 cm, squats in 60 s +12.
4. **Built a figure rig in Python** (`generator/rig.py`): a 172 cm stocky male mannequin made of 16 rigid parts, with an IK/FK pose solver.
5. **Wrote 23 exercise animations** (`generator/exercises.py`) as functions of time, baked at 30 fps.
6. **Wrote a GLB exporter by hand** and a validator that reads each file back. There was no network access in the build environment, so no glTF library could be installed.
7. **Checked every animation visually** with a small software renderer (contact sheets of 6 frames × 2 angles), then fixed what looked wrong (list in `REVIEW.md`).
8. **Built the page**: targets table, 84-day grid, session view, checkpoint rules, food calculator, rules, and a 3D viewer.
9. **Wrote a WebGL viewer from scratch** instead of using three.js, because the library could not be downloaded to test against. This let the viewer be tested in headless Chrome.
10. **Published**. The artifact host does not serve `.glb` as a page file, so the models were uploaded as artifact assets and a base64 copy of each was added as a fallback.
11. **Sent** `exercise-glb-models.zip` (the 23 GLB files) in the chat.

## Request 2: day pages, recording, dashboard

12. **Added three views to the same page**, routed by the URL hash: `#plan`, `#day-1` … `#day-84`, `#dashboard`. They share one page because they must share stored records.
13. **Built the session timer**: each day's prescription is expanded into timed steps (get ready, work, rest). Reps are paced by the figure: one loop of the animation is one rep, and the counter reads "Rep 4 of 10".
14. **Added controls**: Start/Pause/Continue, Restart this step, Back one step, Finish set early, +15 s rest, Restart the whole session, tap any step to jump, beeps on/off.
15. **Added resume after interruption**: progress is saved every few seconds on the device; reopening the day offers "Continue from there".
16. **Added recording**: finishing the timer marks the day done with duration and logged reps and holds; a form takes effort (1–10), weight, steps, a note, and test results on checkpoint days. The plank stopwatch fills in the hold time.
17. **Built the dashboard**: tiles (days done, streak, this week, time trained, weight change), a goals table with status, and charts for weight vs target range, each checkpoint test vs target, days completed per week, and average steps vs weekly target.
18. **Moved records to durable storage**: the page keeps records in the browser first, then syncs them to the owner's private document in the artifact's database when that is available.
19. **Tested the flows in headless Chrome** and republished.

## Request 3: handoff

20. Found a GitHub repository named `Mostafa-Clique/Training-Helper` (a README only) and laid the work out for it on a local branch. **Nothing was committed or pushed.** The user then asked for this zip instead.
21. Assembled this package.

## Request 4: one-screen workout view

22. **Made the day page a single screen** on phones, tablets, laptops and the installed app: the page no longer scrolls while a day is open. Wide screens show the model, the timer with its controls, and the step list (or the record form) side by side. Narrower screens show the model above the timer; the step list and the record form open as a panel from the **Exercises** and **Record** buttons in the header, and the record panel opens by itself when the session ends.
23. **Rebuilt the controls as one row** of large buttons with icons and short labels: Back, Restart step, Start/Pause, Next, +15 s. They read left to right in every language, like a media player. Camera buttons and the beeps toggle sit on the model. On a keyboard, Space starts or pauses and the arrow keys move a step. Very short or zoomed-in windows fall back to normal scrolling so nothing is hidden.

## Request 5: home page alignment and accessibility

24. **Lined up the home page** on one spacing scale. Sections had lost their top spacing (`.wrap` cancelled it), so headings now sit clear of the block above. The starting numbers are a small four-cell panel (two by two on phones) instead of a line that wrapped mid-item. Block cards put weeks and days on separate lines. On phones each exercise row keeps its **Show** button beside the name, with the amount underneath, instead of a button on its own line. The food numbers show the calorie range full width and protein and maintenance side by side. Camera buttons fit one row.
25. **Matched the training page's controls**: big Start buttons with a play icon, and buttons, links and form fields at least 40 px tall (the Day done box 44 px).
26. **Accessibility**: a Skip to content link; the plan is the page's `main` landmark; the "On this page" links move keyboard focus to the section and stop under the top bar; Escape closes Settings; each Show button names its exercise for screen readers; the targets table has row and column headers; the light theme's orange and grey text now pass 4.5:1 contrast. All six themes were checked for text contrast.
27. **Arabic fixes**: number ranges such as 1–28 and 8–10 now read the right way round inside right-to-left text, and exercise amounts (10 reps, 60 s, easy pace) are translated on the plan instead of showing in English.
