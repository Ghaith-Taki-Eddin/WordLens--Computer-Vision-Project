# Android v1.1.0 synchronization report

**Status:** Android synchronization of the completed desktop Phase 2A/2B work is complete. Phase 2C has not started and remains pending separate owner approval. No commit, push or Play Store publication was made.

## Scope and implementation

The desktop implementation and its baseline were preserved. Android keeps the framed detector as the first, fast path and tries a borderless detector when framed hypotheses do not qualify. The mobile app remains an offline classical computer-vision implementation; it adds no external OCR, pretrained model, cloud inference, Internet permission or new Android permission.

| File | Change |
|---|---|
| `android/app/src/main/assets/vision.js` | Ported 5–20 independent axis-frequency scoring, joint rule removal, cell phase/occupancy and frame evidence; added component statistics, Arabic mark/body grouping, reciprocal directional neighbors, lattice clusters, projective RANSAC, virtual boundaries and borderless candidate scoring. |
| `android/app/src/main/assets/tracking.js` | Reused flow buffers, propagated detection method and timing telemetry, preserving the existing tracking state machine. |
| `android/app/src/main/assets/app.js` | Added hidden developer diagnostics, JSON diagnostics, grayscale-buffer reuse, duplicate-video-frame suppression and 5–20 help text. |
| `android/app/src/main/assets/index.html`, `style.css` | Added a diagnostics panel that is hidden by default. |
| `android/app/src/main/AndroidManifest.xml` | Set version name 1.1.0 and version code 2. Package remains `app.wordlens.camera`, label WordLens, min SDK 26, target SDK 35, CAMERA-only permission. |
| `android/build.sh` | Added configurable alias/password-file signing and refusal to silently create a missing externally configured keystore. |
| `android/tests/app-smoke.js` | Added smoke assertions for version and diagnostics. |
| Project and Android documentation | Updated architecture, progress, bug status, next steps, change log and both Android readmes; added this report and release materials. |

### Detection and diagnostics

The framed detector jointly suppresses long rules, analyzes independent 5–20 periodicity on both axes, and scores candidate geometry, phase, occupancy and printed-frame evidence. The fallback finds connected ink regions, groups Arabic marks with their bodies, builds reciprocal directional neighbors, estimates pitches and lattice offsets, fits a projective model with RANSAC and extrapolates virtual grid boundaries. Corrected geometry enters the existing reader; reference dimensions, IDs, answers and paths do not participate in inference.

The optional tracking-rail diagnostic shows version, current dimensions, Framed/Borderless method, SEARCH/LOCK/READ/TRACK/LOST state, camera or frame resolution, processing FPS, detection/read/tracking duration, character and found/uncertain-word counts, and recognition-similarity statistics. It remains hidden during normal use. JSON export includes diagnostics; original-frame and annotated-result export remain available.

Buffer reuse and unique-frame gating reduce avoidable work, but no real phone performance measurement was obtained. The benchmark's 24-FPS synthetic-video setting and host-side processing timings are not camera throughput claims.

## Validation results

### Reference corpus against Desktop Phase 2B

Full Android run: [`20261223T102521.508984Z`](../benchmarks/runs/20261223T102521.508984Z/). Desktop comparison baseline: [`20261222T223941.854189Z`](../benchmarks/runs/20261222T223941.854189Z/).

| Measure | Original Android | Android 1.1.0 | Desktop Phase 2B |
|---|---:|---:|---:|
| Reference dimensions | 18/64 | 64/64 | 64/64 |
| Correct reference cells | 2,694/11,360 | 11,213/11,360 (98.7%) | 11,208/11,360 (98.7%) |
| Exact reference paths | 179/656 | 631/656 (96.2%) | 645/656 (98.3%) |
| False exact reference paths | 4 | 0 | 0 |

English recognition was 5,680/5,680 cells and 328/328 exact paths. Arabic was 5,533/5,680 cells and 303/328 exact paths (97.4% cell accuracy, 92.4% exact paths). The expanded corpus records 109 ش-to-ض substitutions; Arabic dot recognition remains a known issue. No expected dimensions or reference answers were hardcoded or altered.

Other geometry checks:

- Rectangular orientation tests: 72/72 correct dimensions, 204/228 exact paths, zero false paths.
- Full-page PDF detection: 64/64 correct dimensions, 11,289/11,360 correct cells and 653/656 exact paths, zero false paths.
- The generated and historical probe ledger records five XPASS cases for 5×5, 18×18, 20×20, and framed/borderless 10×10 grids.

### Automated tests and tracking

