# Open findings · Phase 0

No fix has been applied. All evidence is from files, synthetic probes and source inspection. See [measurements](BASELINE_RESULTS.md) and [reproduction](TESTING_PLAN.md).

## Confirmed

### 01 · High · Stale solution after partial replacement on both platforms

Use `tests/test_project.py` helper `printed(10,10)` with seed 501. Query the first six letters of row zero, XZLQLK. Feed seven original frames. Copy source pixels from row nine into row zero using the same 42-pixel strip as the existing reversal test. Hold the new frame for 60 calls. A fresh read returns absent. Both trackers kept the old 0–5 path throughout all 60 calls with none of its cells masked. Replacing the first three or five rows also left a stale result at frame 60. Reversing all ten rows reacquired the word at 90–95.

Desktop `engine.py` and `render.py` require over 46% changed or over 54% covered twice. Mobile `tracking.js` uses over 54% mismatch or coverage twice. Local changes can evade the global reset while optical flow still agrees. Add persistent local evidence and temporarily suppress affected paths. Verify that a removable hand does not cause repeated reads or a wrong new reference.

### 02 · High · Tentative match selects an incorrect orientation

Use the unmodified synthetic board above with CAT, DOG, TREE, HOUSE, MOON, ROBOT, EGG, SUN and SEA. Strict transcription search returns zero. The upright Python read is fully correct with mean best similarity 0.9712. A quarter turn scores 0.7274 but contains one tentative MOON. Both default solvers select the wrong rotation. JavaScript with tolerance disabled selects rotation zero and returns no matches.

In `search.py` tentative count wins before visual fit. In `vision.js` a tentative hit adds one to the orientation score. Compare strong visual evidence and exact evidence before using tentative results. Preserve the separation of character scores and word search. Regression tests must include all-absent queries and exact positives. This probe produced one false tentative hit and zero false exact hits per default solver.

### 03 · High · Unsupported dimensions and wrong grid accepted

Both `grid.py` and `vision.js` examine only 8–16 harmonics and require a large quadrilateral before testing periodicity. The clean set yielded 18/64 correct and 0/32 frameless boards. JS accepted the 18×18 framed Arabic case as 16×16, returning four paths on an invalid layout. Test competing spacings, cell centers and occupancy independently from outer frame geometry. Include a rejection margin and negative controls.

### 04 · High · Arabic edge contamination and dot undercount

Desktop `grid.py` can select an outer edge. `arabic.py` crops two pixels per side at pitch 44 and splits the remaining cell without the English rule-cleaning pass. Of 41 Arabic cell errors, 33 lie on the perimeter. On the framed 10×10 case, flat index 10 has a 1×40 strip classified as a mark. On 15×15, index 5 has a 40×2 line selected as the main body. The latter board alone loses 22 cells. These observations explain specific errors. They do not prove the cause of every perimeter error.

Of 39 occurrences of ش on aligned boards, 14 became ض on desktop and 17 on JS. Each of these substitutions reported one upper dot instead of three. JS had one further error, ل read as ك. Inspect mark merging, family scores and scale in `arabic.py` and `vision.js`. JS wrong top scores reached 0.954. A confidence cutoff alone is insufficient. Test inner-edge alignment and removal of long boundary runs while protecting genuine dots.

### 05 · Medium · Mirrored diagnostic geometry on desktop

For `scene(side=380, tx=-200)` with mirror and debug enabled, cell 55 has a center marker at raw x=459, y=378 instead of reflected x=820. `engine.py` flips the rendered image before `render.legend` draws unreflected corners, centers and points. Keep exported coordinates raw and transform only the diagnostic display. The existing mirror check runs without debug.

### 06 · Medium · Repeated shapes pass the detector

A white 640×640 image with a dark frame from (60,60) to (580,580), thickness 5, and 100 filled circles of radius 10 at 52-pixel pitch was accepted as 10×10 on both platforms. Desktop entered TRACK and assigned G/S glyphs. The standard desktop list yielded no words. This is a grid false positive on a non-letter pattern. The blank and ordinary text controls passed. A representative false-positive rate remains unknown.

## Risks requiring further validation

- Small pens, shadows, glare, bent paper and motion can resemble cover or replacement. The synthetic rectangle does not exercise skin, specular reflection or autofocus.
- Mobile `app.js` drives tracking with animation callbacks. Verify whether repeated video frames count as independent samples and compare measured camera frame timestamps with display callbacks.
- Desktop free-path enumeration can grow exponentially on repeated characters. Mobile stops after 450,000 visits. Measure bounded stress cases before changing behavior.
- Desktop timing retains every elapsed duration during long sessions. Profile memory over a real demonstration before prioritizing a change.
- The optional mobile asset generator defaults to an older sibling directory name. The current build uses bundled assets. Pass the desktop directory explicitly only in a disposable copy if regeneration is needed.

## Phase 1 regression ledger · 2026-12-22

Run `python3 tools/run_tests.py --regression` from the repository root. Inspect Checks and the matching rows in results.json. Phase 1 reproduced every Phase 0 bug. One bug can produce several XFAIL rows.

| Finding | Automated evidence | XFAIL count |
|---|---|---:|
| BUG-01 | Partial row swap preserved the old path for 60/60 frames per engine | 2 |
| BUG-02 | Both selected turn 1 with tentative MOON and zero exact hits | 2 |
| BUG-03 | Five selected dimensions or frameless probes per engine, including JS 16×16 on Arabic 18×18 | 10 |
| BUG-04 | Desktop Arabic 10 and 15 perimeter errors, plus 14 desktop and 17 JS ش to ض substitutions | 4 |
| BUG-05 | Debug marker at x=459 instead of x=820 on desktop | 1 |
| BUG-06 | Both accepted the circle array as 10×10 | 2 |

The desktop border and mirrored-marker probes are SKIP on JS. XPASS requires reviewing the actual result before changing any expectation.

## Newly observed failures · Phase 1

All three remain FAIL in the full ledger. They were discovered by broader coverage on unchanged engines. No root cause has been established beyond the observations below.

### 07 · Medium · Empty table accepted on desktop

`python3 tools/run_tests.py --desktop --negative` reproduces reject/empty. The 640×640 empty ruled 10×10 control was reported as 10×11. No word was returned. Inspect the response of the periodicity and occupancy checks to rulings alone. The acceptance criterion is rejection of the table while retaining real ruled puzzles.

### 08 · Medium · Numerals accepted by the Android engine

`python3 tools/run_tests.py --android --negative` reproduces reject/numbers. JS reported a 10×10 puzzle on a ruled table containing digits only. No word was returned. Check character evidence independently of spacing and test the same rejection rule against real Arabic and English letters.

### 09 · High · Missing solution after rapid movement in JS

`python3 tools/run_tests.py --android --tracking` reproduces final-path/fast. In the 27-frame sequence, horizontal offset alternates ±50 px on frames 7–16. The solver acquired at frame 4, lost lock at 8 and returned to TRACK at 21. The expected path 0–5 remained missing at frame 26. No stale path was displayed. Desktop ended with the correct path. Inspect the newly read board, orientation, coverage and solve decision after reacquisition. Require the correct visible path after settling. Check on a phone separately.
