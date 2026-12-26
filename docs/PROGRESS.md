# WordLens progress · 2026-12-23

## Maintenance · 2026-12-26

Removed 65 explanatory source comments from 20 tracked Python, JavaScript and Java files at the owner's request. Preserved shebangs, Python docstrings, implementation, fixtures, and academic and AI-assistance records. Phase 2C remains pending.

Checked Python AST equality and compilation, all JavaScript syntax, and the shell build script syntax. Compared desktop and Android quick suites against the clean starting revision `9065732` in the same environment (Python/OpenCV 4.13.0, Node 25.8.2). All 226 still-image evaluations matched for geometry, boards, exact and tentative paths, and correctness. Both engines retained 64/64 reference dimensions; desktop retained 11,208/11,360 cells and 645/656 paths; Android retained 11,213/11,360 cells and 631/656 paths. The same five FAIL checks occurred before and after (desktop extension test, numeric-table acceptance and tentative orientation on both engines). No new failure; the quick suite still exits nonzero. No physical device testing.

Next action: keep Phase 2C and the physical device trial pending as before. Reproduce with `python3 tools/run_tests.py --quick` using [the testing guide](TESTING_GUIDE.md).

## Current phase

**Phase 2B complete; Phase 2C remains pending.** The owner approved temporarily prioritizing Android synchronization. The desktop Phase 2B work remains unchanged; Android has now received the approved 2A/2B port and a local v1.1.0 testing release. Starting point on main was clean at b5625ba. Changes remain local and uncommitted. The APK was installed and launched on an Android 16 emulator; no physical-phone trial has occurred.

## Android synchronization · v1.1.0

The Android detector now keeps its fast framed route first and falls back to the independent borderless lattice route. It ports 5–20 axis-frequency scoring and line removal, component statistics and Arabic mark grouping, reciprocal glyph neighbors, lattice fitting, projective RANSAC and virtual boundaries. The reader still uses the original image, and the classical local pipeline remains offline. Tracking reuses image buffers and skips duplicate video timestamps; hidden developer diagnostics report detector, recognition, tracking, camera and similarity data and accompany JSON export.

| Android measure | Original Android | v1.1.0 | Desktop Phase 2B |
|---|---:|---:|---:|
| 64 reference dimensions | 18/64 | 64/64 | 64/64 |
| Correct reference cells | 2,694/11,360 | 11,213/11,360 | 11,208/11,360 |
| Exact reference paths | 179/656 | 631/656 | 645/656 |
| Rotated rectangular dimensions | Not supported equivalently | 72/72 | 72/72 |
| Full-page PDF dimensions | Not supported equivalently | 64/64 | 64/64 |

The final Android benchmark is `20261223T102521.508984Z`: 118 PASS, five XPASS, four XFAIL, two FAIL, two SKIP and one HARDWARE. XPASS records the five 5–20/framed/borderless BUG-03 probes now passing. The two FAILs remain BUG-08 (digit-only table accepted as 10×10) and BUG-09 (fast-motion sequence has no final paths). Preserve these statuses. The Android reference cohort has 98.7% exact cells and 631/656 exact paths; the English cohort is 5,680/5,680 cells and 328/328 paths, while Arabic is 5,533/5,680 cells and 303/328 paths. The emulator install and launch succeeded without an existing package to replace. Physical camera speed and tracking remain unmeasured.

The signed APK is [WordLens-v1.1.0.apk](../releases/android/v1.1.0/WordLens-v1.1.0.apk). It is aligned and v2/v3 signature-verified. A new persistent local testing signing identity was necessary because no original APK or keystore was available. Its certificate cannot be assumed to match an existing install; do not uninstall the existing application just to test this build. See the [release report](ANDROID_V1_1_REPORT.md) for fingerprints, limitations, test ledgers and reproduction steps.

**Exact next action:** test the APK on an empty Android 8+ test device, or obtain the original signing identity before attempting an update over an existing installation. Keep Phase 2C pending until separately approved. Suggested release commit message: `feat(android): port Phase 2A/2B detection and package v1.1.0 testing release`

The 2A framed detector still runs first. On rejection the new independent strategy fits a projective lattice from grouped glyphs, reciprocal neighbors and RANSAC. The reader receives unmodified pixels. Geometry never reads answers, filenames or word positions. See [the report](PHASE_2B_REPORT.md) and [initial measurements](PHASE_2B_BEFORE.csv).

