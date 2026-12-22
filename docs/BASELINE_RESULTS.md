# Phase 0 baseline · 2026-12-22

Revision `9d1b5b3`, clean main at start. The audit used a temporary Git archive. No solver changes. All measurements below are from this run unless marked historical.

macOS 26.2 arm64, Apple M3, 8 GiB. Python 3.14.2, OpenCV 5.0.0 with Cocoa, NumPy 2.5.4. Node 24.13.0 and sharp 0.35.0. Android Studio JBR 21.0.8 selected instead of the shell JDK 25.0.1. SDK platform 35 and Build Tools 36.1.0 available. No Gradle required. ADB was outside the shell PATH. No camera, phone or emulator session was used.

## Reproduced reference benchmark

Each engine received image pixels, language, straight mode and target words. The file identifier only selected the input. The evaluator compared predicted dimensions, then cells and ordered paths at the correct dimensions. The mobile run disabled tolerance per the fixture protocol. Python used its production orientation logic and counted only exact results. The historical mobile CSV matched the new run on all 64 rows for dimensions, correct cells and exact reference paths.

| Metric | Desktop Python | Android engine in Node |
|---|---:|---:|
| Any grid returned | 18/64 | 19/64 |
| Correct rows / correct columns | 18/64 each | 18/64 each |
| Both correct | 18/64 (28.13%) | 18/64 (28.13%) |
| Correct bordered / borderless | 18/32 and 0/32 | 18/32 and 0/32 |
| Wrong dimensions / no grid | 0 and 46 | 1 and 45 |
| English cells on aligned grids | 1356/1356 (100%) | 1356/1356 (100%) |
| Arabic cells on aligned grids | 1315/1356 (96.98%) | 1338/1356 (98.67%) |
| Combined aligned cells | 2671/2712 (98.49%) | 2694/2712 (99.34%) |
| Exact English paths | 92/92 | 92/92 |
| Exact Arabic paths | 85/92 | 87/92 |
| Aligned exact paths | 177/184 (96.20%) | 179/184 (97.28%) |
| Full-set exact path recovery | 177/656 (26.98%) | 179/656 (27.29%) |
| Full-set correct cells, failures scored zero | 2671/11360 (23.51%) | 2694/11360 (23.71%) |
| Standalone exact paths from transcriptions | 656/656 | 656/656 |

All correct sizes were framed 8 through 16. The framed Arabic 18×18 case returned 16×16 in JavaScript and produced four candidate paths in the wrong coordinate system. They receive zero credit. No PNG corner labels are supplied. A wrong size is separate from a positive detection on a negative image.

On the 18 aligned images the engines returned 177 and 179 strict paths respectively, all correct. Precision there was 100% and F1 was 98.06% and 98.62%. Every query on these fixtures is positive. See the [negative probes](BUG_TRACKER.md) before interpreting precision. Desktop additionally marked six Arabic paths tentative. All six matched the expected coordinates of شعاع and were excluded from exact counts.

| Framed Arabic size | Python cells | JS cells | Python paths | JS paths |
|---|---:|---:|---:|---:|
| 8 | 63/64 | 62/64 | 7/8 | 7/8 |
| 9 | 81/81 | 80/81 | 8/8 | 7/8 |
| 10 | 93/100 | 97/100 | 7/8 | 8/8 |
| 11 | 120/121 | 120/121 | 7/8 | 7/8 |
| 12 | 142/144 | 143/144 | 11/12 | 11/12 |
| 13 | 168/169 | 165/169 | 12/12 | 11/12 |
| 14 | 192/196 | 192/196 | 11/12 | 12/12 |
| 15 | 203/225 | 225/225 | 11/12 | 12/12 |
| 16 | 253/256 | 254/256 | 11/12 | 12/12 |

Median detection over all images was 8.08 ms for Python and 16.96 ms for JS. Many frames were rejected early. Median read-stage times on the aligned grids were 51.62 ms English and 63.39 ms Arabic on desktop, with JS solve after detection at 89.67 ms and 46.50 ms respectively. Stage boundaries differ. These single-run timings are indicative.

All 32 paired layouts matched for letters, words and answers. All 32 word files matched the manifest. The printable pack contained 64 pages whose extracted IDs and letter rows matched the manifest. Pages 6, 22 and 54 rendered correctly in Poppler. pypdf reported a nonfatal object-offset warning on open.

## Existing desktop checks

