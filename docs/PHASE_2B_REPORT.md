# Phase 2B · Borderless detection

## Before implementation

Main was clean at b5625ba. The comparison is 20261222T134007.823517Z. Desktop development rerun 20261222T223107.319985Z reproduced 32/64 dimensions and 319 strict paths. All Phase 2A reference frames were retained. No validation labels were consulted for design.

[Component measurements](PHASE_2B_BEFORE.csv) cover the 32 original plain images and 12 development rectangles rendered without rules in both languages, seed 501. No contour passed the old quadrilateral filters on any of these 44 images. Consequently none reached the perspective or frequency stages. This is a missing localization strategy.

The CSV uses original-resolution grayscale, 8-connectivity, original adaptive and Otsu masks, pixel areas at p10, median and p90, bounding-box widths and heights, box-center spacing and margins. The retrospective body proxy takes the largest rows × columns Otsu components and groups sorted box centers into the known number of bands for the spacing measurement only. Extra components include detached marks, printed fragments and page noise. They do not measure dot count. No such labels are available at inference.

| Plain size | English / Arabic Otsu count | Median English / Arabic body box (px) | Approximate x/y pitch (px) |
|---|---:|---|---:|
| 5 | 70 / 89 | 81×94 / 77×77 | 197 |
| 7 | 94 / 126 | 55×67 / 64×61 | 141 |
| 10 | 147 / 227 | 38×47 / 44.5×42 | 98 |
| 15 | 272 / 430 | 26×32 / 27×28 | 66 |
| 18 | 371 / 585 | 22×26 / 24×22 | 55 |
| 20 | 447 / 776 | 20×24 / 22×20 | 49 |

For example, the Arabic 5×5 image has a large component at (913,148) of size 112×95 and area 3,454, plus a clipped heading fragment at (62,0) of size 19×6. On Arabic 20×20 a body at (539,932) is only 24×27. Ink touches both vertical image limits because of heading and list fragments. The 5×10 English rectangle has 50 components, versus 85 for Arabic. Measured development rectangle pitches span about 47–60 px, with asymmetric ink margins up to 94 px. The rendered full page has a separate title, footer and multiple lines of words. A global ink box, one blob per cell or a fixed pixel threshold cannot represent these cases reliably.

## Spatial model

A successful framed candidate already passed the Phase 2A Fourier, occupancy, geometry and stroke tests. It returns immediately. Only when that route fails does `grid.detect` pass the existing reduced adaptive mask, supported size limits and optional trace callback to `borderless.fit`. This module returns corners, dimensions and a geometric score without importing grid.py. The caller converts mask coordinates back to source pixels with (q + 0.5) / scale − 0.5 and builds the existing Grid. H, inverse, turn, cells, warping, tracking, rendering and both readers are unchanged. The solver receives the original input pixels. No filename, word list, language, reference dimensions, paths or answers enter the new model.

### From disconnected ink to a local graph

1. Reuse the Gaussian-smoothed adaptive foreground at up to 800 px per long side. Use 8-connected bounding boxes, areas and centroids. Remove tiny specks below four pixels on that mask, components spanning 28% or more of the shortest image side and strokes with aspect above 10. Estimate scale s as the median long box side in the largest third by area, using at least 20 components when available. This reduces sensitivity to small marks and cropped captions.
2. Body candidates have extent in [0.40s, 1.85s) and area at least 0.045s². Require 20–1,000 bodies to bound neighbor work. For small components below 0.40s and at least 0.002s², attach each to its closest body within 0.74s. Skip grouping if potential marks exceed three times the body count. Use the center of the union box for geometry. This language-independent operation leaves every dot available to the Arabic reader. A few mark clusters can still resemble bodies.
3. For each center, take nine other nearest centers using OpenCV batchDistance. Limit lengths to (1.12s, 4.5s) to suppress within-letter pieces and distant text. Vote on the displacement angle modulo 90° in one-degree bins, weighted by (s/d)³. Smooth across ±9 bins. Refine the direction from the argument of the sum of exp(4iθ)/d² divided by four for vectors within 0.30 radians of the peak, requiring 32 supporting directed vectors. The factor four identifies directions separated by quarter turns. The result describes axes, with reading direction resolved by the existing orientation stage.
4. Choose the closest neighbor in each of four cones of half-angle 0.39 radians. Estimate the two pitches independently from median distances with at least 16 directional samples per axis. Keep reciprocal edges between 0.60 and 1.45 of their pitch. This suppresses doubled spacings and many links into text. Propagate integer offsets (±1,0) and (0,±1) by breadth-first traversal. Evaluate at most the five largest regions with at least 20 bodies.