**At Phase 2B completion, modified** — `AGENTS.md`, `desktop/ar_wordsearch/grid.py`, `tools/grid_debug.py` and `docs/{ARCHITECTURE,PROGRESS,CHANGELOG,BUG_TRACKER,DEVELOPMENT_PLAN,NEXT_STEPS}.md`. **Added** — `desktop/ar_wordsearch/borderless.py`, `tools/check_borderless.py`, `docs/PHASE_2B_REPORT.md`, `docs/PHASE_2B_BEFORE.csv`, `docs/phase2b-page.png` and `docs/phase2b-desk.png`. The subsequent Android synchronization is recorded above and in [the Android v1.1 report](ANDROID_V1_1_REPORT.md); desktop source and its benchmark baseline remain unchanged.

| Desktop measure | Phase 2A | Phase 2B |
|---|---:|---:|
| Framed / plain dimensions | 32/32 and 0/32 | 32/32 and 32/32 |
| Reference paths / standalone paths | 319/656 and 656/656 | 645/656 and 656/656 |
| Framed strict paths | 319/328 | 319/328 |
| Clean generated aligned, development / validation | 30/44 and 30/44 | 44/44 and 44/44 |
| False grids | 1/10 | 1/10 |
| Synthetic processing fps / p95 | 135.94 / 8.97 ms | 133.87 / 9.12 ms |

Full run `20261222T223941.854189Z` matched all 742 evaluations from `20261222T134007.823517Z`. The 64 references gave 11,208/11,360 correct cells and eight tentative paths. 53/64 had every strict path and 44/64 were fully correct. The additional suite `plain-20261222T224131.276190Z` scored all 64 PDF dimensions and 16/17 negative rejections. All 72 rotated rectangle solver checks and all 256 independent plain dimension pairs passed. Camera performance and unseen photographs remain unverified.

**Ledger** — 236 PASS, 16 XFAIL, five XPASS (all old desktop BUG-03 probes), two FAIL (JS number table and fast motion), two SKIP and two HARDWARE. Quick run `20261222T223908.677685Z` has the same JS number-table FAIL. Both exit 1. Original tests passed 25/25 and framework tests 6/6. Keep the original expectations and document improvements. The [bug tracker](BUG_TRACKER.md) covers framed circles, Arabic errors, stale paths, tentative orientation, mirror diagnostics and JS limitations.

**Exact next step after approval** — Reproduce the framed circle acceptance and compare evidence on both valid puzzle types and all negative controls. Follow [the proposed plan](NEXT_STEPS.md). Tune on development only. Freeze parameters before comparing the full suite to 2B.

```bash
git status --short --branch
python3 tools/run_tests.py --desktop --negative --regression --split development
python3 tools/grid_debug.py fixtures/WordLens-Tests/ar/ar_10_plain.png
python3 tools/check_framed.py --orientation --sweep
python3 tools/check_borderless.py --orientation --sweep --pdf --profile
python3 tools/run_tests.py --quick
python3 tools/run_tests.py --all --compare benchmarks/runs/20261222T223941.854189Z
open benchmarks/runs/20261222T223941.854189Z/index.html
```

Suggested Phase 2B commit message — `feat: detect borderless word grids with projective lattice fitting and diagnostics`

## Phase 2A history

Phase 2A began on main at 8d1d4a3 and was subsequently recorded at b5625ba. No push, device installation or physical trial.

The desktop detector now handles framed 5–20 on both axes with simultaneous line suppression, independent centered Fourier scoring, phase and occupancy checks, printed frame support and area pruning. The optional trace exports real intermediate images. Recognition, orientation, search, tracking, rendering and Android implementation remain unchanged. Preserve all prior fixtures and tests.

**Changed** — `desktop/ar_wordsearch/grid.py`, `AGENTS.md` and `docs/{ARCHITECTURE,PROGRESS,CHANGELOG,BUG_TRACKER,DEVELOPMENT_PLAN,NEXT_STEPS}.md`. **Added** — `tools/{grid_debug,check_framed}.py`, [pre-edit evidence](PHASE_2A_BEFORE.csv) and [Phase 2A report](PHASE_2A_REPORT.md).

| Desktop metric | Phase 1 | Phase 2A |
|---|---:|---:|
| Framed / frameless dimensions | 18/32 and 0/32 | 32/32 and 0/32 |
| Reference paths / standalone paths | 177/656 and 656/656 | 319/656 and 656/656 |
| Correct cells on the original 18 | 2671/2712 | 2672/2712 |
| New 14 / all 32 aligned cells | No additional aligned boards | 2887/2968 and 5559/5680 |
| Clean development / validation frames | 9/30 and 8/30 | 30/30 and 30/30 |
| False grids | 2/10 | 1/10 |
| Synthetic processing fps / p95 | 134.14 / 10.02 ms | 135.94 / 8.97 ms |

