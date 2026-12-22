# WordLens benchmark protocol

## Reproducible inputs

The immutable Phase 0 snapshot in `tools/bench/phase0.json` records the Git revision, corpus digest, per-image detected rows, detected columns, correct cells and exact reference paths, in that order. JavaScript values come from the verified original CSV. Desktop values come from the Phase 0 audit table and its framed-only results. Tests check the aggregate totals. The runner compares each original image to that engine's own baseline. It flags declines on previously aligned grids and newly returned wrong dimensions on formerly rejected images.

The 64 reference PNGs comprise 32 pairs with identical letters. They stay together in the reference corpus. The JS still benchmark disables close matches on these images, following Phase 0. Desktop uses normal orientation and retains tentative hits separately. Generated and negative tests exercise the normal tolerant straight mode. Both engines consume only image data, language, mode and query list. The separate search tests intentionally supply transcriptions.

The synthetic generator seeds a NumPy stream by seed, split, layout index, language and series. Layouts are independent of iteration order. Three planted words per board are checked by a separate ray enumerator that also finds incidental additional paths. Checks validate matrix dimensions, text, paths and geometry. Generated centers are intended glyph centers, with raster rounding possible. The corners specify the nominal inner grid. Each derivative keeps its parent ID and split. A split collision on identical matrices raises a failure. The original cases and laboratory controls are distinct from these splits.

The default full suite includes 88 synthetic clean cases, four additional robustness parents with 51 derivatives each, ten non-puzzle controls, one all-absent board and 64 reference images. That is 371 inputs and 742 evaluations across two engines. A full tracking run adds 391 frame calls per engine. No generated videos are required on disk. Individual synthetic layouts cycle outer-only, ruled and absent borders. The pitch spans 43–60 px, margin 25–84 px, external lines 2–7 px, and per-axis jitter up to 3 px. Font family and weight cycle over available faces. These factors are sampled, not a full factorial experiment. The validation boards are unseen layouts. They may share font families and vocabulary with development data. Do not select thresholds on validation results.

## Transformations

Every single perturbation starts with the same clean input for its parent. Level numbers describe parameter settings. Their effects need not be monotonic. Full runs add rotations at 0°, 90°, 180°, 225°, 270°, 315° and 360°. Parameters, projected corners, centers and transformation matrices where applicable are stored with each result. A clean input implies identity.

| Variation | Level 1 | Level 2 | Level 3 |
|---|---:|---:|---:|
| Rotation in degrees | 12 | 47 | 135 |
| Perspective displacement fraction | .04 | .10 | .18 |
| Image scale | .85 | .60 | .35 |
| Glyph size multiplier | .90 | .76 | .58 |
| Gaussian sigma in pixels | .7 | 1.4 | 2.2 |
| Horizontal blur length | 3 | 7 | 13 |
| Noise standard deviation | 5 | 14 | 30 |
| Brightness offset | −25 | −65 | −115 |
| Contrast around 128 | .80 | .50 | .25 |
| Light gradient drop | .25 | .55 | .85 |
| Shadow intensity drop | .20 | .45 | .75 |
| Occluded image fraction | .04 | .12 | .25 |
| Surrounding background noise sigma | 15 | 45 | 75 |
| JPEG quality | 80 | 40 | 12 |

Two combinations follow the single tests. They combine rotation, noise and JPEG at level 1, then perspective, shadow and motion blur at level 2. Reproduce results with the same seed, font files, test source and dependencies. Quality targets apply to readable, clean inputs. Keep extreme cases in the report.

## Scores