### Projective fit and validation

Fit H from image centers to integer coordinates by RANSAC with a 0.22-cell tolerance, at most 200 iterations and confidence 0.99. Require 20 inliers. For projected point u, its residual is ‖u − round(u)‖₂. Consider anchors up to two cells beyond the RANSAC extent with residual below 0.22 and area at least 40% of the inlier median. Count distinct positions. At least 16 anchors must remain. Each supported band needs at least three positions and 55% of the strongest band on its axis. Extrema determine counts independently. Both must lie in 5–20.

Allow final residuals below 0.24 cell, keeping the largest body per position. Reject coverage below 84%, median residual above 0.135 or substantial bodies exceeding 118% of cell count. Require at least min(12, supported cells / 8) distinct (width, height, area) signatures as a low-cost safeguard against exact repetitions. A 12-pixel-per-cell check rejects long strokes occupying over 55% of more than half of the sampled interior boundaries. The latter protects the framed detector's table rejection. Neither heuristic determines whether symbols are letters. Scores are geometric rankings, not calibrated probabilities.

Fit the inverse mapping G by least squares on the final unique correspondences. For extreme center coordinates L, R, T, B, map (L−½,T−½), (R+½,T−½), (R+½,B+½), (L−½,B+½) through G. Require finite convex corners. Confidence is occupied fraction × (1 − median residual). Rank surviving fits by confidence × rows × columns to favor a populated puzzle over a short text block. The ordinary Grid projects centers from the 44-pixel cell warp.

## Experiments and decisions

| Development experiment | Evidence |
|---|---|
| Global contours and whole-image projections | No eligible frame on 44 probes. Captions touching the top and bottom confound projections across the full image. Use local relationships. |
| Nearest integer coordinates from a single graph region | The first model recovered 32 reference boards but included an extra band on PDF pages 33–35 and rejected page 50. Recovering other nearby centers with consistent size and residual corrected those pages. |
| Internal ruling check | The first fallback accepted the Phase 1 number table as 10×10. Sampling the gaps now rejects it. A correct lattice alone cannot distinguish a table. |
| Mark grouping on 22 Arabic development layouts | All three center choices recovered 22/22. Corner error median / p95 / max in source pixels was 1.63 / 2.97 / 5.86 for ink centroids, 1.01 / 2.97 / 4.31 for ungrouped boxes and 1.18 / 2.35 / 3.70 for grouped boxes. Grouping improved the tail at a small cost to the median. |
| Multiple pieces at a cell | The seed 903 unequal-pitch Arabic 6×6 had 45 candidate bodies at 36 positions. Counting only substantial extra bodies and retaining the largest at each position recovered it. |
| Exact repetition guard | Early tests also accepted unruled circles and unruled random digits with one and ten signatures respectively on 100 cells. Both were rejected after the geometric diversity check. Similar typefaces at other resolutions may still pass. |
| Projective versus fixed orientation | At 135° raw row order can change by a quarter turn. Six of twelve seed 501 raw rectangular axis pairs were swapped relative to the nominal upright order. Validate the final oriented corners and dimensions through the actual solver. |

## Validation protocol

The production detector was frozen before the comparison. SHA-256 digests are `ffea6af328fbc046091bb70406219a4da78d4c71c2518e4d6a5e985ab1beb78c` for grid.py and `eb162843257a67bacbb13ca8ab1ca2e1c0bf39f46ed82b310254e8ea6ae243c0` for borderless.py. No post-validation tuning. Supplemental tests use development layouts only. The PDF contains the same puzzles as the reference set, so its score measures page context, not independent generalization.

