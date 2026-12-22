# Phase 2A · Framed dimensions

## Evidence captured before editing the detector

Clean main at 8d1d4a3. The Phase 1 reference run is 20261222T110253.767659Z. The repeat development run 20261222T132854.303176Z reproduced 18/64, 2,671 correct aligned cells, 177 strict paths and reject/empty. No validation labels were used to design the detector.

[Pre-change trace](PHASE_2A_BEFORE.csv) records actual inspect returns on both threshold masks, including rejected quadrilaterals, and an isolated range-only experiment on the same inputs. Inputs comprise the 32 framed references, 22 framed development squares, all six development rectangles rendered in each language with each frame style, and ten controls. Development uses seed 501 and the Phase 1 fonts. The trace uses grayscale PNG decoding for reference images. Corner coordinates are rounded to 0.1 px and frequencies refer to the 384-pixel rectification. Fill is the fraction of cells in the accepted ink band. True-frequency and true-fill fields are retrospective diagnostics only.

For each of 5, 6, 7, 17, 18, 19 and 20 in both languages the detector inspected three full-frame candidates. All 42 failed the 0.16 frequency gate. Even the strongest weaker-axis response was at most 0.071. The adaptive and Otsu masks, contour approximation, corner refinement and warp supplied usable geometry. Small cell contours also entered the candidate list at 5×5 and could fail occupancy. No correct frequency was available in bins 8–16. The true dimension returned on all 32 references by changing the range alone, with identical corners available to inspect.

The same change still missed 9/22 development squares and 8/24 rectangles. In the 6×6 English ruled example it returned 6×19. The old 15×15 English ruled case returned 15×10 despite full occupancy at the true size. Sequential opening erased horizontal lines before estimating vertical ones. The resulting vertical segments often fell below the quarter-patch kernel length. Their boundary ink opposed the centered letter signal. Occupancy alone did not catch the resulting aliases. Simultaneous opening on the original mask restored all 46 development dimensions but accepted a previously rejected number table and changed some winning corners. That observation motivated a separate geometric check and preservation of stable frame ranking.

## Detector and mathematical model

Only `desktop/ar_wordsearch/grid.py` changed in production. The source remains a grayscale image. No word lists, filenames, languages, dimension labels or reference coordinates enter detection. The optional trace callback is disabled by default.

1. Find convex quadrilaterals on adaptive and Otsu masks at up to 800 px on the longer side. Keep the existing area, length and corner refinement tests. Allow up to 1.3 times the largest configured row/column ratio (5.2) for elongated perspective views. Inspect by decreasing area. Once a frame passes, ignore candidates below half its area. A small repeated sub-block can otherwise beat the full frame. This assumes one main puzzle.
2. Rectify the four refined corners into a 384×384 inspection patch. Square normalization gives a fixed sample count per axis. The final warp retains 44 pixels per cell and independently uses the estimated width and height. The detector opens horizontal and vertical lines of length 96 on the same adaptive mask, unions and dilates them, removes the union and clears an 11-pixel rim. The shared helper defaults to sequential binary subtraction for the unchanged English reader.
3. Compute each projection by summing the cleaned binary pixels in the orthogonal direction. For each integer k from 5 through 20, let F(k) be the discrete Fourier coefficient divided by total ink (denominator at least 1). Score k with −Re F(k). Each centered letter contributes at half a cycle, favoring a negative coefficient. Boundary lines and even harmonics have the opposite phase. A subharmonic usually loses coherent support across neighboring cells. Multiple peaks can still compete.
4. Estimate row and column counts independently. On each axis require a best score of at least 0.10 and a lead of at least 0.05 over the next count. Phase error is |arg(−F(k))| / (2π) in cells. For horizontal count c and vertical count r the horizontal limit is max(1, √(c/r)) / 16. Swap c and r for the vertical limit. This allows one sixteenth of the larger of the axis pitch and geometric mean pitch in normalized pixels. The long axis is more compressed. These empirical tolerances assume approximately centered text and are not confidence probabilities.
5. Average the binary mask into the proposed cells. At least 78% must have ink fractions strictly between 0.024 and 0.51. Check 32 cross sections per frame side, excluding 8% near either corner. The scan extends 3.5% of the shortest side, clamped to 7–18 source pixels, with 31 samples. At least a quarter of scans on every side must show a trough 10 gray levels below both flanks. This distinguishes a printed line from a single shadow transition. Rank surviving candidates by the sum of both responses and the valid-cell fraction.
6. Keep Grid.H, inverse, warp, turn and cells unchanged. H sends cyclic source corners to pixel endpoints of the rectangular warp. Its inverse maps centers at (44(c+½)−½, 44(r+½)−½) back to the input. The existing orientation stage swaps row and column counts for odd quarter turns. Detection alone estimates axes in image order.