Full run `20261222T134007.823517Z` compared all 742 evaluations to `20261222T110253.767659Z`. No lost correct reference cells or paths. No changed Android predictions. Ledger — 236 PASS, 18 XFAIL, three XPASS for framed BUG-03 probes, two FAIL (JS BUG-08 and BUG-09), two SKIP and two HARDWARE. Quick run `20261222T133925.573124Z` had one FAIL (BUG-08). Exit code 1 remains expected for these runs. Original Python 25/25, framework 6/6, geometry 440/440 per seed, 512/512 pair sweep and 48/48 rotated rectangular engine cases. Physical tests are still pending.

**Open issues** — See [bug tracker](BUG_TRACKER.md). BUG-07 no longer reproduces on the supplied empty table. Frameless detection, Arabic edge and mark errors, circles, tentative orientation, mirror diagnostics and stale replacements remain. Tune on development only. The validation data has been measured, so reserve fresh unseen photos and layouts for final assessment.

**Phase 2A handoff, now completed** — Run the focused desktop check and inspect the two plain 10×10 traces below. Then evaluate an independent frameless candidate from letter positions only when the framed route fails. See [the proposal](NEXT_STEPS.md).

```bash
git status --short --branch
python3 tools/run_tests.py --desktop --detection --regression --split development
python3 tools/grid_debug.py fixtures/WordLens-Tests/en/en_10_plain.png
python3 tools/grid_debug.py fixtures/WordLens-Tests/ar/ar_10_plain.png
python3 tools/check_framed.py --orientation --sweep
python3 tools/run_tests.py --quick
python3 tools/run_tests.py --all --compare benchmarks/runs/20261222T134007.823517Z
open benchmarks/runs/20261222T134007.823517Z/index.html
```

Suggested Phase 2A commit message — `feat: detect framed 5–20 grids with independent axis scoring and diagnostics`

## Phase 1 history

Phase 1 covered testing infrastructure only, starting from revision `9d1b5b3`. Its files were subsequently recorded in `8d1d4a3` before the Phase 2A session. Application, original fixtures and archived results unchanged. No push, device installation or physical trial.

### Phase 1 work and files

- Added `tools/run_tests.py`, `tools/test_bench.py` and `tools/bench/{data.py,engines.py,worker.js,checks.py,motion.py,scoring.py,report.py,dashboard.html,phase0.json}`. The two independent adapters receive pixels and public solver inputs. Only the evaluator sees labels. Legacy commands that write results use temporary copies.
- Added [testing](TESTING_GUIDE.md), [benchmark](BENCHMARK_GUIDE.md) and [physical camera](MANUAL_CAMERA_TESTS.md) guides. Updated `AGENTS.md`, `.gitignore` and `docs/{PROGRESS,TESTING_PLAN,BASELINE_RESULTS,BUG_TRACKER,CHANGELOG,NEXT_STEPS,DEVELOPMENT_PLAN}.md`. The two Phase 0 context and architecture records are unchanged.
- Installed the existing sharp test dependency locally in ignored android/node_modules. Outputs stay under ignored `benchmarks/runs/<UTC>/`. The audited full run is `20261222T110253.767659Z`, following quick run `20261222T105839.442864Z`. The earlier development draft is superseded. The local dashboard was inspected in Safari.

### Phase 1 results and decisions

| Measure | Phase 0 desktop / JS | Phase 1 desktop / JS |
|---|---|---|
| Reference dimensions | 18/64 each | 18/64 each |
| English aligned cells | 1356/1356 each | 1356/1356 each |
| Arabic aligned cells | 1315 and 1338 of 1356 | 1315 and 1338 of 1356 |
| Strict paths from images | 177 and 179 of 656 | 177 and 179 of 656 |
| Direct reference paths | 656/656 each | 656/656 each |
| Desktop synthetic processing fps / p95 | 136.33 / 9.02 ms | 134.14 / 10.02 ms |

All 128 original engine-image records matched the frozen baseline. The new suite evaluated 371 images and 13 synthetic sequences per engine. Generated clean validation dimensions were 8/44 desktop and 16/44 JS. Keep split families together and tune only on development. See [measurements](BASELINE_RESULTS.md) for scores, denominators, timing scope and hardware limits.

