# WordLens Android v1.1.0

- Package: `app.wordlens.camera`
- Version code: `2`
- Minimum Android version: Android 8.0 (API 26)
- Offline, classical computer vision; CAMERA is the only declared permission.

## Highlights

- Ported the validated desktop 5–20 framed and borderless detection improvements while retaining framed-first detection.
- Added rectangular grid support, perspective fitting and virtual boundaries for borderless grids.
- Added optional in-app diagnostics and diagnostic JSON export.
- Reused selected image buffers and skipped duplicate camera timestamps where available.

## Validation and limitations

The 64-image benchmark detected all 64 dimensions, recognized 11,213/11,360 cells and found 631/656 exact word paths. The complete test ledger still has two failures (digit-only table accepted and fast-motion reacquisition without final paths); see `TEST_RESULTS.md`.

The APK was installed and launched on an Android 16 emulator. No physical phone or camera test was performed. A new local testing signing key was required; this build is not guaranteed to update an existing installation signed by another key. Do not uninstall an existing app merely to try it.

This is a local testing build, not a Play Store release.
