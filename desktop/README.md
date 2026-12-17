# AR Word Search Solver | T1-T6 + B1 + B2

Read README_AR.md for the Arabic guide and all six camera/image launch commands. The additional modes are documented below.

A Python package for the five required stages of the computer vision assignment. It reads a framed 8-16 row and 8-16 column puzzle, decides which way is up by searching for the supplied words, and projects the results onto the source image. It uses OpenCV, NumPy and the Python standard library. All recognition runs locally.

## Start here on macOS

Unzip the project. Open Terminal in the extracted AR_WordSearch folder. Use a graphical Python installation, preferably Python 3.11-3.14. These commands create an isolated environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ar_wordsearch --source examples/example_2.jpg --words words.txt
```

This compact source edition includes both stills, the manual labels, tests and numerical results. The video files, illustrated answer sheets and generated screenshots are omitted. Run python make_video.py to create the synthetic input used on page 5 of the report. Run python evaluate.py --preview to generate the annotated video and all synthetic snapshots. To see the supplied stills, run the commands below.

```bash
python -m ar_wordsearch --source examples --words words.txt
python -m ar_wordsearch --source examples/example_2.jpg --headless
```

Each still opens independently. Press Space for the next image. Folder mode ignores names containing "solution". An image is read once, so it does not have video voting or the video blur gate. For a live camera, print the first supplied puzzle and run the command below.

```bash
python -m ar_wordsearch --source 0 --words words.txt
```

Allow camera access to Terminal if macOS asks. Try source 1 if another webcam is selected. Show the entire black border, keep the page flat, and aim for at least 30 camera pixels per cell. Hold still for a moment until TRACK appears. The camera requests 1280 x 720. Check the actual dimensions in the metrics file. If the camera is busy, close other camera apps. A headless OpenCV wheel lacks GUI support.

| Control | Action |
|---|---|
| Space | Pause or resume video, advance a still |
| S | Save raw PNG, annotated PNG and detailed JSON |
| D | Toggle cell centers, flow points, border and stage timings in milliseconds |
| R | Clear the current reading and reacquire |
| Q or Esc | Quit and finalize recording |

Use lowercase keys. While paused, D changes the next processed video frame. The legend uses matching colors for exact words, a question mark for tentative words, and a gray minus for absent words. FPS is the processing rate. With --mirror, only the displayed image flips. JSON coordinates always refer to the unmirrored input. Supply a normal, readable camera feed.

## Collect the live evidence

The included results come from the supplied images and synthetic tests. The course also asks for about ten real snapshots and a continuous 2-4 minute live screen recording. To capture measurements with the printed first puzzle, use a fresh folder and unused filenames.

```bash
python -m ar_wordsearch --source 0 --output live1 --metrics live1/times.csv --record live1/view.mp4
python score_captures.py live1 --truth example_1.png --out live1/accuracy.csv
```

Start the Mac screen recorder with Shift-Command-5, select the app window, and record one continuous take. The optional MP4 writer stores the annotated frames at the source's nominal rate. Its duration may differ from wall time, especially during pauses. A screen recording captures real timing.

1. Hold the clear page steady, show the matching colors and point out the missing word ROBOT.
2. Rotate through several angles, tilt the page and change distance. Press S for each clear test pose. Try uneven lighting and shadows. Take about ten snapshots in total.
3. After the solution appears, cover roughly one quarter with a hand or pen, then uncover it. Check whether the highlights disappear over the hand.
4. Toggle D. Remove the sheet, show acquisition of another sheet, then press Q. Keep captures from different puzzles in separate folders when scoring.
5. The scoring script compares the saved live board and an independent fresh read of each raw image with the selected transcription. An undetected board scores zero. Select --truth example_2.jpg for the second input.

Additional options include --debug, --headless, --limit 120, and --every 30. Run python -m ar_wordsearch --help for the full list. A headless camera session needs a limit or a keyboard interrupt. Use a different output directory from the folder being scanned.

## Use another puzzle

Use uppercase Roman letters, black on white, in a regular rectangular frame. The letters should be centered, separated, and surrounded by a narrow margin. Optional internal rule lines should be thin. Add 5-10 English words to a UTF-8 text file, one per line. Pass it with --words. Empty lines and duplicate words are ignored. Letter case is normalized. The grid and word list printed outside the border do not have to match the supplied examples.

## Reproduce the results

```bash
python -m unittest discover -s tests -v
python evaluate.py --out evaluation --preview
python make_video.py
python -m ar_wordsearch --source examples/motion.mp4 --headless --metrics decoded_run.csv
```

The evaluation creates a separate directory. It uses a known pinhole transform of example 1, horizontal blur kernels, seeded noise, an exposure gradient, the second photo, and known geometry for an opaque patch. It does not need a webcam. Times depend on the machine. The saved tests used Python 3.14.2, NumPy 2.5.4 and OpenCV 5.0.0 on Apple silicon. The reference MP4 is compressed and can differ slightly from the generated in-memory frames.

| Path | Purpose |
|---|---|
| ar_wordsearch/__main__.py | Unified input source, commands, recording and snapshots |
| ar_wordsearch/grid.py | Border scoring, row and column periodicity, homographies and neighbors |
| ar_wordsearch/reader.py | Component extraction, A-Z templates, top three scores and voting |
| ar_wordsearch/alphabet.png | Typeset A-Z reference sheet, seven rows in Arial Bold, Verdana Bold, Tahoma Bold, Times New Roman Bold, Arial, Trebuchet MS Bold and Courier New Bold |
| ar_wordsearch/search.py | Eight-direction paths, exact and conservative fallback search |
| ar_wordsearch/engine.py | State transitions, pose estimation, sharpness and reacquisition |
| ar_wordsearch/render.py | Visibility mask, cached highlighter and video legend |
| examples/truth.json | Hand-transcribed evaluation labels, never read by the solver |
| results/stills.csv | Supplied, synthetic, scale and tilt experiments |
| results/filters.csv | Filter cost, PSNR, threshold and blur comparisons |
| results/confusion.csv, mistakes.csv | True rows, predicted columns, and cell-level errors over seven blur levels |
| results/frames.csv, summary.json | In-memory tracking and corner metrics |
| results/decoded.csv | Separate CLI run on the compressed MP4 |
| AI_LOG.md | AI involvement and decisions, by task |

The reader generates Simplex, Duplex, Complex and Triplex Hershey templates in two stroke widths with OpenCV. The additional static alphabet sheet is an input graphic. No installed system font, external OCR package, online service, classifier or training step is required. JSON positions are zero-based. The 3 x 3 H maps input to board and inverse maps board to input. Top-three scores are similarities, not calibrated probabilities.

## Limits and scope

Start with the board visible. Visibility masking compares each cell to a previously clear view. A narrow pen, glare or soft shadow can escape the threshold or hide an extra cell. If an initial read is poor, improve focus and press R. A few altered letters in an otherwise unchanged sheet can also require a reset. Small print, wide margins, decorated fonts, severe blur, page curl and strong perspective reduce accuracy. One uncertain substitution is allowed at four or more letters and two at eight or more. An uncertain path needs visual verification. See below for the optional tasks included in this edition.

For course submission, add the actual team names and contributions to the report, include the live evidence and retain the AI log. Each member should understand the implementation and be able to explain it individually.

## Optional task and both bonuses

```bash
python -m makeup.compare
python -m ar_wordsearch --lang ar --source bonus/arabic.png --words bonus/arabic.txt
python -m ar_wordsearch --free --source bonus/bent.png --words bonus/bent.txt
python bonus_eval.py
```

For either mode, substitute 0 for the source path to use a webcam. N cycles through exact alternatives per word. The JSON file retains every ordered path. Arabic and free mode can be combined. Basic Arabic letters only, in logical UTF-8 order, with isolated characters on the printed page.

The standalone makeup/core.py implements normalized DLT, RANSAC, inverse warping, NCC, morphology and component labeling in NumPy. It is intentionally separate from the real-time engine. The comparison module uses OpenCV as the baseline. T6 results use sample geometry and deterministic perturbed correspondences.

B1 uses a seven-face reference sheet (Arial, Tahoma, Geeza Pro, Damascus, Arial Bold, Tahoma Bold and Baghdad). The separate contextual atlas rtl.png draws the legend. The synthetic Arabic fixture uses the same Tahoma face as one row of the reference set. Accuracy on unfamiliar fonts or a physical camera may differ. The benchmark reports reading accuracy on two different grids under matched scale and blur settings. Signed dot estimates in JSON come from the last read frame. English and Arabic confusion matrices use actual letters as rows and predictions as columns.

B2 includes trie construction and traversal in its 500-run timing. Recognition and graphics are separate. A bit mask prevents revisiting any cell in one path. Since all solutions are returned, the number of paths on repetitive boards can grow exponentially. The free-path mode is exact only. Examples, path lists and metrics are in bonus and results. Run python bonus_eval.py to generate the full-size solution images. The archived T1-T5 measurements describe the original standard pipeline. Re-run evaluate.py for local timing.