## Development experiments

| Experiment | Observation and decision |
|---|---|
| Original → range only → simultaneous openings | Framed references 18 → 32 → 32 of 32. Development square probes 6 → 13 → 22 of 22. Rectangles 7 → 16 → 24 of 24. |
| Sequential first, simultaneous on weak peaks | 418/440 on the extended seed 501 development suite. Some wrong peaks were strong. Use simultaneous cleanup throughout detection. |
| Autocorrelation of mean-centered projections | On the selected 78 framed patches, tested integer lag round(384/k), normalized by full signal energy. Correct on 154/156 axes. Centered Fourier alone, magnitude alone and centered Fourier plus correlation each got 156/156. Keep the signed coefficient for boundary discrimination. |
| Phase and occupancy | Simultaneous cleanup alone admitted the ruled number control. Its horizontal displacement was about 0.070 cell. The square phase limit of 0.0625 rejected it. This geometric safeguard does not validate character identity. |
| Cross sections | Expanded counts allowed a shadow edge to frame half a board as 10×5. Checking both flanks restored three lost development cases, from 98/104 to 101/104. Heavy shadow can still prevent a usable full contour. |
| Secondary development seed 903 | A smaller 5×5 block outranked a 16×16, and two 18×18 views had low responses from residual rules. Area pruning and the 0.10 response / 0.05 lead gates recovered these. Shortening both opening kernels to 48 alone did not. |
| Axis phase tolerance | A uniform 1/16-cell cutoff rejected 15 of 512 independently printed boards. Scaling the tolerance on the compressed axis recovered all 15. |
| Component centers | No component grouping was needed to meet clean geometry targets. Detached Arabic marks make an ungrouped center count unreliable. Revisit grouping for a separately approved frameless method. |

The full development sweep included five views per layout (original, 52% scale, clockwise quarter turn, 23° rotation and perspective), both frame styles, both languages, 16 squares and six rectangles. Seeds 501 and 903 each passed 440/440. The independent OpenCV renderer passed 512/512 for all 256 row-column pairs in both frame styles. The full engine passed 24/24 rectangles at 90° and 24/24 at 270° with seed 501. Tests include final warp shape and both directions of corner mapping within 0.01 px. For 7,136 projected centers compared to nominal cell centers, median / p95 / max error was 1.53 / 7.23 / 10.50 px. This physical alignment metric differs from the numerical round trip. None exceeded half a pitch.


## Reproduction and optional diagnostics

From the repository root with [Phase 1 dependencies](TESTING_GUIDE.md), use the commands below. The development sweep is separate from the unchanged dashboard checks. Neither the old expectations nor the reference files have been edited.

```bash
python3 tools/run_tests.py --desktop --detection --regression --split development
python3 tools/check_framed.py --orientation --sweep
python3 tools/check_framed.py --seed 903
python3 tools/run_tests.py --quick
(cd desktop && python3 -m unittest discover -s tests -v)
python3 -m unittest discover -s tools -v
/usr/bin/time -l python3 tools/run_tests.py --all --compare benchmarks/runs/20261222T110253.767659Z
open benchmarks/runs/20261222T134007.823517Z/index.html
python3 tools/grid_debug.py fixtures/WordLens-Tests/ar/ar_18_grid.png
python3 tools/grid_debug.py fixtures/WordLens-Tests/en/en_05_plain.png
```

Each diagnostic call creates a new grid-timestamp directory under benchmarks/runs or accepts a fresh path via --out. trace.json links the numbered candidates to raw and refined corners, gate decisions, selected geometry and source cell centers. The top-level files contain the decoded image, gray input, two reduced masks and contours, candidate outlines, chosen frame, final warp and projected boundaries and centers. Each inspected quad has its actual inspection warp, threshold and cleaned mask, summed ink profiles, signed frequency plots and tables of complex coefficients for every proposed axis count. CSV profile rows are ordered by zero-based pixel position. Plots normalize the vertical scale to their own maximum absolute value. Rejected frames have no final warp. With no valid quadrilateral the trace contains contour rejection counts. These exports are opt-in. The normal application writes no traces.

For a manual visual check, press d to enable diagnostic markers and q to quit. These commands exercise the unchanged application CLI.

