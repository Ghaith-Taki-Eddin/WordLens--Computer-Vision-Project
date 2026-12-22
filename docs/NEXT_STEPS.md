# Next steps

Phase 2B is complete. **Wait for explicit owner approval before Phase 2C.** Read [progress](PROGRESS.md), [the detector report](PHASE_2B_REPORT.md), [open issues](BUG_TRACKER.md) and [phase gates](DEVELOPMENT_PLAN.md). Preserve the full local comparison run `20261222T223941.854189Z`.

## Proposed Phase 2C · Content validation

1. After approval, reproduce the framed circle acceptance with `python3 tools/run_tests.py --desktop --negative --regression --split development`. Compare the framed and fallback decisions on repeated letters, shapes, number tables and valid ruled puzzles. The framed candidate currently bypasses all fallback checks.
2. Build independent development controls with varied fonts, scales, rotations, lighting, texture and repetition. Include low-diversity valid puzzles to quantify false rejection. Keep words and truth out of the acceptance decision.
3. Evaluate inexpensive character evidence and shape variation for both routes. Compare cost and error rates incrementally. Avoid repeated heavy checks while tracking. Report grid and word false positives separately.
4. Preserve all 64 dimensions and previously correct cells and paths. Compare the 17 controls, page checks, rectangular geometry, tracking and timing. Freeze choices before running the full suite against 2B. Keep physical checks separate.

Corner and cell refinement is deferred to 2D, recognition to Phase 3 and mobile synchronization to Phase 6. Use the [manual camera checklist](MANUAL_CAMERA_TESTS.md) for physical evidence. Reset after changing pages during a demonstration.
