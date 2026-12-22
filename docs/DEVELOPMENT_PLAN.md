# Development phases and release gates

The owner approved only Phase 2A of the four detection subphases. Wait for authorization before 2B. Each later phase requires validation, documented before/after evidence and an updated progress handoff before moving on.

| Phase | Scope | Validation gate |
|---|---|---|
| 0 · Complete | Audit, reproduce benchmarks, document limitations | Existing tests, clean dataset and focused probes recorded |
| 1 · Complete | Reusable offline evaluators for both engines, strict versus tentative scoring, timings, reproducible negative and replacement tests | Reproduce Phase 0 per case, preserve labels, establish a separate holdout and record known failures |
| 2A · Complete | Desktop framed dimensions 5–20 on independent axes | [Phase 2A evidence](PHASE_2A_REPORT.md), paired recognition retention, rectangle orientation, homographies, timing and controls |
| 2B · Pending approval | Borderless candidate generation from character locations | Preserve 32/32 framed. Report paired reference recovery, rectangles, weak evidence and false acceptances. |
| 2C · Pending | Content validation and rejection of non-puzzles | Compare blank, table, numeral, shape, circle and text controls. Count false grids and false words separately. |
| 2D · Pending | Corner refinement and cell segmentation | Compare measured center errors, corner drift and Arabic perimeter contamination against 2A. |
| 3 | Refine inner-edge selection, Arabic body and dot segmentation, English font and blur robustness | Report per-letter confusion, score distributions and positions across fonts. Test known edge cases and unseen layouts. |
| 4 | Validate orientations and exact, tentative and free search | Preserve all 656 standalone paths, test all-absent lists, overlaps, reused cells and repeated-letter costs |
| 5 | Suppress stale overlays, improve local change checks, mirror diagnostics and optional stage export | Test partial swaps, full swaps, hand cover, reset, drift, loss, capture, CPU, RSS and physical camera latency |
| 6 | Port validated algorithms independently to Android | Node regression, signed test build, real WebView and camera, lifecycle and export checks |
| 7 | Final regression and academic evidence | Compare both engines with baseline and unseen validation. Separate live, decoded and simulated results. Update logs and limitations. |

First priorities are reproducibility, wrong-result regressions and grid coverage. Avoid FFT range changes in isolation. Keep existing working hypotheses as candidates. Test character-center geometry, including dot grouping, against projection profiles and geometric residuals. Cache diagnostic output only when enabled.

Engineering targets are 100% dimensions and exact clean paths, 100% standalone search, at least 99% English and 98% Arabic cells, no false positives in controlled negatives, prompt overlay removal and stable 30 fps tracking on measured hardware. Report misses and denominators even when progress is partial.