- Detection counts any returned grid separately from exact dimensions. Negative controls report false detections separately from false words. The absent list is verified on a real grid and tests tentative and exact results separately.
- Cells compare exact positions only when dimensions agree. Zones are disjoint. The four corners are separate from other perimeter cells. Missing and undercounted signed Arabic marks are diagnostics. Undercounts may be consistent with merging but do not prove it. Similarity bins use tenths clipped to 0–9. These are uncalibrated scores.
- The observed category identifies the first demonstrated issue. Orientation needs a cyclic corner match with mean error below 10% of side length. A full-span strip up to three pixels wide selected as a body or mark in a desktop Arabic error is segmentation evidence. Other cell mismatches are recognition errors with unresolved underlying causes. A path error on a fully correct board is a search error. Unsupported causal inference stays unknown. Video failures have separate tracking records.
- An exact hit requires the word and its ordered zero-based path. Multiple occurrences count separately. Query duplicates are collapsed by word. Predicted paths on a wrong grid receive no credit and count as false paths. Precision = TP/(TP+FP), recall and exact path recovery = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Undefined ratios are null. Tentative matches are scored separately. Repeated-letter DFS runs in a subprocess with a 12-second limit and a bounded 3×3 board. All valid six-cell permutations are verified independently.
- Synthetic tracking uses 24 fps and 640×640 frames. The first seven frames are stable. Disturbances start at frame 7. Temporary covers and removal end before frame 17. Partial replacement lasts 60 frames. A pose is tracked when available on a visible board from frame 4 onward. A correct solution also needs the expected visible word path. Reacquisition counts frame intervals from reappearance, full replacement or first unexpected path loss until a correct path returns. Null can mean no loss or no recovery. Check reacquisition_required and the frame log. Stale duration counts visible incorrect paths, excluding fully masked paths.
- Corner error compares pose corners with known inner corners. Drift is the change in corner residuals between first and last valid poses. Overlay error uses projected word centers on frames with the correct path. It measures geometric alignment, not canvas compositing or hand-mask quality. Counts are read samples and multi-orientation solve decisions. Each such solve normally searches four rotations. Mobile solves every accepted read. Desktop waits for the vote.

## Timing and output

Desktop image time covers Engine.process including preprocessing, rendering and legend. Android time covers the JS solver or tracker in Node after grayscale conversion. It excludes WebView rendering. Both exclude file loading, generation, IPC, scoring, visualization in the report and disk export. Search timings measure the search function. Medians and p95 use NumPy percentiles. Cold template costs can appear on initial samples. A single run does not establish a hardware speedup.

| Output | Use |
|---|---|
| metadata.json | Timestamp, versions, device, Git state, configuration, source and dataset fingerprints, seeds |
| results.json | Complete predictions, references, ledger, tracking, direct search, baselines and comparisons |
| summary.json | Metrics grouped by engine, suite, split and language, including confidence and dots |
| cases.csv, errors.csv | Image results and individual cell errors, zero-based coordinates, top candidates and crop offsets |
| recognition.csv, confusion.csv | Per-group accuracy breakdowns and sparse true/predicted counts |
| checks.csv, tracking.csv, search.csv | Assertions, per-frame measurements and standalone search cases |
| comparison.csv | Paired differences, current minus comparison, when matching inputs exist |
| images, crops | Failed inputs and clean examples, shared by engines. Crop sheets pack 44×44 diagnostic samples referenced by x and y. |
| legacy-video.json, frames.csv, decoded.csv, stills.csv, bonus.json, t6.json, logs | Original evaluations when selected |

Empty tables are omitted. Each evaluation saves a new directory. During image processing only one input is generated at a time. Reports retain structured results in memory. Avoid arbitrarily large --size values on an 8 GB machine.

## Comparing runs

```bash
prior=$(ls -dt benchmarks/runs/*/results.json | head -1)
python3 tools/run_tests.py --all --compare "$prior"
```

The previous run is selected automatically. The manual selection is additional. Image comparisons require the same engine, ID, suite, pixel digest, truth, words and expected paths. Unmatched cases remain in the current report. The HTML selector changes the paired count table. Video comparisons match scenario, engine and frame count, so check the generator version before comparing modified scenarios. Direct reference hits are included in the comparison JSON. Check timing differences only on equivalent configurations. See [running tests](TESTING_GUIDE.md) and [physical trials](MANUAL_CAMERA_TESTS.md).
