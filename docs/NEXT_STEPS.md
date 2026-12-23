# Next steps

Phase 2B is complete. The owner separately approved Android synchronization and its v1.1.0 testing build; that work is complete and recorded in the [Android report](ANDROID_V1_1_REPORT.md). **Phase 2C is still pending explicit approval.** Preserve the full local comparison run `20261222T223941.854189Z` and Android run `20261223T102521.508984Z`.

## Immediate Android follow-up

The signed APK is in `releases/android/v1.1.0/`. Its certificate is a newly generated local testing identity, so do not assume it can update an existing installation. The Android 16 emulator had no existing WordLens package; install and launch succeeded there. No physical camera/device performance claim is made.

1. If an Android 8+ physical test phone has no existing WordLens install, install the APK and follow [the Arabic installation guide](../releases/android/v1.1.0/INSTALLATION_GUIDE_AR.md).
2. If WordLens is already installed, do not uninstall it to test this APK. Obtain the old signing key or compare fingerprints first; Android rejects an in-place update signed by a different identity.
3. Use [the physical camera checklist](MANUAL_CAMERA_TESTS.md). Record device model, Android/WebView versions, camera resolution, processing FPS and per-stage timings separately from synthetic results.
4. Track BUG-08 and BUG-09 without weakening their tests. Preserve BUG-01/02/04/06 evidence and the full ledger categories in the report.
5. Continue only after approval for a distinct phase. The proposed Phase 2C content-validation work below is not authorized by the Android approval.

## Proposed Phase 2C · Content validation

1. After approval, reproduce the framed circle acceptance with `python3 tools/run_tests.py --desktop --negative --regression --split development`. Compare the framed and fallback decisions on repeated letters, shapes, number tables and valid ruled puzzles. The framed candidate currently bypasses all fallback checks.
2. Build independent development controls with varied fonts, scales, rotations, lighting, texture and repetition. Include low-diversity valid puzzles to quantify false rejection. Keep words and truth out of the acceptance decision.
3. Evaluate inexpensive character evidence and shape variation for both routes. Compare cost and error rates incrementally. Avoid repeated heavy checks while tracking. Report grid and word false positives separately.
4. Preserve all 64 dimensions and previously correct cells and paths. Compare the 17 controls, page checks, rectangular geometry, tracking and timing. Freeze choices before running the full suite against 2B. Keep physical checks separate.

Corner and cell refinement is deferred to 2D and recognition to Phase 3. Android synchronization is complete for this release; later mobile work should focus on approved follow-up, physical-camera evidence and documented regressions rather than re-porting the same detector. Use the [manual camera checklist](MANUAL_CAMERA_TESTS.md) for physical evidence. Reset after changing pages during a demonstration.