`npm --prefix android test` passed `check.js`, `motion.js` and `app-smoke.js`. The puzzle checks passed all four rotations for the classic 10×10, 12×12 desk, Arabic 10×10 and 16×16 bend fixtures. The motion simulation retained tracking for 29/29 measured frames on each of four puzzle types. The smoke test covered offline startup, RTL, puzzle switching, path cycling, 13 Vision Lab modes, letter inspection, simulated media, pause and close.

The full framework ledger is **118 PASS, 5 XPASS, 4 XFAIL, 2 FAIL, 2 SKIP, 1 HARDWARE**. The run exits nonzero because the two failures remain; none were hidden or reclassified.

| Status | Findings |
|---|---|
| FAIL | BUG-08: number-only table accepted as 10×10 (zero exact false paths). BUG-09: fast-motion test ends without paths; no stale paths shown in that sequence. |
| XFAIL | BUG-01 stale partial replacement (60/60 frames); BUG-02 wrong orientation selected using tentative MOON; BUG-04 Arabic dot substitutions (109 ش→ض); BUG-06 circle array accepted as 10×10. |
| XPASS | Five historical BUG-03 probes for supported 5–20 framed and borderless dimensions now pass. Original expectations were not changed. |
| SKIP | Two desktop-only cases, BUG-04 border and BUG-05 mirrored diagnostic geometry. |
| HARDWARE | Physical camera check requires a real device and remains unrun. |

Synthetic benchmark video tracking varied by scenario: stationary, slow, rotation, perspective, distance, partial cover and lighting each reported full tracking rate; fast movement reported 43.5%, blur 34.8%, replacement 78.3%, and full cover/removal 69.2%. Partial replacement retained a stale result for 60/60 frames. These are framework simulations, not camera measurements.

### Emulator and APK verification

An existing configured Android 16/API 36 emulator had no `app.wordlens.camera` package installed. The APK installed successfully, `MainActivity` launched and remained the resumed activity, and the process was alive with no startup `FATAL EXCEPTION` or AndroidRuntime error in the checked log window. This is a non-destructive emulator check, not physical-device testing.

- Package: `app.wordlens.camera`; application label: WordLens.
- Version: `1.1.0`, version code `2`.
- Minimum SDK: 26 (Android 8.0); target SDK: 35.
- Declared permission: CAMERA only; no INTERNET permission.
- Alignment: `zipalign -c 4` passed.
- Signature: `apksigner verify --verbose --print-certs` passed with APK Signature Scheme v2 and v3.
- Certificate SHA-256: `b66b8e4ea6072f2f1f2a527a9bfc59ab19191ac4d2f6661420dd853cdf6359b8`.
- APK size: 483,892 bytes.
- APK SHA-256: `e2240fc15023029ae6c0baa2060f16c2750246e5f82cd114a0bf17a245e72d40`.
- Bundled web document hash equals the freshly packed `android/build/assets/WordLens.html`; feature probes confirmed the modern framed/borderless functions, version and debug panel were bundled.

The release signing identity is a persistent local testing key because no original keystore or prior APK was found. There was no old certificate fingerprint to compare. Therefore direct update compatibility with an existing installation is **not established**; if that installation has another signer, Android will reject the update. Do not uninstall it or clear its data just to test this APK. Install only where WordLens is not already installed, or obtain the original signing key for a compatible update.

## Files and reproduction

Release artifacts:

- [`WordLens-v1.1.0.apk`](../releases/android/v1.1.0/WordLens-v1.1.0.apk)
- [`RELEASE_NOTES.md`](../releases/android/v1.1.0/RELEASE_NOTES.md)
- [`TEST_RESULTS.md`](../releases/android/v1.1.0/TEST_RESULTS.md)
- [`INSTALLATION_GUIDE_AR.md`](../releases/android/v1.1.0/INSTALLATION_GUIDE_AR.md)
- [`SHA256SUMS.txt`](../releases/android/v1.1.0/SHA256SUMS.txt)

Reproduce the Node tests and package checks from the repository root:

```bash
npm --prefix android test
python3 tools/run_tests.py --all --compare benchmarks/runs/20261222T223941.854189Z
"$HOME/Library/Android/sdk/build-tools/36.1.0/zipalign" -c 4 releases/android/v1.1.0/WordLens-v1.1.0.apk
"$HOME/Library/Android/sdk/build-tools/36.1.0/apksigner" verify --verbose --print-certs releases/android/v1.1.0/WordLens-v1.1.0.apk
shasum -a 256 releases/android/v1.1.0/WordLens-v1.1.0.apk
```

Physical phone checks still required: camera permission, live focus/exposure, FPS and stage timings, camera switching, torch, freeze/resume, image import/export, Arabic/English UI and grids, rotations/perspective, track loss/reacquisition, replacement, memory over a long session and JSON diagnostic capture.
