# AI assistance record

The user provided the assignment description, two unsolved inputs, their illustrated solutions, a word list and a request for working code and an explanatory report. OpenAI Codex wrote the code, tests, documentation and report, ran the file-based experiments and inspected the outputs. The decisions below describe what was used or ruled out while preparing this implementation. They do not claim independent student validation or authorship.

| Task | Assistance retained | Alternatives ruled out or revised |
|---|---|---|
| T1 | Common camera/video/photo source, debug measurements, snapshot exporter, CSV timings and controlled experiments. | A 5 x 5 median filter damaged thin strokes. The reader uses light Gaussian smoothing and local thresholding. |
| T2 | Quadrilateral proposals, subpixel adjustment, projection spectra, occupancy check, transforms and neighbor lists. | Selecting the largest contour can pick the paper. Peak regularity and occupied cells determine the chosen grid. |
| T3 | OpenCV stroke templates, a typeset alphabet sheet, normalized correlation, hole and shape penalties, four rotations and constrained search. | No OCR engines, learned classifiers or answer tables. Unrestricted edit-distance matches would inflate positives. The alternative must be a close top-three candidate. |
| T4 | Lucas-Kanade tracks, RANSAC, three-frame evidence, sharpness gate, keyframe alignment and page-change checks. | The initial incremental tracker held 28/36 covered frames. Reference alignment raised this to 36/36. A same-size replacement initially kept stale letters. A second difference check and regression test were added. |
| T5 | Reusable color layer, pose smoothing, cell visibility mask, inverse projection and keyboard controls. | Painting through a cover was avoided by masking before projection. A synthetic preview is explicitly labeled. It cannot verify live camera behavior. |
| Validation | Manual transcription from the supplied visuals, code-generated test data, 14 tests, overlays, measurements and a five-page report. | No invented camera results, team identities, student contributions or live recording. |

The supplied reference solutions were inspected to verify intended paths. They are excluded from folder input. The seven-row alphabet image was typeset offline with local fonts using Pillow as an asset-preparation tool. The solver, tests and numerical evaluation import only the Python standard library, NumPy and OpenCV. The PDF and distribution video were prepared separately with document and video tools.

Before handing in the project, record team review, member responsibilities, changes to generated code, independent live measurements and any further AI assistance here.

## Extension work

OpenAI Codex implemented T6, B1 and B2 and rewrote the PDF in Arabic. The user requested all three extensions. No physical camera footage or team contributions were supplied.

| Task | Retained | Revised or excluded |
|---|---|---|
| T6 | Standalone NumPy implementations, exact and degenerate cases, OpenCV comparisons and written answers. | Kept OpenCV out of the core module. A reduced SVD would drop the necessary null vector in a four-pair fit. Full right singular vectors are used for that case. |
| B1 | Offline typeset isolated and contextual Arabic glyph atlases. Body correlation, dot estimation, family scoring and RTL display. | The internal stroke of kaf could look like a dot. An additional outline check treats it as part of the glyph. The vertical extent of a merged dot cluster helps distinguish three from two. |
| B2 | Trie, backtracking with a visited bit mask, all paths in JSON, cached polyline with direction arrow and N to cycle. | Reusing a cell and returning just the first solution were excluded. The timing separates search from the full camera pipeline. |
| Validation | Generated two printable fixtures and 11 additional tests, timed 500 searches, compared two 22-case scale/blur sweeps. | The same typeface appears in the Arabic reference bank and synthetic test sheet. These results do not establish generalization to arbitrary fonts. |

Offline atlas preparation used Pillow and local fonts. At runtime the solver still requires only NumPy, OpenCV and the Python standard library. The numerical tasks use no learned model. No member review or camera trial is claimed.
