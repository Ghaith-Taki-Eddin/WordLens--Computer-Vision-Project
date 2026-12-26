# WordLens — Computer Vision Project Report

**Academic submission | Desktop implementation and Android extension | Version 1.1.0**

**Repository:** [WordLens--Computer-Vision-Project](https://github.com/Ghaith-Taki-Eddin/WordLens--Computer-Vision-Project)  
**Team members, course and supervisor:** To be completed by the submitting team.

## Abstract

WordLens is a local computer-vision system that reads printed English and Arabic word-search puzzles and highlights requested words directly on the original image or live camera view. It combines geometric grid detection, projective rectification, classical template-based character recognition, discrete word-search algorithms and motion tracking. The desktop implementation uses Python, OpenCV and NumPy; the independent Android implementation uses Java and a JavaScript vision engine hosted in an offline WebView. Both engines support framed and frameless grids with 5–20 rows and columns. On the 64-image reference corpus, the desktop and Android engines recovered the correct dimensions of all 64 boards. They recovered 645 and 631 of 656 exact reference paths respectively. The report describes the implementation, mathematical methods, experiments, limitations and the independent NumPy numerical exercise (T6).

![English perspective example and word paths](english-demo.png)

*Figure 1. Desktop result on a photographed English puzzle; eight of nine requested words are present. ROBOT is intentionally absent.*

![Arabic puzzle and projected solution](arabic-demo.png)

*Figure 2. Desktop Arabic result with ten matching words.*

## 1. Objectives and scope

The implementation addresses five main computer-vision tasks, one independent numerical task and two extensions:

| Task | Implemented deliverable |
| --- | --- |
| T1 — Acquisition and preprocessing | Image, folder, video or camera input on desktop; grayscale processing, filtering, diagnostics and export |
| T2 — Grid localization | Framed quadrilateral detection, independent axis counts, frameless lattice fallback, perspective correction and cell geometry |
| T3 — Recognition and search | English character templates, four orientations, exact eight-direction search and conservative uncertain matches |
| T4 — Temporal tracking | Sharpness and stability gates, multi-frame recognition, pyramidal Lucas–Kanade, robust pose estimation and reacquisition |
| T5 — Augmented visualization | Color-coded paths, inverse projection, visibility masking, original and annotated snapshots, structured results |
| T6 — Numerical exercise | Independent NumPy implementations of DLT, RANSAC, inverse warping, NCC, morphology and connected components; comparison against OpenCV |
| B1 — Arabic | Isolated Arabic character body recognition and dot disambiguation; right-to-left labels |
| B2 — Non-straight paths | Trie-guided depth-first search, backtracking and enumeration without revisiting a cell |
| Android extension | Independent local JS recognition and tracking, native camera/file integration, offline UI, diagnostics, Vision Lab and test release |

The solver accepts a supplied word list and an image; reference transcriptions, answer paths and expected dimensions are evaluation data only. It is not a general document OCR or translation application.

## 2. Architecture and implementation

The vision pipeline separates geometry, reading, search and display. This separation allows image recognition and search to be tested independently.

```mermaid
flowchart TD
    A["Image / camera frame"] --> B["Grayscale and threshold masks"]
    B --> C["Framed candidate detection"]
    C --> D{"Verified frame?"}
    D -->|Yes| E["Grid geometry"]
    D -->|No| F["Glyph centers and projective lattice"]
    F --> E
    E --> G["Perspective rectification"]
    G --> H["Cell descriptors and template scores"]
    H --> I["Orientation selection and word search"]
    I --> J["Board-space highlight layer"]
    J --> K["Inverse projection and visibility mask"]
    K --> L["Display / image / JSON"]
    E --> M["Optical flow and robust pose tracking"]
    M --> K
```

| Component | Desktop file | Android file |
| --- | --- | --- |
| Entry point and acquisition | [__main__.py](../desktop/ar_wordsearch/__main__.py) | [MainActivity.java](../android/app/src/main/java/app/wordlens/camera/MainActivity.java), [app.js](../android/app/src/main/assets/app.js) |
| Grid detection and geometry | [grid.py](../desktop/ar_wordsearch/grid.py), [borderless.py](../desktop/ar_wordsearch/borderless.py) | [vision.js](../android/app/src/main/assets/vision.js) |
| Character recognition | [reader.py](../desktop/ar_wordsearch/reader.py), [arabic.py](../desktop/ar_wordsearch/arabic.py) | vision.js |
| Search and orientation | [search.py](../desktop/ar_wordsearch/search.py), [paths.py](../desktop/ar_wordsearch/paths.py) | vision.js |
| Video state and tracking | [engine.py](../desktop/ar_wordsearch/engine.py) | [tracking.js](../android/app/src/main/assets/tracking.js) |
| Rendering and diagnostics | [render.py](../desktop/ar_wordsearch/render.py) | app.js, [lab.js](../android/app/src/main/assets/lab.js) |
| Independent numerical exercise | [makeup/core.py](../desktop/makeup/core.py), [makeup/compare.py](../desktop/makeup/compare.py) | Not part of mobile T6 comparison |

### 2.1 Technologies and design choices

- Python, OpenCV and NumPy support fast matrix operations, image acquisition and classical vision.
- The production engines use local character templates instead of external OCR, neural recognition or cloud inference. This makes the narrow isolated-letter task interpretable and avoids a training or network requirement.
- Java provides Android permissions, lifecycle and storage integration. JavaScript implements the mobile vision and tracking independently rather than calling a Python server.
- UTF-8 represents the word list; JSON stores geometry, zero-based cell indices, neighbors, alternative characters and path results. Desktop additionally records CSV performance metrics and optional annotated MP4.

## 3. Image acquisition and preprocessing (T1)

For each source image, the desktop converts OpenCV BGR pixels to grayscale. A grayscale image encodes intensity rather than color. A standard approximate conversion is:

$$I=0.299R+0.587G+0.114B$$

The detector scales the long side to at most 800 pixels for candidate generation while retaining original pixels for reading and final rendering. A 3×3 Gaussian blur reduces small intensity fluctuations; the desktop adaptive mask uses a Gaussian-weighted 31×31 neighborhood and offset 9, with inverse binary output (ink is foreground).

Otsu thresholding supplies a second mask. For a candidate threshold, it partitions the intensity histogram into two classes and maximizes between-class variance:

$$\sigma_B^2(t)=\omega_0(t)\omega_1(t)[\mu_0(t)-\mu_1(t)]^2$$

A global threshold works well on uniformly lit paper; local thresholding handles spatially varying illumination better. The two masks provide complementary detection candidates.

Morphological opening uses erosion followed by dilation. In a foreground mask, erosion is the minimum over the structuring element and dilation is the maximum. Long horizontal and vertical structuring elements isolate printed rules. The framed detector extracts both line orientations from the same binary mask, unions and dilates them, then subtracts the result. This avoids breaking line intersections prematurely. Recognition uses its own original-image rectification rather than the reduced detector image.

## 4. Grid detection and perspective correction (T2)

### 4.1 Framed detection

The first route finds contours from both masks, approximates polygons with Douglas–Peucker and filters insufficient area, unsuitable geometry and non-convex quadrilaterals. Subpixel corner refinement improves the geometric estimate. A large contour alone is not sufficient because the boundary may belong to a page or a shadow.

Each candidate is transformed to a 384×384 inspection patch. After rule removal and an 11-pixel rim exclusion, the algorithm sums ink on each axis. A grid with regularly centered letters produces a periodic profile.

For profile $p[n]$ with $N$ samples, define its ink-normalized Fourier coefficient:

$$F(k)=\frac{\sum_{n=0}^{N-1}p[n]e^{-2\pi i kn/N}}{\max(1,\sum_{n=0}^{N-1}p[n])}$$

The implementation uses the centered score $-\operatorname{Re}(F(k))$, rather than just magnitude. Letter centers are half a cycle from cell boundaries, whereas printed boundary lines can contribute the opposite phase. Desktop computes the coefficients using NumPy FFT; Android calculates the relevant frequency scores directly.

Rows and columns are estimated independently for integer candidates 5–20. Acceptance requires a peak of at least 0.10, separation of at least 0.05 from the runner-up, an alignment phase check, and sufficient populated cells. At least 78% of proposed cells must have ink fractions strictly between 2.4% and 51%, and at least 25% of cross-sections on each side must support a dark printed border. Larger plausible candidates are inspected first, and small sub-blocks are pruned once a valid frame is found. These thresholds are empirical geometric gates, not probabilities.

The earlier 8–16 detector recognized 18 of 32 framed reference boards. Phase 2A extended the axis range and corrected rule suppression and candidate ranking; framed dimension recovery reached 32/32. Detailed experiments are in [Phase 2A](PHASE_2A_REPORT.md).

### 4.2 Frameless detection

When no framed candidate survives, connected components identify continuous ink regions. Component area, bounding box, scale and center help distinguish main glyph bodies from detached marks. Small nearby marks are grouped with candidate bodies, particularly for Arabic. The detector estimates axes from local neighbor displacements and separate median pitches on each axis.

A reciprocal directional graph joins reliable adjacent bodies. Breadth-first traversal assigns initial integer lattice coordinates. Projective RANSAC fits those coordinates to observed centers and rejects inconsistent components. The final virtual boundary extends half a cell beyond supported outer centers.

A candidate must occupy at least 84% of its proposed cells, and its median mapping residual must be at most 0.135 cell. Additional checks reject poor band support, crowded corridors and repeated component geometry. Identical repeated shapes or non-letter arrays remain a potential failure mode. Framed detections retain precedence to preserve existing results.

![Frameless detection diagnostics](phase2b-page.png)

*Figure 3. Component grouping, lattice inliers and recovered virtual boundaries on a full PDF page.*

![Frameless grid on simulated desk](phase2b-desk.png)

*Figure 4. Recovered geometry from an 8×12 simulated desk view. Green grid lines are diagnostic annotations, not original printed rules.*

Phase 2B added this fallback and recovered 32/32 previously unsupported frameless reference boards without changing framed predictions. See [Phase 2B](PHASE_2B_REPORT.md).

### 4.3 Homography, DLT, RANSAC and resampling

A planar perspective transformation is represented by a nonsingular 3×3 matrix $H$, defined up to nonzero scale:

$$\begin{bmatrix}x'\\y'\\1\end{bmatrix}\sim H\begin{bmatrix}x\\y\\1\end{bmatrix}$$

After division by the homogeneous third coordinate, a source pixel maps to the corrected grid. Four non-degenerate point correspondences provide eight scalar constraints for the eight effective degrees of freedom. DLT forms the homogeneous linear system $Ah=0$; normalized DLT centers and scales the input points before solving it using SVD or, in the mobile implementation, a Jacobi eigensolver on the normal equations. The desktop real-time path uses OpenCV transformation functions; T6 contains an independent numerical implementation.

For correspondence sets containing outliers, RANSAC repeatedly samples four pairs, estimates a homography, measures reprojection errors, selects the best consensus and refits using inliers. It is used in lattice estimation and camera pose tracking. RANSAC is not a replacement for DLT; it is a robust sampling and model-selection procedure.

Final rectification uses 44 pixels per cell. For an $r\times c$ grid the desktop board raster is $44c\times44r$. Inverse warping maps each output position back into the original image. Bilinear interpolation estimates an intensity at fractional coordinates using its four adjacent samples:

$$I(a,b)=(1-a)(1-b)I_{00}+a(1-b)I_{10}+(1-a)bI_{01}+abI_{11}$$

Here $a,b\in[0,1]$ are local fractional offsets. The inverse mapping avoids gaps in the output raster. The stored inverse homography also projects cell centers and solution paths into the original view.

## 5. Character recognition (T3 and B1)

### 5.1 English

The reader divides the perspective-corrected image into 44×44 cells, removes residual rules and crops a four-pixel perimeter. It extracts the largest connected component and records aspect ratio and hole count. A centered 28×28 descriptor is smoothed, mean-centered and normalized. A bank of seven printed faces plus generated OpenCV stroke-font variants covers A–Z.

Recognition ranks candidate templates using normalized cross-correlation:

$$\operatorname{NCC}(I,T)=\frac{\sum_j(I_j-\bar I)(T_j-\bar T)}{\sqrt{\sum_j(I_j-\bar I)^2\sum_j(T_j-\bar T)^2}}$$

Mean subtraction reduces brightness dependence and normalization reduces sensitivity to proportional contrast changes. The implementation uses vectorized matrix multiplication for all cell/template comparisons. Maximum per-letter similarities are penalized for aspect and hole mismatch (up to 0.065 and 0.04 respectively). A best score no greater than 0.32 becomes an unknown character in the desktop reader. The three top candidates remain available for diagnostics. Scores are similarity measurements, not calibrated likelihoods.

### 5.2 Arabic

Arabic isolated letters often share a similar main body while differing in dot count or position. The Arabic reader segments each cell with Otsu, selects its largest connected component as the body and evaluates detached marks by relative area, width, centroid and shape.

A signed mark count distinguishes above-body and below-body dots; special treatment handles the internal kaf stroke and some fused dot clusters. The body and family evidence are combined:

$$S=0.71S_{body}+0.29S_{family}-P+S_{mark}$$

The desktop penalty $P$ is zero for matching signed dots, 0.095 for a count mismatch on the same side and 0.32 for opposite-side or presence mismatch. The mark-shape term refines the ranking.

For example, the body of ج, ح and خ is similar. A lower mark supports ج, no mark supports ح, and an upper mark supports خ. The Arabic atlas stores isolated letters; a separate contextual atlas renders readable right-to-left display labels. The mobile reader applies analogous logic with its own implementation and thresholds.

This approach requires separated basic Arabic glyphs. It does not recognize arbitrary connected handwriting or diacritics. Fused dots and frame contamination remain known error sources.

## 6. Orientation and word-search algorithms (T3 and B2)

### 6.1 Orientation and straight search

The board is read in four quarter-turn orientations. Desktop ranks the candidates lexicographically by number of exact distinct words, tentative words and mean best character similarity. The Android engine uses a weighted score that prioritizes exact words. For an odd quarter turn, the board dimensions exchange axes.

For each requested word of length $L$, the straight search enumerates possible first cells and the eight directions $(\Delta r,\Delta c)\in\{-1,0,1\}^2\setminus\{(0,0)\}$. A candidate path is:

$$p_k=(r+k\Delta r,c+k\Delta c),\quad k=0,\ldots,L-1$$

The endpoint is checked before the individual letters. Reverse traversal of the same segment is deduplicated. For $R$ rows and $C$ columns, a single-word search has worst-case time $O(RCL)$ with a constant eight-direction factor.

Exact matches are preferred. A conservative optional uncertain path may use a nearby top-three alternative only within score-gap, cost and uniqueness limits. At most $\min(2,\lfloor L/4\rfloor)$ cells can be substituted in a straight path. An uncertain path never alters the recognized character matrix and receives no strict credit in evaluation.

For example, a 6-letter path can contain at most one such alternative. A visually ambiguous cell between E and F may support a plausible word but cannot convert an uncertain read into an exact recognition claim.

### 6.2 Non-straight search (B2)

The free-path solver builds a trie from the requested words and precomputes each cell's eight-neighbor graph. Depth-first traversal follows only valid trie prefixes. Backtracking removes the last cell, allowing another branch to be explored. A bit mask in Python (visited array in JavaScript) prevents reuse of a cell within a single path.

For the board below, CAT is found by moving right and then down:

```text
C A R
M T S
H L D
```

The exact free-path search can enumerate multiple valid paths; the display cycles through the cached solutions. Prefix pruning reduces unnecessary exploration but worst-case enumeration can still grow exponentially with word length on highly repetitive boards. The mobile implementation imposes an explicit 450,000 accepted-visit limit; the desktop implementation enumerates all simple matching paths.

## 7. Tracking and temporal stability (T4)

A video frame is not solved from scratch once a stable reading is available. The engine moves among SEARCH, LOCK, READ, TRACK and LOST. It detects a board, waits for two stable motion estimates, and gathers three sharp recognition samples before committing a solution. Still images bypass the temporal stability and sharpness gates and use one reading.

The sharpness check uses Laplacian variance and the balance of Sobel gradient energy to reject blurred or strongly directional smear. Soft score voting across valid samples favors consistently recognized letters.

The desktop seeds up to 150 good features with OpenCV and tracks them using pyramidal Lucas–Kanade. Brightness constancy gives the local optical-flow constraint:

$$I_xu+I_yv+I_t=0$$

The algorithm solves local motion using multiple nearby pixels. A pyramid starts with low-resolution approximations for larger displacement and refines the displacement on higher-resolution levels. Reliable correspondences update the board pose with RANSAC; feature spread, consensus and error checks reject invalid tracking. The desktop refines from the keyframe every fourth tracked frame and Android every sixth. This reduces cumulative drift.

The engine uses the tracked geometry to render the existing solution. When geometric tracking fails or widespread changes persist, it invalidates the current pose and reacquires the board. A partial replacement can still retain stale results, so the reset control remains available.

## 8. Augmented visualization and exports (T5)

The renderer creates a cached transparent board-space highlight layer. A straight match is a line between cell centers; a free match is a polyline through all centers with a start marker and directional endpoint. Exact, uncertain and absent states are distinguished. The original source image is not overwritten.

To display the result at the photographed angle, the layer is projected via inverse homography. Alpha blending combines it with the original pixels:

$$C_{out}=\alpha C_{overlay}+(1-\alpha)C_{source}$$

The mobile canvas uses its own multiply compositing. Visibility checks compare current cells with the clear reference using ink and illumination differences. Covered areas are masked before the highlight layer is presented. A smoothed pose can reduce visual jitter while exported coordinates retain the recorded geometry.

Desktop can save raw and annotated PNG, JSON, CSV timings and optional MP4. Android saves raw or annotated PNG and structured JSON. The JSON includes dimensions, corners, coordinate mapping, cells, neighbors, ranked characters and paths. Cell indices are zero-based and row-major; a flat index is $rC+c$.

## 9. Independent numerical implementation (T6)

The numerical exercise in [makeup/core.py](../desktop/makeup/core.py) implements the key mathematical operations with NumPy, independently of the production OpenCV path. Its comparison program uses OpenCV as the reference rather than as the implementation of the custom routines.

The recorded comparison uses two supplied images, 80 transformed point pairs per image and 20 deliberately corrupted correspondences. The outputs in [t6.json](../desktop/results/t6.json) are:

| Metric | Example 1 | Example 2 |
| --- | ---: | ---: |
| DLT vs OpenCV reprojection RMSE (px) | 2.20×10⁻¹¹ | 9.15×10⁻⁷ |
| Custom / OpenCV RANSAC inliers | 60 / 60 | 60 / 60 |
| Custom RANSAC true RMSE (px) | 0.0872 | 0.0864 |
| OpenCV RANSAC true RMSE (px) | 0.0872 | 0.0871 |
| Inverse warp mean absolute intensity difference | 0.000238 | 0.000352 |
| NCC maximum absolute difference | 5.15×10⁻⁶ | 5.30×10⁻⁶ |
| Morphology mismatching pixels (each of four operations) | 0 | 0 |
| Foreground components, custom / OpenCV | 108 / 108 | 151 / 151 |
| Identical connected-component partitions | Yes | Yes |

The comparison supports numerical agreement on these inputs. It does not demonstrate universal equivalence under all degenerate geometries, nor does it measure OCR accuracy. The custom module also supports flood-fill connectivity and uses batched NCC to bound working memory.

## 10. Android implementation and Vision Lab

Version 1.1.0 ports both framed and frameless detection to the separate JavaScript engine, preserving the offline architecture. The Java host loads a bundled HTML page, handles camera permission, file import/export and activity lifecycle. The manifest declares CAMERA and no INTERNET permission.

The interface supports sample puzzles, photo import, camera capture, word-list entry, freezing, path cycling and result export. The Vision Lab offers 13 processing/diagnostic modes and a letter inspector that exposes candidate scores and marks. Tracking reuses frame buffers and skips duplicate video timestamps when available.

An Android 16 emulator installation and launch were recorded. The APK signature and alignment were verified using Android SDK utilities. This was an emulator/package validation, not a physical-camera performance trial. See [Android report](ANDROID_V1_1_REPORT.md) and [release test results](../releases/android/v1.1.0/TEST_RESULTS.md).

## 11. Evaluation methodology and results

### 11.1 Dataset and protocol

The reference corpus contains 64 images: English and Arabic, square sizes 5×5 through 20×20, with paired framed and frameless variants. There are 32 distinct underlying layouts. Paired variants have identical transcriptions and targets and therefore are not independent layouts. The printable PDF contains the same puzzles in page context.

The solver sees the input pixels, selected alphabet, search mode and requested words. The evaluator alone uses reference dimensions, character labels and paths. The benchmark separately records geometry, recognition, strict and tentative paths, negative controls and synthetic motion. Accuracy is not inferred from similarity scores.

- **Dimension accuracy:** correct row and column counts divided by evaluated boards.
- **Cell accuracy:** correctly recognized cells divided by reference cells.
- **Exact path recovery:** correctly recovered ordered reference paths divided by reference paths.
- **False exact paths:** returned exact paths not present in the reference.
- **Complete board:** every cell and strict path correct, without uncertain output.

### 11.2 Recorded reference results

| Metric | Original Android | Desktop Phase 2B | Android v1.1.0 |
| --- | ---: | ---: | ---: |
| Correct board dimensions | 18/64 (28.1%) | 64/64 (100%) | 64/64 (100%) |
| Correct cells | 2,694/11,360 (23.7%) | 11,208/11,360 (98.7%) | 11,213/11,360 (98.7%) |
| Exact reference paths | 179/656 (27.3%) | 645/656 (98.3%) | 631/656 (96.2%) |
| English exact paths, final engines | — | 328/328 | 328/328 |
| Arabic exact paths, final engines | — | 317/328 | 303/328 |
| False exact paths, final engines | — | 0 | 0 |

The desktop phase progression was 18/64 correct dimensions initially, 32/64 after Phase 2A and 64/64 after Phase 2B. Strict image paths progressed from 177/656 to 319/656 and then 645/656. Desktop isolated transcription search recovered 656/656 reference paths, showing that the remaining image-based errors do not imply failure of the search algorithm.

Both final engines obtained 72/72 correct dimensions on the rotated rectangular geometry checks and 64/64 correct dimensions on the full-page PDF inputs. The desktop report also recorded 53/64 boards with all strict paths correct and 44/64 completely correct boards, with eight tentative paths reported separately.

### 11.3 Motion and performance

The archived desktop synthetic video benchmark reported a median processing rate of 133.87 fps and p95 processing time of 9.12 ms after Phase 2B. These host-side measurements exclude physical-camera limitations and should not be interpreted as camera or display FPS. The Android synthetic motion checks retained tracking on the supplied 29 measured frames per sample; harder benchmark scenarios such as fast movement, blur and partial replacement were less reliable.

### 11.4 Reproducibility and current verification

Historical and maintenance results are distinct. The latest source-cleanup verification on 26 December 2026 compared clean revision `9065732` and the updated code in the same environment. All 226 still-image evaluations matched for geometry, characters, exact and tentative paths. The five failing checks also matched: desktop `test_cycle_without_rereading`, numeric-table rejection on both engines, and tentative orientation on both engines. The quick suite still exits nonzero; these failures are not concealed or reclassified. See [progress](PROGRESS.md) and [open findings](BUG_TRACKER.md).

The recorded measurements are tied to the specified test corpus, environment and historical reports. They do not establish accuracy on unseen fonts, uncontrolled photographs or physical phones.

## 12. Limitations and future work

1. **Non-letter grids:** regular digit or circle arrays can satisfy geometric checks. Future content validation should reject these without degrading valid puzzle detection.
2. **Arabic segmentation:** fused dots, edge contamination and similar bodies still cause errors, especially ش/ض.
3. **Orientation:** tentative paths can outweigh visual evidence when all requested words are absent. Strong exact and visual evidence should be considered before tentative matches.
4. **Tracking:** fast camera motion, full occlusion, severe blur and local page replacement can cause loss or stale highlights. Physical testing is needed.
5. **Generalization:** the system assumes planar printed boards, isolated characters and approximately regular spacing. Handwriting, curled pages, decorative fonts and heavy perspective may reduce reliability.
6. **Hardware and submission evidence:** a real-camera trial, independent unseen inputs, approximately ten real snapshots and a continuous 2–4 minute live recording remain to be collected if required by the course. Emulator launch and synthetic motion are not substitutes.
7. **Path complexity:** the number of free paths can grow exponentially; the mobile visit cap controls excessive work but may omit results on pathological inputs.

Phase 2C content validation is a proposed future step, not a completed feature.

## 13. Reproduce the project

Run the following from the repository root on a supported Python installation:

```bash
cd desktop
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ar_wordsearch --source examples/example_2.jpg --words words.txt
python -m ar_wordsearch --lang ar --source bonus/arabic.png --words bonus/arabic.txt
python -m ar_wordsearch --free --source bonus/bent.png --words bonus/bent.txt
python -m ar_wordsearch --source 0 --words words.txt
```

Run numerical comparisons in a disposable copy because the comparison rewrites the archived T6 results file. From the repository root, reproduce the benchmark with the dependencies in the [testing guide](TESTING_GUIDE.md):

```bash
python3 tools/run_tests.py --quick
python3 tools/run_tests.py --all
node fixtures/check-paths.js
```

See the [desktop guide](../desktop/README.md), [Android build guide](../android/README.md) and [benchmark protocol](BENCHMARK_GUIDE.md) for detailed commands, tools, Android SDK requirements and interpretation of the results.

## 14. Conclusion

WordLens integrates classical computer vision, numerical optimization and graph-based search in a practical augmented word-search solver. The staged design makes geometry, character recognition, word search and temporal tracking separately testable. Framed and frameless detection substantially increased reference-corpus coverage; Arabic recognition and free paths extend the original English straight-search task. The independent NumPy exercises demonstrate the mathematics underlying selected library operations. The results support the stated controlled evaluation scope, while Arabic dot errors, negative-grid validation and physical camera testing remain open areas of improvement.

## 15. Contribution and assistance record

The repository contains the original [desktop AI assistance record](../desktop/AI_LOG.md) and [Android implementation record](../android/AI_LOG.md). They document AI-generated code, tests, documentation and limitations. This consolidated report was prepared from the repository implementation and recorded experiments with AI assistance. It does not invent team member names, individual contributions or unperformed hardware measurements. The submitting team should complete its own contribution statement and record its independent review and any subsequent experiments before submission.

## Appendix — supporting technical records

- [Processing architecture](ARCHITECTURE.md)
- [Phase 2A framed detection](PHASE_2A_REPORT.md)
- [Phase 2B frameless detection](PHASE_2B_REPORT.md)
- [Android v1.1.0 report](ANDROID_V1_1_REPORT.md)
- [Original and Phase 1 baseline](BASELINE_RESULTS.md)
- [Benchmark method](BENCHMARK_GUIDE.md)
- [Testing and reproduction](TESTING_PLAN.md)
- [Current project progress](PROGRESS.md)
- [Known defects and limitations](BUG_TRACKER.md)
- [Physical camera test plan](MANUAL_CAMERA_TESTS.md)
