# WordLens v1.1.0 test results

## Automated suite

`npm --prefix android test`: passed `check.js`, `motion.js` and `app-smoke.js`.

The full benchmark is `benchmarks/runs/20261223T102521.508984Z/`; it compared against the Desktop Phase 2B run `benchmarks/runs/20261222T223941.854189Z/`.

| Metric | Android v1.1.0 | Desktop Phase 2B |
|---|---:|---:|
| Reference dimensions | 64/64 | 64/64 |
| Exact cells | 11,213/11,360 | 11,208/11,360 |
| Exact paths | 631/656 | 645/656 |
| False exact paths on references | 0 | 0 |
| 72 rotated rectangle dimensions | 72/72 | 72/72 |
| Rotated rectangle exact paths | 204/228 | — |
| Full-page PDF dimensions | 64/64 | 64/64 |
| Full-page PDF exact paths | 653/656 | — |

English references: 5,680/5,680 cells and 328/328 exact paths. Arabic references: 5,533/5,680 cells and 303/328 exact paths.

The full status ledger is 118 PASS, 5 XPASS, 4 XFAIL, 2 FAIL, 2 SKIP and 1 HARDWARE. The run is not a clean pass:

- **FAIL BUG-08:** digit-only table detected as 10×10; zero exact false paths.
- **FAIL BUG-09:** simulated fast movement ends without a path.
- **XFAIL:** BUG-01 stale partial replacement, BUG-02 tentative wrong orientation, BUG-04 Arabic dot substitutions, BUG-06 circle-array false detection.
- **XPASS:** five BUG-03 dimension probes now detect successfully; expectations were not weakened.
- **SKIP:** desktop-only BUG-04 border and BUG-05 mirrored-marker tests.
- **HARDWARE:** physical-camera test not run.

Synthetic `motion.js` retained tracking on all 29/29 measured frames for each of four fixtures. Benchmark scenarios are varied: fast-motion tracking rate 43.5%, blur 34.8%, replacement 78.3%, and partial replacement retained stale output for 60/60 frames. Synthetic motion does not predict physical camera performance.

## Emulator and package checks

- Installed and launched on the configured Android 16/API 36 emulator; the package was absent beforehand.
- `MainActivity` remained resumed; no startup fatal exception was found in the checked log window.
- Package `app.wordlens.camera`; version 1.1.0/code 2; min SDK 26; target SDK 35.
- CAMERA is the only permission. No INTERNET permission.
- `zipalign -c 4`: passed.
- `apksigner verify`: v2 and v3 passed.
- Certificate SHA-256: `b66b8e4ea6072f2f1f2a527a9bfc59ab19191ac4d2f6661420dd853cdf6359b8`.
- APK: 483,892 bytes; SHA-256 `e2240fc15023029ae6c0baa2060f16c2750246e5f82cd114a0bf17a245e72d40`.
- Packaged HTML SHA-256 matched the fresh build bundle; core framed/borderless and debug UI strings were verified inside it.

No physical device was available or tested. The emulator launch is not evidence for camera, flashlight, autofocus, real-time FPS or sustained memory behavior.
