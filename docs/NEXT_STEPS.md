# Next steps

Phase 1 is complete. The original follow-up work now has a repeatable 64-image benchmark, independent engine adapters, input isolation tests, regression probes, generated rectangular layouts and split validation. Unseen font families and independent photographs remain pending. Review [progress](PROGRESS.md), [open findings](BUG_TRACKER.md) and the [phase gates](DEVELOPMENT_PLAN.md). Wait for explicit owner approval before changing any application code.

## Proposed Phase 2 · Grid detection

1. Preserve the latest full result for comparison. Start with `python3 tools/run_tests.py --desktop --detection --regression --split development`. In `desktop/ar_wordsearch/grid.py`, inspect candidate rejection on 5×5, 18×18, 20×20, frameless 10×10 and rectangular inputs alongside the empty, numeral and circle controls. Record where usable geometry is lost.
2. Keep the existing framed candidate. Evaluate a second candidate from grouped glyph centers, robust row and column spacing and lattice residuals. Account for Arabic marks and remove long ruling evidence only in the candidate analysis. Estimate the two dimensions independently over 5–20.
3. Rank competing hypotheses using occupancy, projection evidence, geometric consistency and letter support. Reject ambiguous shapes and tables. Keep answers, filenames and target dimensions outside inference. Change one component at a time and record accuracy, incorrect acceptances, corner error and latency on development cases.
4. Freeze choices before running both engines with `--all --compare` against Phase 1. Review paired changes, all negative inputs, the 656 direct paths, Arabic edge cells and any new tracking failures. Update project records before proceeding. Keep Android implementation work on its own phase schedule.

For the current demo, use a well-lit framed board in range. Reset after a page change. Treat question marks as tentative. Collect actual camera evidence following the [manual checklist](MANUAL_CAMERA_TESTS.md).