- All 25 tests passed in 3.621 s, including rectangular 8×12, ruled 13×13, blank and text negatives, rotation, mask, full row reversal, free paths and numerical tests.
- Both originals scored 244/244 cells combined, eight exact words per board and ROBOT absent. Ten projected scenes scored 1000/1000. Acquisition failed at pitch 10, 12 and 14 in the angled pitch sweep. Tilt scored 100/100 through 60°, 99 at 65°, 95 at 70° and no grid at 75°. These limits depend on this scene.
- With known geometry, the light gradient gave 50/100 for Otsu and 100/100 for adaptive thresholding. Horizontal blur lengths 3, 5, 7, 9, 11, 13 and 15 gave 100, 97, 91, 74, 45, 24 and 17 correct cells per hundred. Noisy input gave 100, median filtering 87, Gaussian and bilateral 100.
- T6 recovered 60/80 correspondences in both cases. RANSAC true RMSE was 0.0872 and 0.0864 pixels. Maximum NCC absolute difference was below 0.000006. Connected partitions matched with zero morphology mismatches.
- Clean bonus Arabic and bent boards were fully recognized. Arabic scored 10 exact words. Free search found 19 paths for 10 words. Median free search including trie construction was 0.205 ms over 500 trials. Exact standalone straight search medians over 500 runs were 0.147 and 0.199 ms on the two English transcriptions.
- B1 scale and defocus sweep across 22 variants per language yielded Arabic 2063/2200 (93.77%) and English 2180/2200 (99.09%). First perfect dotted-cell count was at 24 px per cell in the unblurred sweep. At pitch 40 and sigma 2.2 Arabic fell to 51/100 and English to 93/100. The Arabic bonus uses a template font. This is separate from the 64-image benchmark.
- Headless CLI, folder, debug export, Arabic, free, combined Arabic/free, periodic capture and 10-frame MP4 recording ran successfully. Scoring a saved first still returned 100/100 independently and from the saved board. That snapshot was a file input.

## Synthetic video and resource measurements

The in-memory 204-frame 1280×720 sequence and the decoded 24 fps MP4 both gave the following zero-based transitions.

| Frame | 0 | 2 | 4 | 144 | 145 | 154 | 156 | 158 |
|---|---|---|---|---|---|---|---|---|
| State | LOCK | READ | TRACK | LOST | SEARCH | LOCK | READ | TRACK |

Initial detection took 12.27 ms. The second board took 17.59 ms to detect. Each acquired on its fifth visible frame, four frame intervals after appearance (167 ms at 24 fps). Processing totals for those five frames were 107.43 and 150.17 ms excluding capture and display. Six reads, two solve decisions and 11 detection calls occurred, including one detection during the initial 24 stable frames. The search counter counts completed orientation decisions, each evaluating four orientations.

| Measurement | Historical desktop summary | Fresh run |
|---|---:|---:|
| Reciprocal median processing time | 137.00 fps | 136.33 fps |
| p95 frame time | 8.71 ms | 9.02 ms |
| Median / p95 mean corner error | 0.897 / 1.456 px | 0.897 / 1.456 px |
| Tracked / exact quarter masks during cover | 36/36 and 36/36 | 36/36 and 36/36 |
| Final board | 144/144 | 144/144 |

184 TRACK frames excluding reads had median 7.342 ms and p95 8.494 ms. Median preparation, flow and projection were 1.184, 0.875 and 5.263 ms. Projection includes visibility and periodic refinement. The read stage median was 33.206 ms across six samples. The decoded CLI run reported 136.0 processing fps. A separate timed replay took 1.85 seconds wall time, 3.51 user and 0.36 system CPU seconds, about 2.09 CPU cores on average, with peak RSS 141,197,312 bytes. These values include Python and decoding. They do not measure displayed camera fps.

## Android checks

A fresh test build passed zip alignment and APK v2/v3 signature checks. All three npm scripts passed. Four samples at four rotations yielded 2400/2400 cells. Synthetic motion retained 29/29 evaluated frames per board, 116/116 overall. Mean corner errors were 1.284, 0.977, 0.840 and 0.883 px relative to the projected reference detection. The cover assertion only checks nonempty masks. The packaged HTML smoke test used simulated DOM, media and canvas, including 13 lab modes. Installation, camera permissions, real rendering, torch, lens switching and device speed are unverified.

## Phase 1 reproducibility check · 2026-12-22

Full run `20261222T110253.767659Z` used the same revision and machine, a dirty tree containing test and documentation work, seed 501, Pillow 13.0.0 and WordLens-Tests + synthetic-v1. The permanent reference is `tools/bench/phase0.json`. All 128 engine-image records matched their own Phase 0 rows on detected dimensions, correct cells and exact path hits. The original measurements above remain the baseline.