Full ledger of 263 entries — 235 PASS, 21 XFAIL, three FAIL, two SKIP, two HARDWARE, zero XPASS or UNAVAILABLE. Quick had two FAIL. Both commands exit 1 while the unexpected failures persist. The [six original defects](BUG_TRACKER.md) remain open, affecting stale paths, orientation, dimensions, Arabic cells, mirror diagnostics and repeated shapes. The new open failures are desktop acceptance of an empty table, JS acceptance of a number table and a missing JS path after rapid motion. Keep them visible. Physical camera, real WebView, independent photographs and full intermediate diagnostics remain pending.

### Phase 1 reproduction

From the repository root, use [setup and command details](TESTING_GUIDE.md). Run each command separately so failures are visible. The final comparison command uses the recorded Phase 1 output on this machine. On a new machine use a new full run as the comparison input.

```bash
git status --short --branch
python3 -m unittest discover -s tools -v
python3 tools/run_tests.py --quick
python3 tools/run_tests.py --all
open "$(ls -dt benchmarks/runs/*/index.html | head -1)"
python3 tools/run_tests.py --all --compare benchmarks/runs/20261222T110253.767659Z
```

**Phase 1 handoff, now completed** — Run `python3 tools/run_tests.py --desktop --detection --regression --split development` and inspect framed and frameless rejection points in `desktop/ar_wordsearch/grid.py` before testing a second candidate based on letter positions. Preserve the existing framed route and compare false acceptances alongside coverage. See [the proposed plan](NEXT_STEPS.md).

Suggested Phase 1 commit message — `test: add reproducible WordLens benchmarks and regression dashboard`

## Phase 0 history

Phase 0 completed before approval of Phase 1. Audited clean main at `9d1b5b3`. No application, test, fixture, archived result or build configuration changes. No commit, push or device installation.

### Audit work

Reviewed both implementations, guides in both languages, discussion notes, development logs, build and test code, archived evidence and fixtures. Ran the existing suites, numerical and bonus comparisons, synthetic video, CLI export, snapshot scoring, Android test build and packaged smoke test in a disposable copy. Reproduced the historical image protocol, added an independent desktop measurement, checked all transcribed paths and investigated negative, stale-result and mirrored-display cases. Reran the image commands from the testing plan.

**Added files** — `AGENTS.md` and `docs/{PROJECT_CONTEXT,ARCHITECTURE,DEVELOPMENT_PLAN,TESTING_PLAN,BASELINE_RESULTS,BUG_TRACKER,CHANGELOG,PROGRESS,NEXT_STEPS}.md`.

### Phase 0 benchmarks

| Measure | Archived | Current |
|---|---|---|
| JS dimensions, exact Arabic and English paths on aligned boards | 18/64, 87/92, 92/92 | 18/64, 87/92, 92/92 |
| Desktop dimensions, exact Arabic and English paths on aligned boards | No equivalent 64-image report found | 18/64, 85/92, 92/92 |
| Standalone reference paths | JS 656/656 | Both 656/656 |
| Python tests / synthetic median processing fps | 25 passed / 137.00 | 25 passed / 136.33 |
| Mobile sample and synthetic motion checks | 600 cells per rotation, 29/29 frames per sample | Same, all three npm scripts passed |

See [baseline](BASELINE_RESULTS.md) for cell accuracy, timing, denominators and evidence limits. All live camera and device measurements remain pending.

### Audit decisions

Keep both engines classical, local and independent. Freeze the original examples. Keep strict results separate from tentative paths, detection failures separate from aligned recognition, and synthetic timing separate from real-time display. The [bug tracker](BUG_TRACKER.md) covers stale partial replacements, wrong tentative orientation, unsupported geometry, Arabic border and dot errors, mirrored debug coordinates and non-letter grids. At audit time full intermediate export, unseen validation and physical evidence were pending.

The [one-off commands](TESTING_PLAN.md#reproduce-the-64-image-audit) provided the cross-check for the Phase 1 evaluator.

### Original audit checks

From the repository root with the audited Python and Node installations, run the following quick checks. Use [the complete isolated sequence](TESTING_PLAN.md#existing-checks-in-a-disposable-copy) for Android, full evaluations and commands that write output.

```bash
git status -sb
node fixtures/check-paths.js
(cd desktop && python3 -m unittest discover -s tests -v)
```

Suggested Phase 0 commit message — `docs: audit WordLens engines and record reproducible Phase 0 baselines`