```bash
cd desktop
python3 -m ar_wordsearch --source ../fixtures/WordLens-Tests/en/en_05_grid.png --words ../fixtures/WordLens-Tests/en/en_05.txt --debug
python3 -m ar_wordsearch --source ../fixtures/WordLens-Tests/ar/ar_18_grid.png --lang ar --words ../fixtures/WordLens-Tests/ar/ar_18.txt --debug
python3 -m ar_wordsearch --source ../fixtures/WordLens-Tests/en/en_20_grid.png --words ../fixtures/WordLens-Tests/en/en_20.txt --debug
python3 -m ar_wordsearch --source 0 --words ../fixtures/WordLens-Tests/en/en_20.txt --debug
```

## Validation protocol

The detector was frozen before the full run at SHA-256 `368cd7e555b7d008515c06910265f971eb9d2c7cc509b84f7d3f1f275d43c6dd`. No post-validation tuning. Old and new reference cohorts are paired by image ID only during scoring. Retention compares each formerly correct position and each old ordered strict path. Reference border types and answers remain unchanged. The engine is evaluated separately from transcription-only search. Timings follow the [benchmark protocol](BENCHMARK_GUIDE.md).

A separate interleaved timing check compared the unmodified detector from 8d1d4a3 and the frozen detector on identical predecoded grayscale arrays. The median of three calls per image was taken before summarizing across images. On 32 framed images median / p95 / max were 11.73 / 17.90 / 25.10 ms before and 12.12 / 13.73 / 14.00 ms after. Across all 64 they were 8.01 / 13.41 / 25.10 and 8.03 / 13.40 / 14.00 ms. Counting in separate untimed calls gave 141 proposed quads in each version. The old detector inspected 141 and the new detector inspected 123, reducing the maximum per image from 12 to 4. Each inspection now scores 16 counts per axis instead of 9, for 3,936 total axis scores versus 2,538. No frameless reference reached inspection. Pruning avoids expensive extra warps on the smallest grids. The local full-run folder includes detector-pairs.json with the raw times and counts. Single-run system load affects latency.


## Formal results

Full run `20261222T134007.823517Z` matched all 742 engine-image evaluations to the selected Phase 1 run. The separate previous-run comparison matched 226 from quick run `20261222T133925.573124Z`. Open the local index.html and choose the selected comparison. Zero Android still predictions changed across dimensions, boards, strict and tentative paths.

| Desktop measure | Phase 1 | Phase 2A |
|---|---:|---:|
| Framed reference dimensions | 18/32 | 32/32 |
| Previously successful dimensions | 18/18 | 18/18 |
| Frameless reference dimensions | 0/32 | 0/32 |
| All reference dimensions | 18/64 | 32/64 |
| Reference paths across all images | 177/656 | 319/656 |
| Direct reference search | 656/656 | 656/656 |
| Clean generated frames, development | 9/30 | 30/30 |
| Clean generated frames, held out | 8/30 | 30/30 |
| Generated paths on frames, development / held out | 27 / 24 | 80 / 75 |
| Robustness dimensions, development / held out | 101/104 and 102/104 | 101/104 and 102/104 |
| Robustness strict paths, development / held out | 254/312 and 264/312 | 254/312 and 264/312 |
| Negative images accepted | 2/10 | 1/10 |
| Negative images with false paths | 0/10 | 0/10 |

The 44 clean generated inputs per split contain 30 framed and 14 frameless boards. All 14 frameless boards in each split remained undetected. The negative control with absent words on a genuine board is separate and still produced tentative MOON. Four heavy covers and one severe shadow prevented acquisition across the two robustness splits.

### Reference results by size

Each dimension row below covers both languages. Counts in the final column pool the two images. Detection counts only correct row-column pairs.

| Size | Phase 1 → 2A | English cells | Arabic cells | Exact paths |
|---|---:|---:|---:|---:|
| 5×5 | 0 → 2 | 25/25 | 25/25 | 16/16 |
| 6×6 | 0 → 2 | 36/36 | 36/36 | 16/16 |
| 7×7 | 0 → 2 | 49/49 | 49/49 | 16/16 |
| 8×8 | 2 → 2 | 64/64 | 64/64 | 16/16 |
| 9×9 | 2 → 2 | 81/81 | 81/81 | 16/16 |
| 10×10 | 2 → 2 | 100/100 | 93/100 | 15/16 |
| 11×11 | 2 → 2 | 121/121 | 120/121 | 15/16 |
| 12×12 | 2 → 2 | 144/144 | 142/144 | 23/24 |
| 13×13 | 2 → 2 | 169/169 | 168/169 | 24/24 |
| 14×14 | 2 → 2 | 196/196 | 192/196 | 23/24 |
| 15×15 | 2 → 2 | 225/225 | 203/225 | 23/24 |
| 16×16 | 2 → 2 | 256/256 | 253/256 | 23/24 |
| 17×17 | 0 → 2 | 289/289 | 263/289 | 23/24 |
| 18×18 | 0 → 2 | 324/324 | 316/324 | 23/24 |
| 19×19 | 0 → 2 | 361/361 | 341/361 | 24/24 |
| 20×20 | 0 → 2 | 400/400 | 373/400 | 23/24 |

