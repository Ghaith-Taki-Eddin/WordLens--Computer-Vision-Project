# WordLens

[Academic project report](docs/PROJECT_REPORT.md) · [العربية](README_AR.md) · [Desktop guide](desktop/README.md) · [Android guide](android/README.md) · [Printable test grids](fixtures/WordLens-5x5-20x20.pdf)

WordLens finds English and Arabic words in printed puzzles and highlights them on the original image. It runs locally on desktop and Android. Give it a puzzle and a word list, then try a still image or a live camera feed.

| Arabic · 10 of 10 words | English · 8 of 9 words |
| --- | --- |
| ![Arabic grid with highlighted words](docs/arabic-demo.png) | ![English puzzle photographed at an angle](docs/english-demo.png) |

These images come from the desktop solver. The English example deliberately includes one absent word, **ROBOT**, to check for false positives.

## Run a sample

From the repository root on macOS or Linux, use Python 3.11–3.14 and a virtual environment.

```bash
cd desktop
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ar_wordsearch --source examples/example_2.jpg --words words.txt
```

Press **Q** to exit. For Arabic, a camera feed, or the test suite, run one of these commands from the same directory.

```bash
python -m ar_wordsearch --lang ar --source bonus/arabic.png --words bonus/arabic.txt
python -m ar_wordsearch --source 0 --words words.txt
python -m unittest discover -s tests -v
```

Use a UTF-8 word list with one word per line. Print Arabic letters separately in each cell and enter words in normal reading order. Keep the complete board in view, including its outer frame if present.

## How it works

1. Detect a framed grid or infer a frameless glyph lattice, estimate independent row and column counts, and correct the perspective.
2. Compare isolated characters against local letter templates and score four rotations.
3. Search in eight straight directions or allow turns between neighboring cells without reusing a cell.
4. Map the word paths back onto the image. For video, track the board between frames.

## Repository

| Directory | Contents |
| --- | --- |
| [desktop](desktop/) | Python, OpenCV and NumPy solver, camera CLI, examples and tests |
| [android](android/) | Java host, WebView interface and a separate JavaScript vision engine |
| [fixtures](fixtures/) | 64 test images, word lists, reference paths, recognition results and an A4 PDF |

The [Android build guide](android/README.md#build-from-source) describes the JDK, Android SDK and local signing setup. The mobile app runs its own vision code on the device.

## What the tests cover

The current desktop and Android engines target **framed and frameless grids with 5–20 rows and columns**, including rectangular layouts. The reference corpus contains 64 images (32 distinct paired layouts). Recorded desktop Phase 2B and Android v1.1.0 results are:

| Reference measure | Desktop | Android |
| --- | ---: | ---: |
| Correct dimensions | 64/64 | 64/64 |
| Correct cells | 11,208/11,360 | 11,213/11,360 |
| Exact paths | 645/656 | 631/656 |

See the [academic report](docs/PROJECT_REPORT.md), [desktop evaluation](docs/PHASE_2B_REPORT.md) and [Android evaluation](docs/ANDROID_V1_1_REPORT.md) for the protocol, known failures and hardware-validation limits. These are controlled still-image results, not physical-camera accuracy. The [original mobile baseline](fixtures/WordLens-Tests/results.csv) is retained for comparison.

To check the search algorithm independently of image recognition, run the following command at the repository root with Node.js 22 or later.

```bash
node fixtures/check-paths.js
```

## Next steps

- Improve rejection of non-letter grids and ambiguous orientations.
- Reduce stale-path recovery and fast-motion tracking failures.
- Reduce Arabic letter errors by improving dot recognition.
- Compare live camera results under changes in lighting and perspective.

## Project records

The [desktop](desktop/AI_LOG.md) and [Android](android/AI_LOG.md) development logs describe AI assistance and validation scope.
