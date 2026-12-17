# WordLens

[العربية](README_AR.md) · [Desktop guide](desktop/README.md) · [Android guide](android/README.md) · [Printable test grids](fixtures/WordLens-5x5-20x20.pdf)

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

Use a UTF-8 word list with one word per line. Print Arabic letters separately in each cell and enter words in normal reading order. Keep the whole dark outer frame in view.

## How it works

1. Detect a rectangular frame, estimate the row and column counts, and correct the perspective.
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

The current detector targets **framed grids with 8–16 rows and columns**. The test set spans every square size from 5×5 to 20×20, with and without borders. Each pair uses identical letters and target words.

In the recorded [mobile engine test](fixtures/WordLens-Tests/results.csv), the JavaScript engine detected the correct dimensions for 18 of 64 PNGs. All 18 were framed grids within the target range. Across those 18 images it found 87 of 92 Arabic paths and 92 of 92 English paths. These are still-image results. Camera quality, angle and lighting can affect recognition.

To check the search algorithm independently of image recognition, run the following command at the repository root with Node.js 22 or later.

```bash
node fixtures/check-paths.js
```

## Next steps

- Extend size detection to 5–20 rows and columns.
- Detect borderless grids from character positions.
- Reduce Arabic letter errors by improving dot recognition.
- Compare live camera results under changes in lighting and perspective.

## Project records

The [desktop](desktop/AI_LOG.md) and [Android](android/AI_LOG.md) development logs describe AI assistance and validation scope.
