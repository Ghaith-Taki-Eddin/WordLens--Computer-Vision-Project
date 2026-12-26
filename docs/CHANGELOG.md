# Change log

## 2026-12-22 · Phase 0 audit

Added contributor instructions and nine English project records. Reproduced desktop, Android engine, packaging, numerical, search and synthetic video results on revision 9d1b5b3. Documented partial replacement, all-absent orientation, detector, Arabic segmentation and mirror diagnostics. No changes to application code, tests, archived reports or fixtures. No physical camera validation. No commit or push.

## 2026-12-22 · Phase 1 testing and benchmarks

Added the unified local runner and its six invariant tests, Python and Node adapters, a frozen Phase 0 reference, deterministic bilingual layouts, split robustness families, negative and historical probes, isolated search stress tests, synthetic motion, timestamped JSON and CSV exports, and an offline HTML dashboard. Added setup, benchmark and camera guides and excluded local runs from Git. Original application, fixtures and archived results remain unchanged.

The full run matched Phase 0 on all 128 reference evaluations. It reproduced six known defects in 21 checks and found three additional failures involving an empty table, a number table and fast motion. See [measurements](BASELINE_RESULTS.md) and [findings](BUG_TRACKER.md). Camera checks remain pending. No commit, push or deployment.

## 2026-12-22 · Phase 2A framed detection

Changed desktop grid.py to estimate 5–20 on each axis, suppress intersecting rules together, qualify Fourier peaks by separation and phase, check printed border strokes and prioritize supported large frames. Added optional detector traces, a development geometry sweep, the pre-edit CSV and [technical report](PHASE_2A_REPORT.md). Updated the phase handoff, architecture and findings.

Reference frames improved from 18/32 to 32/32 and strict paths from 177/656 to 319/656. No previously correct reference cell or strict path was lost. All 30 held-out clean frames passed. One fewer negative image was accepted. The only two unexpected failures remain on unchanged Android. No changes to the reader, search, tracking, rendering, Android, original tests or fixtures. No physical session, commit or push.

## 2026-12-23 · Phase 2B borderless detection

Added an independent glyph-based projective lattice fitter after the existing desktop framed detector. Extended the optional trace tool with component, direction, graph and inlier views. Added development, orientation, full-page, timing and negative controls and [recorded the evidence](PHASE_2B_REPORT.md). Updated handoff and architecture records.

Desktop improved from 32/64 to 64/64 reference dimensions and 319/656 to 645/656 strict paths. All framed predictions were preserved. 44/64 boards were fully correct. The framed circle control and two unexpected Android failures remain. No device or camera validation, commit or push.

## 2026-12-23 · Android synchronization and v1.1.0 testing release

Ported the completed desktop 2A/2B detection behavior to the Android JavaScript engine while keeping framed detection first and preserving the desktop implementation. Added a 5–20 framed route with joint line removal and geometric/frequency scoring, plus a borderless route using connected components, Arabic mark grouping, reciprocal glyph neighbors, lattice fitting, RANSAC and virtual boundaries. Improved mobile allocation/frame gating and added hidden diagnostic telemetry to the UI and JSON export. Updated the Android version to 1.1.0 (version code 2), and added password-file/alias handling to the direct SDK signing script.

On the 64 references, Android improved from 18/64 to 64/64 dimensions, from 2,694/11,360 to 11,213/11,360 exact cells, and from 179/656 to 631/656 exact paths. Desktop Phase 2B remains 64/64, 11,208/11,360 and 645/656. Android passed all three Node checks; the complete ledger remains non-clean due to BUG-08 and BUG-09. A locally signed APK was aligned and signature-checked, then installed and launched on an Android 16 emulator. No physical-phone validation occurred, and the local testing certificate is not established as compatible with any existing install. Phase 2C remains pending; no commit, push or Play publication.

## 2026-12-26 · Source comment cleanup

Removed 65 explanatory comments from 20 source and test/tool files; preserved executable statements, Python docstrings, shebangs, fixtures, reports and AI-assistance disclosures. The before/after quick suites matched all 226 image evaluations and retained the same five failing checks. No functional or Phase 2C changes. See [maintenance validation](PROGRESS.md#maintenance--2026-12-26).

## 2026-12-26 · Academic submission report

Added the consolidated [academic project report](PROJECT_REPORT.md), linking the implementation, mathematical methods, course tasks, benchmark evidence and documented limitations. Updated the root English and Arabic readmes to distinguish current results from the original baseline.
