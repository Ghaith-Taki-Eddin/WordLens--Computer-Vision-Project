# Running the WordLens tests

Run commands in the repository root. The evaluator reads current working files, including uncommitted changes. It never writes application sources, archived results or fixtures. It uses Python 3.11–3.14 with OpenCV, NumPy and Pillow. Android engine tests need Node 22+ and the local sharp package. Full Android testing additionally uses the Android SDK, Bash, zip, and the JBR included with Android Studio or a compatible JDK.

## Initial setup on macOS

The audited machine already has the required Python packages. For a fresh installation use the following commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r desktop/requirements.txt Pillow
npm --prefix android install --no-package-lock --no-audit --no-fund
export ANDROID_HOME="$HOME/Library/Android/sdk"
export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
```

Dependency installation may require a network connection. Processing and reporting run locally. The SDK build uses platform 35 and Build Tools 36.1.0. It runs in a temporary directory, ignores personal signing variables and discards the development key and APK afterward. No phone connection is needed.

## Commands

```bash
python3 tools/run_tests.py --quick
python3 tools/run_tests.py --all
python3 tools/run_tests.py --desktop --quick
python3 tools/run_tests.py --android --regression
python3 tools/run_tests.py --detection --recognition --split development
python3 tools/run_tests.py --negative
python3 tools/run_tests.py --search
python3 tools/run_tests.py --tracking
python3 tools/run_tests.py --performance --split development
python3 tools/run_tests.py --robustness --levels 1 2 --seed 501 --split development
python3 tools/run_tests.py --all --size 22 --split both
python3 tools/run_tests.py --report
open "$(ls -dt benchmarks/runs/*/index.html | head -1)"
```

- No suite flag selects the complete suite. Combine engine selectors or omit both to evaluate both. Group selectors form a union. Image groups share one pass through the full still pipeline to preserve orientation and exact-path behavior.
- Quick includes all reference images and direct paths, two generated sizes per language, development stress controls, level 1 single transforms, two combinations, negative controls, three tracking scenarios, historical regressions, evaluator tests, original Python unit tests and the JS transcription script. It omits the long legacy runs, packaging and other motion scenarios.
- Full includes both splits, 22 layouts per language per split, three severity levels, additional angles, 13 video scenarios, the old numerical, bonus, synthetic video, CLI and snapshot checks, all three original Node tests, the invalid-list editor probe and the isolated APK build. No display or camera is used.
- Detection includes negatives. Recognition includes the reference and generated boards. Performance includes measured still and tracking workloads. Regression includes the full reference corpus, negative controls, partial replacement and dedicated defect probes. Search uses only transcriptions and independent path labels. Use `--split development` when iterating. Validation is reserved for formal evaluation. The split selector affects synthetic layouts and variants only.
- Each execution creates a new UTC directory. Standalone `--report` rebuilds only the latest local HTML using existing results. The separate `--compare` option takes an existing run directory or results.json when benchmarking. Select a comparable run with matching inputs. See [benchmark guide](BENCHMARK_GUIDE.md).
- `--size` controls clean layout count per language and split. The first 16 cover 5 through 20, followed by six rectangles. Larger counts generate new boards. `--fonts` accepts a folder of local Arial, Tahoma or DejaVuSans TTFs. The default macOS supplemental fonts also include Verdana for English. Keep the same font files for comparisons.
- Check just the evaluator with `python3 -m unittest discover -s tools -v`. The tests verify reference totals, isolation, seed repeatability, split integrity, invalid labels, path multiplicity, empty metrics, geometry and cell zones.

## Reading the result

Exit 1 signals a new failure, missing dependency or setup error. An expected failure alone leaves the exit code at zero. The dashboard and machine-readable data are still produced after failed assertions. Invalid arguments or missing core Python libraries stop before benchmarking. Read the console diagnostic first.

| Ledger status | Meaning |
|---|---|
| PASS | A specific assertion or subprocess succeeded |
| XFAIL | A documented Phase 0 defect was reproduced |
| FAIL | Unexpected behavior or a test infrastructure error |
| XPASS | An expected defect no longer reproduces. Review the expectation before retiring it. |
| SKIP | A probe is inapplicable to this engine |
| HARDWARE | Requires physical testing and has no automatic result |
| UNAVAILABLE | A required engine or build dependency is missing |

The ledger includes subprocess groups as individual checks. The original 25 Python tests are one ledger entry with details in unittest.log. A benchmark image marked **miss** keeps its measurements. Severe blur and intentional obstruction can make letters unreadable, so these observations do not impose perfect OCR as a gate. The ledger separately checks reference degradation, incorrect acceptance of negative images, final video paths, search correctness and the six historical bugs.

## Dashboard

Open index.html in the run folder. All JavaScript, styles and data are embedded. Keep images, crops and exports alongside the HTML. If local file loading is restricted, run `python3 -m http.server 8792 --bind 127.0.0.1 --directory "$(dirname "$(ls -dt benchmarks/runs/*/index.html | head -1)")"` and visit `http://127.0.0.1:8792/`. Stop with Control-C.

1. **Overview** starts on reference images if available. The top ledger counts describe the entire run. Cards pool the filtered engine-image evaluations. Choose a single engine to avoid double counting inputs. Compare before and after counts and inspect the dimension heatmap.
2. **Cases** uses the same filters. Select Result → miss and an error category. Open a card for the input, expected and recognized boards, highlighted mistakes, exact and tentative paths, crop sheets and scores. Select Dataset → All to include synthetic cases.
3. **Confusion matrices** show true symbols by row, predictions by column and per-letter accuracy. Numbers can be compared after filtering by font, size or transform.
4. **Tracking** shows all synthetic scenarios, errors, reads, solve counts, state transitions and recovery. **Checks** shows standalone search and the global assertion ledger. Image filters are hidden on these tabs.
5. The header downloads the complete JSON and image CSV, or the check ledger for non-image runs. Other exports live in the run folder. No external CDN, application server or upload is used.
