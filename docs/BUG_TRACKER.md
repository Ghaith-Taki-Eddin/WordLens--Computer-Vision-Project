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

## Phase 2A status · 2026-12-22

The sections above preserve the historical reproductions. See the [framed detector report](PHASE_2A_REPORT.md) for updated measurements from 20261222T134007.823517Z.

- **BUG-03 partially addressed.** Desktop framed detection reached 32/32 with full retention. Existing probes en_05_grid, ar_18_grid and en_20_grid are XPASS. Both frameless probes still fail, as do the five JS probes. No original expectation changed. Desktop frameless acquisition awaits Phase 2B.
- **BUG-04 remains open.** Desktop now has 40 Arabic errors on the original 18 aligned images and 81 on the 14 new ones. Of these 121 errors, 104 are on the perimeter. The old 8×8 ش became correct. The expanded cohort contains 30 substitutions of ش with ض. Review selected edges in 2D and marks in Phase 3.
- **BUG-07 no longer reproduces on the supplied control.** The empty table is rejected after joint rule removal. Keep reject/empty as a regular assertion. Other empty tables are unverified.
- **BUG-08 and BUG-09 remain FAIL** on unchanged JS. Only BUG-08 is included in quick mode. The desktop number control remains rejected.
- BUG-01, BUG-02, BUG-05 and BUG-06 still reproduce. The circle array is the sole false desktop grid among ten controls. No false exact or tentative paths occurred on those ten controls.

No new unexpected failures were observed. Frame support can still fail under severe shadow or occlusion. The physical camera checks remain pending.

## Phase 2B status · 2026-12-23

Full run `20261222T223941.854189Z` compared to 2A on all 742 shared inputs. [Detailed measurements](PHASE_2B_REPORT.md) include page and synthetic evidence.

- **BUG-03 desktop reference scope resolved.** All five historical desktop size probes now XPASS. Desktop detects all 64 reference dimensions and 44/44 generated dimensions in each split. Four severe cover cases in the robustness set still fail acquisition. Android retains the original limitation.
- **BUG-04 remains open.** All 31 new plain errors involved ش read as ض. The framed cohort retained its 121 errors. Two plain and six framed reference paths were tentative.
- **BUG-06 remains open.** The framed circle array returns before the fallback, so the existing 10×10 false acceptance persists. Unframed circles, random digits and the other five new controls were rejected. Repetition and ruling checks are limited geometric safeguards. The initial prototype accepted the numeric table and both plain arrays. Keep those controls for Phase 2C.
- BUG-07 stayed absent on the empty table. BUG-01, BUG-02 and BUG-05 still reproduce. BUG-08 and BUG-09 remain unexpected JS failures. No new unexpected failures in the original suite.

No regression expectations changed. Further validation should include photographed scenes with unrelated regular textures, repeated legitimate letters, extreme perspective and broken or missing bands.

## Android synchronization status · 2026-12-23

The Android-specific changes and final full ledger are recorded in [the v1.1.0 report](ANDROID_V1_1_REPORT.md). The Android engine now passes the historical 5×5, 18×18, 20×20, framed 10×10 and two borderless 10×10 BUG-03 probes (XPASS; no expectations were changed). It still has two unexpected full-run failures:

- **BUG-08 remains open:** the number-only ruled table is detected as 10×10, though it returns no exact false word.
- **BUG-09 remains open:** the rapid alternating-motion sequence loses lock and ends with no path; stale paths are not displayed in that test.

Other still-reproduced mobile findings include BUG-01 (60/60 stale partial-replacement frames), BUG-02 (tentative MOON selects the wrong orientation), BUG-04 (109 ش→ض substitutions in the expanded corpus) and BUG-06 (10×10 circle array accepted). The benchmark ledger records these separately as XFAIL, not as clean passes. The emulator smoke launch does not validate the physical camera. Do not start Phase 2C without separate owner approval.

## 2026-12-26 · Comment cleanup verification

The same-environment quick runs on clean `9065732` and comment-cleaned source both fail desktop `test_cycle_without_rereading`, numeric-table rejection (desktop and Android), and BUG-02 tentative orientation (desktop and Android). These are pre-existing in this environment, not new regressions from comment removal. All 226 image evaluations matched before/after. No issue was fixed or reclassified.