- Full run `20261222T223941.854189Z` compared 742/742 engine-image evaluations with the selected 2A reference. Automatic previous comparison matched 226 from quick run `20261222T223908.677685Z`. Timestamps use UTC. Local date was December 23.
- Additional output `plain-20261222T224131.276190Z` includes checks.json and profile.json. Both utilities write to ignored benchmarks/runs directories. The supplementary probes are separate from the unchanged dashboard ledger.
- Dimension success requires exact row and column counts. Localization here means a returned quadrilateral on a positive image. Independent corner labels are available on generated inputs. All-path success requires every ordered strict path and no extra strict paths. Complete success also requires every cell correct and no uncertain output. Tentative paths receive no strict credit.

## Reference measurements

| Desktop metric | Phase 2A | Phase 2B |
|---|---:|---:|
| Framed localization and dimensions | 32/32 | 32/32 |
| Borderless localization and dimensions | 0/32 | 32/32 |
| Overall correct dimensions | 32/64 | 64/64 |
| Accepted with wrong dimensions | 0 | 0 |
| Strict paths, framed | 319/328 | 319/328 |
| Strict paths, borderless | 0/328 | 326/328 |
| Strict paths, all | 319/656 | 645/656 |
| Direct transcription search | 656/656 | 656/656 |
| Accepted negative images | 1/10 | 1/10 |

The paired comparison found no changes in framed reference corners, boards, strict or tentative paths. No Android still predictions changed. Android remains at 18/64, 179/656 image paths and 656/656 transcription paths.

| Size | Correct dimensions, plain EN + AR | English cells | Arabic cells | Combined strict paths | Tentative |
|---|---:|---:|---:|---:|---:|
| 5×5 | 2/2 | 25/25 | 25/25 | 16/16 | 0 |
| 6×6 | 2/2 | 36/36 | 36/36 | 16/16 | 0 |
| 7×7 | 2/2 | 49/49 | 49/49 | 16/16 | 0 |
| 8×8 | 2/2 | 64/64 | 64/64 | 16/16 | 0 |
| 9×9 | 2/2 | 81/81 | 81/81 | 16/16 | 0 |
| 10×10 | 2/2 | 100/100 | 99/100 | 15/16 | 1 |
| 11×11 | 2/2 | 121/121 | 119/121 | 15/16 | 1 |
| 12×12 | 2/2 | 144/144 | 144/144 | 24/24 | 0 |
| 13×13 | 2/2 | 169/169 | 169/169 | 24/24 | 0 |
| 14×14 | 2/2 | 196/196 | 194/196 | 24/24 | 0 |
| 15×15 | 2/2 | 225/225 | 224/225 | 24/24 | 0 |
| 16×16 | 2/2 | 256/256 | 255/256 | 24/24 | 0 |
| 17×17 | 2/2 | 289/289 | 281/289 | 24/24 | 0 |
| 18×18 | 2/2 | 324/324 | 320/324 | 24/24 | 0 |
| 19×19 | 2/2 | 361/361 | 353/361 | 24/24 | 0 |
| 20×20 | 2/2 | 400/400 | 396/400 | 24/24 | 0 |

| Cohort | English | Arabic | Exact paths | Tentative | All paths correct | Complete |
|---|---:|---:|---:|---:|---:|---:|
| Framed | 2840/2840 | 2719/2840 | 319/328 | 6 | 23/32 | 21/32 |
| Borderless | 2840/2840 | 2809/2840 | 326/328 | 2 | 30/32 | 23/32 |
| All | 5680/5680 | 5528/5680 | 645/656 | 8 | 53/64 | 44/64 |

All 31 plain cell errors were ش read as ض. The two tentative plain occurrences of شعاع were on 10×10 and 11×11. None of the 31 had the evaluator's thin-strip border evidence. That diagnostic was present in 80 of the 121 framed errors. This is a proxy for contamination. Pixel-level segmentation ground truth is unavailable. The 64 images yielded zero false exact or false tentative paths. The separate absent-word control still has a false tentative MOON.

## Additional data and page tests

| Clean generated cohort | Dimensions before → after | Correct cells after | Exact paths after |
|---|---:|---:|---:|
| Framed development | 30 → 30 of 30 | 4365/4802 | 80 |
| Framed held out | 30 → 30 of 30 | 4413/4802 | 75 |
| Borderless development | 0 → 14 of 14 | 2581/2662 | 39/45 |
| Borderless held out | 0 → 14 of 14 | 2585/2662 | 37/42 |