For 5×10, 8×12, 10×15, 12×8, 15×20 and 20×10, each size passed 20/20 detector views per seed (two languages × two frame types × five views) and 8/8 full-engine orientation cases on seed 501.

### Recognition retention

| Framed cohort | English cells | Arabic cells | Combined cells | Strict paths |
|---|---:|---:|---:|---:|
| Previous 18, before | 1356/1356 | 1315/1356 (96.98%) | 2671/2712 | 177/184 |
| Same 18, after | 1356/1356 | 1316/1356 (97.05%) | 2672/2712 | 178/184 |
| Newly detected 14 | 1484/1484 | 1403/1484 (94.54%) | 2887/2968 | 141/144 |
| All 32, after | 2840/2840 | 2719/2840 (95.74%) | 5559/5680 | 319/328 |

Zero formerly correct cells or exact paths were lost. Five previously aligned images changed selected geometry. Only Arabic 8×8 changed its transcription. The formerly misread ش at zero-based (3,6) became correct and شعاع became exact. All 121 remaining cell errors are Arabic. Of the 81 on newly detected boards, 71 are perimeter cells and 55 show the evaluator's thin-strip segmentation evidence. This association does not establish one cause for every error. Phase 2D owns corner and segmentation refinement. Recognition and search algorithms are unchanged. Android remains at 18/64 dimensions, 179/656 image paths and 656/656 direct paths.

### Performance and checks

| Metric in full runs | Phase 1 | Phase 2A |
|---|---:|---:|
| Detection median / p95 / max, all 64 (ms) | 11.14 / 17.42 / 32.51 | 13.88 / 17.35 / 30.69 |
| Detection median / p95 / max, 32 frames (ms) | 15.10 / 20.18 / 30.03 | 15.68 / 17.74 / 30.69 |
| Full still median / p95 / max, all 64 (ms) | 12.76 / 104.80 / 137.40 | 24.81 / 162.51 / 203.33 |
| Full still median / p95 / max, old 18 (ms) | 83.32 / 127.02 / 137.40 | 77.83 / 123.64 / 133.72 |
| Full still median / p95 / max, new 14 (ms) | 13.82 / 33.25 / 47.48 | 127.54 / 188.95 / 203.33 |
| Synthetic video processing fps / p95 ms | 134.14 / 10.02 | 135.94 / 8.97 |
| Suite wall time / maximum RSS | 94.11 s / 359,841,792 B | 100.12 s / 335,413,248 B |

The 64-image median sits between 32 fast frameless rejections and 32 framed cases. The separate interleaved check above measures detector cost without recognition or display. Newly solved frames now incur reading, orientation, search and rendering, with median read time of 94.36 ms. The slowest still was Arabic 20×20 with 16.51 ms detection and 166.16 ms reading out of 203.33 ms. RSS from /usr/bin/time -l is not summed across processes. The 204-frame video retained 0.897 px median corner error, 36/36 quarter masks, six reads and two solves. Across the 13 motion scenarios per engine there were no changes in tracked rate, acquisition, recovery, drift, stale duration, read or solve counts.

Full ledger — 236 PASS, 18 XFAIL, three XPASS, two FAIL, two SKIP and two HARDWARE. Quick — 183 PASS, 18 XFAIL, three XPASS, one FAIL, two SKIP and two HARDWARE. Both exited 1. The original 25 Python tests, six infrastructure tests, independent searches, Android scripts and temporary APK checks passed. The three XPASS entries are the existing framed BUG-03 probes. The two full FAILs are unchanged Android number acceptance and final fast-motion path loss. The empty desktop table is now rejected. Circles, tentative orientation, stale replacement, Arabic defects, debug mirror coordinates and frameless acquisition remain open. No live camera or phone measurements were made.

## Limits and handoff

Headless CLI checks on the three example commands above all reached TRACK. Diagnostic exports were verified for English 5×5, Arabic 18×18 and a rejected frameless image. Default reader rule removal matched the original binary output on all 32 framed reference masks. The generated HTML data, JavaScript syntax, image and crop links were checked offline.

The samples cover clean print, synthetic perturbations and known controls. Heavy occlusion, severe shadow, asymmetric padding, off-center glyphs, cropped or low-contrast borders and multiple puzzles can violate the assumptions. The supplied reference images have no ground-truth corner labels. Physical accuracy remains unverified. Keep the existing framed path as the benchmark for a separately approved Phase 2B. See [next steps](NEXT_STEPS.md).
