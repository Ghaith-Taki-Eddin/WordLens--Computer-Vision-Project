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
