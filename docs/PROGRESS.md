# WordLens progress · 2026-12-22

## Current phase

Phase 1 complete. The owner authorized test infrastructure only. **Wait for explicit approval before starting Phase 2.** Branch main, revision `9d1b5b3`, local documentation and testing changes uncommitted. Application, original fixtures and archived results unchanged. No push, device installation or physical trial.

## Latest work and files

- Added `tools/run_tests.py`, `tools/test_bench.py` and `tools/bench/{data.py,engines.py,worker.js,checks.py,motion.py,scoring.py,report.py,dashboard.html,phase0.json}`. The two independent adapters receive pixels and public solver inputs. Only the evaluator sees labels. Legacy commands that write results use temporary copies.
- Added [testing](TESTING_GUIDE.md), [benchmark](BENCHMARK_GUIDE.md) and [physical camera](MANUAL_CAMERA_TESTS.md) guides. Updated `AGENTS.md`, `.gitignore` and `docs/{PROGRESS,TESTING_PLAN,BASELINE_RESULTS,BUG_TRACKER,CHANGELOG,NEXT_STEPS,DEVELOPMENT_PLAN}.md`. The two Phase 0 context and architecture records are unchanged.
- Installed the existing sharp test dependency locally in ignored android/node_modules. Outputs stay under ignored `benchmarks/runs/<UTC>/`. The audited full run is `20261222T110253.767659Z`, following quick run `20261222T105839.442864Z`. The earlier development draft is superseded. The local dashboard was inspected in Safari.

## Results and decisions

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

## Resume

From the repository root, use [setup and command details](TESTING_GUIDE.md). Run each command separately so failures are visible. The final comparison command uses the recorded Phase 1 output on this machine. On a new machine use a new full run as the comparison input.

```bash
git status --short --branch
python3 -m unittest discover -s tools -v
python3 tools/run_tests.py --quick
python3 tools/run_tests.py --all
open "$(ls -dt benchmarks/runs/*/index.html | head -1)"
python3 tools/run_tests.py --all --compare benchmarks/runs/20261222T110253.767659Z
```

**Exact next development step after approval** — Run `python3 tools/run_tests.py --desktop --detection --regression --split development` and inspect framed and frameless rejection points in `desktop/ar_wordsearch/grid.py` before testing a second candidate based on letter positions. Preserve the existing framed route and compare false acceptances alongside coverage. See [the proposed plan](NEXT_STEPS.md).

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