For the 14 new plain layouts per split, median / p95 / max corner error was 1.01 / 1.89 / 2.39 px in development and 1.02 / 1.72 / 2.00 px in validation. On the existing robustness suite, development improved from 101 to 102 of 104 aligned and 254 to 257 of 312 strict paths by recovering the severe shadow case. Validation stayed at 102/104 and 264/312. The four remaining misses involved severe coverage. No wrong positive dimensions occurred in these sets.

Seeds 501 and 903 with two languages and 22 layouts each passed all 88 inputs per group across 14 views (1,232 total). These include the base, 52% scale, 90° turn, 23° rotation, mild perspective, 80% and 114% type size, anisotropic scaling, wide and asymmetric margins, title with bottom and side text, simulated desk with tilt and illumination gradient at two distances, and rotated page. These are geometry probes. An additional English OpenCV sweep of all 256 independent 5–20 axis pairs passed.

For each of 5×10, 8×12, 10×15, 12×8, 15×20 and 20×10, the full engine correctly oriented 12/12 cases (two seeds × two languages × 90°, 135°, 270°). Across 7,136 nominal cell centers for the 90° and 270° cases the median / p95 / max deviations were 0.95 / 1.79 / 3.08 px. Maximum individual corner error at 135° was 3.24 px.

Poppler rendered the original PDF to grayscale, long side 1,400 px. The solver saw the entire page with no cropping. Page and answer metadata are used outside detection for rendering and scoring.

| Full pages | Dimensions | English cells | Arabic cells | Exact paths | Tentative | Complete |
|---|---:|---:|---:|---:|---:|---:|
| Framed | 32/32 | 2840/2840 | 2790/2840 | 326/328 | 0 | 28/32 |
| Borderless | 32/32 | 2840/2840 | 2833/2840 | 328/328 | 0 | 28/32 |

The ten original negatives rejected 9/10 with no returned words. The new seven controls all passed (Arabic prose, random letters, vertical word list, heading and list, mixed text regions, unruled digits and unruled circles). Existing controls include black, white, English prose, random shapes, ruled circles, empty and numeric tables, checkerboard, invalid layout and isolated text. Only the original framed circles were accepted by Phase 2A before the new route was reached. The supplied controls do not establish an unrestricted false-positive rate.

## Performance and regressions

| Full-run desktop timing, median / p95 / max (ms) | 2A | 2B |
|---|---:|---:|
| Detection, 64 images | 13.88 / 17.35 / 30.69 | 12.69 / 17.94 / 32.45 |
| Detection, framed | 15.68 / 17.74 / 30.69 | 15.90 / 18.93 / 32.45 |
| Detection, plain | 5.09 / 5.85 / 14.51 | 9.78 / 11.67 / 11.82 |
| Total processing, 64 images | 24.81 / 162.51 / 203.33 | 81.08 / 199.70 / 219.30 |
| Total processing, framed | 87.66 / 172.31 / 203.33 | 86.58 / 191.26 / 219.30 |
| Total processing, plain | 6.80 / 7.51 / 16.28 | 77.01 / 199.65 / 215.16 |

The full-run detection stage includes feature seeding on successful frames. Plain inputs now also incur four-direction reading, solving and drawing. The separate --profile mode measures detect alone, excluding file I/O, grayscale conversion, seeding, recognition and rendering. It takes the median of three calls per input, then summarizes images. Framed inputs took 12.27 / 14.27 / 14.61 ms, 123 inspected quads, zero fallback calls. Plain inputs took 6.32 / 8.26 / 8.76 ms, including 1.44 / 2.50 / 2.62 ms for lattice fitting. There were 32 lattice evaluations, one per plain reference, and no framed inspections on them. The initial contour search still runs. Whole-suite wall time was 105.63 s versus 100.12 s. Maximum RSS from /usr/bin/time -l was 349,405,184 B versus 335,413,248 B. This is not a sum across concurrently running processes. Timing is sensitive to system load.