| Measure | Phase 0 desktop | Phase 1 desktop | Phase 0 JS | Phase 1 JS |
|---|---:|---:|---:|---:|
| Correct dimensions | 18/64 | 18/64 | 18/64 | 18/64 |
| Correct frameless | 0/32 | 0/32 | 0/32 | 0/32 |
| Aligned English cells | 1356/1356 | 1356/1356 | 1356/1356 | 1356/1356 |
| Aligned Arabic cells | 1315/1356 | 1315/1356 | 1338/1356 | 1338/1356 |
| Exact paths over all images | 177/656 | 177/656 | 179/656 | 179/656 |
| Transcription paths | 656/656 | 656/656 | 656/656 | 656/656 |
| Median detection, ms | 8.08 | 11.14 | 16.96 | 18.75 |

On the reference set, median / p95 still processing was 12.76 / 104.80 ms on desktop and 19.82 / 123.77 ms in Node. Desktop includes drawing. JS excludes WebView rendering. Both exclude loading and harness transfers. The desktop 204-frame video gave 134.14 processing fps and 10.02 ms p95, compared to 136.33 fps and 9.02 ms in Phase 0. Median corner error stayed at 0.897 px with 36/36 exact quarter masks, six reads and two solve decisions. Single-run time variation cannot establish a change in algorithm performance.

### Additional measured coverage

| Input group per engine | Desktop dimensions | JS dimensions | Desktop exact paths | JS exact paths |
|---|---:|---:|---:|---:|
| Generated development | 9/44 | 16/44 | 27/137 | 43/137 |
| Generated validation | 8/44 | 16/44 | 24/132 | 40/132 |
| Robustness development | 101/104 | 100/104 | 254/312 | 230/312 |
| Robustness validation | 102/104 | 99/104 | 264/312 | 245/312 |

The robustness series uses two clean parents per split with 51 derivatives each. Its easier starting layouts explain why its dimension rates should be compared only within that series. The independent oracle includes incidental paths for planted words. No thresholds were tuned.

- On aligned Arabic references, corner / other edge / interior counts were 32/36, 331/360 and 952/960 for desktop and 36/36, 355/360 and 947/960 for JS. Signed dot counts matched on 596/633 and 615/633 dotted cells respectively. Desktop had 25 errors with a full-span thin component. See the [open findings](BUG_TRACKER.md).
- Across direct scored search probes each engine returned 701 true paths with zero false positives and zero false negatives. Precision, recall, F1 and path recovery were 1.0 in this scope. The additional bounded free-path stress test validated 2,240 paths per engine. Median / p95 direct search times were 0.234 / 0.940 ms and 0.151 / 0.525 ms.
- Each engine accepted 2/10 negative images. Neither returned an exact or tentative word on those ten. The separate all-absent puzzle yielded one false tentative MOON per engine.
- Across 13 motion scenarios each engine processed 391 frames. The stationary board first showed the correct path at frame 4 (167 ms at 24 fps). Median projected center errors were 0.61 px and 5.17 px on that scenario. Both recovered four intervals after reappearance and displayed an obsolete path for all 60 changed frames after partial replacement. JS ended the fast sequence without the word.
- There were 252 fully successful and 490 incomplete evaluations across 742 still evaluations. Primary categories were 243 recognition, 228 detection, eight segmentation, five dimension, four false grid and two orientation cases. All 3,094 reported cell error crops were checked for valid 44×44 bounds across 253 sheets. These are measurements across varied difficulty levels.

### Checks and artifacts

Quick run `20261222T105839.442864Z` had 226 evaluations and 182 PASS, 21 XFAIL, two FAIL, two SKIP and two HARDWARE. Both automatic previous and manual comparison in the full run pointed to that quick run, with 226 shared evaluations each and no change in dimension correctness. The earlier development draft `20261222T105508.077128Z` is superseded. Its evaluator had duplicate-query counting, transcription, perspective input type and incomplete dashboard issues. Exclude that draft from performance and accuracy comparisons.

The full ledger had 235 PASS, 21 XFAIL, three FAIL, two SKIP, two HARDWARE, zero XPASS and zero UNAVAILABLE. Both runs exited 1. The six evaluator tests, 25 original desktop tests, numerical, bonus, CLI and saved-image checks, three JS scripts, editor check and temporary APK build, alignment and v2/v3 signature checks passed. The full command took 94.11 s wall time with a reported peak RSS of 359,841,792 bytes (about 343 MiB, not a simultaneous sum across processes). Output used about 53 MiB. The local dashboard was inspected in Safari. See [the guide](TESTING_GUIDE.md) to reproduce it. No device or live camera was tested.