On the original synthetic 204-frame video the median processing rate changed from 135.94 to 133.87 fps and p95 from 8.97 to 9.12 ms. Median corner error stayed 0.897 px. All 13 original motion scenarios per engine preserved acquisition, tracking rate, recovery, drift, stale duration, reads and solves. A supplemental 60-frame translation probe used the 10×10 development layout at index 5, seed 501, without a frame. The first seven frames were stable, followed by offsets round(14 sin(0.15i)), round(6 cos(0.12i)). Both languages acquired at frame 4 and kept three exact queries for 56/56 tracked frames. Median / p95 processing after acquisition was 5.62 / 6.43 ms for English and 5.59 / 6.40 ms for Arabic. Each sequence used one detection, three reads and one solve. No camera or device trials were performed.

The full ledger recorded 236 PASS, 16 XFAIL, five XPASS, two FAIL, two SKIP and two HARDWARE. Quick recorded 183 PASS, 16 XFAIL, five XPASS, one FAIL, two SKIP and two HARDWARE. Both exited 1. The five XPASS entries are the existing desktop BUG-03 probes. Unchanged JS still fails reject/numbers and final-path/fast. All 25 Python application and six framework tests passed, as did Android scripts and temporary APK verification. The existing framed sweep passed 440 views, 48 oriented rectangles and 512 axis pairs. No test expectations were changed.

## Visual evidence

![Components, supporting glyphs and virtual frame on PDF page 33](phase2b-page.png)

The green boxes in A are candidate bodies. Blue indicates attached marks and red indicates excluded components. In B, green circles identify inliers, orange points are outliers. C shows fitted row and column center lines and the extrapolated purple frame. Heading and word-list text remain outside it.

![Recovered English 8 by 12 layout on a simulated desk](phase2b-desk.png)

The second overlay is the actual seed 501 English 8×12 development view with perspective and a gradient. The green border and cell lines are diagnostic annotations. The input puzzle had no printed grid lines.

## Running and inspecting the results

Use the [original setup](TESTING_GUIDE.md). Poppler pdftoppm is optional for --pdf. Commands start from the repository root.

```bash
python3 tools/run_tests.py --desktop --detection --regression --split development
python3 tools/run_tests.py --quick
python3 tools/check_framed.py --orientation --sweep
python3 tools/check_borderless.py --orientation --sweep --pdf --profile
python3 tools/run_tests.py --all --compare benchmarks/runs/20261222T134007.823517Z
open benchmarks/runs/20261222T223941.854189Z/index.html
python3 tools/grid_debug.py fixtures/WordLens-Tests/ar/ar_10_plain.png
python3 tools/grid_debug.py fixtures/WordLens-Tests/en/en_20_plain.png
```

The optional trace adds plain_binary.png, components.csv, components.png, glyphs.png, excluded.png, grouped-centers.png, neighbors.csv, neighbors.png, direction-votes.png, spacing plots, per-fit inlier views and lattice.png. trace.json records candidate scores, inlier indices, initial pitch, angle, rejections and final source coordinates. Reduced-mask coordinates refer to the inspection image. On rejection only the stages reached have exports. A framed success skips all borderless work. The original CLI remains available.

```bash
cd desktop
python3 -m ar_wordsearch --source ../fixtures/WordLens-Tests/en/en_20_plain.png --words ../fixtures/WordLens-Tests/en/en_20.txt --debug
python3 -m ar_wordsearch --lang ar --source ../fixtures/WordLens-Tests/ar/ar_10_plain.png --words ../fixtures/WordLens-Tests/ar/ar_10.txt --debug
python3 -m ar_wordsearch --source 0 --words ../fixtures/WordLens-Tests/en/en_10.txt --debug
```

## Remaining limits

The printable PDF and simulated desk are controlled inputs. Camera noise, page curl, strong perspective, glossy paper, mixed glyph scales, heavily missing outer bands and unrelated regular arrays remain risks. A reduced-mask component limit bounds work on cluttered scenes. Grouping by proximity can attach the wrong mark. Very repetitive genuine puzzles may fail the diversity check, while diverse non-letters can pass. Language validation requires separate work. The next proposed phase is 2C, subject to owner approval.
