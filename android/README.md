# WordLens · Android edition

WordLens runs a word-search solver locally. The app starts on a solved example so the controls can be explored before granting camera permission. The interface switches between English and Arabic. UI language and the puzzle alphabet are independent.

## Use it

Install the separately supplied WordLens.apk on Android 8.0 or later with an up-to-date Android System WebView. This is a locally signed project build for testing. There is no account, analytics, backend, or Internet permission.

1. Choose **Puzzles** to try any of four built-in puzzles. The two English examples contain eight of nine words. ROBOT is intentionally absent on those two boards.
2. Select the puzzle language above the viewer. Choose **Straight** for eight directions or **Free path** to allow turns through neighboring cells without reusing a cell. In Free path, tap **Next paths** to switch between valid alternatives.
3. Tap **Edit list** to enter words or import a UTF-8 text file. Use 1–30 words of up to 24 letters each. Enter Arabic in logical order using the 28 basic letters without diacritics. The printed grid needs separated letter shapes.
4. Tap **Start camera**, grant camera access and hold the whole grid inside the frame. Use a dark rectangular border, bright even light, and approximately 30 or more pixels per cell. Hold still for three stable reads. The scanner switches to tracking. A photo picker is available beside the camera button in sample mode.
5. The side controls show flow points, restart recognition, toggle a flashlight when supported, and request a different camera. Freeze to inspect a result. A hollow dot means absent. A question mark means an uncertain straight match. Tap a word to isolate it.
6. The top download action opens the Android document picker. Save the raw frame, highlighted image or the paths and cell data as JSON. Screen positions in the inspector start at 1. JSON indices start at 0. For flat cell index i, row is floor(i / cols), column is i modulo cols. H maps the unit square onto image pixels.
7. **Vision lab** freezes the frame. Scroll its horizontal tool strip for the rectified board, match scores, adaptive and Otsu thresholds, component labeling, erosion, dilation, opening, closing, Gaussian, median and bilateral filtering, and motion blur. The PSNR shown here compares a filtered patch with the incoming patch. It does not measure quality against unknown ground truth.

The print folder contains all four sample grids with their word lists. Print each image with its complete black border and keep it flat. If the camera is busy, close other camera apps. Try a still photo if the WebView does not expose a camera.

## What was ported

The original assignment is a separate Python/OpenCV/NumPy submission. This edition is a Java Android host and a local JavaScript vision engine in System WebView. Its algorithms were reimplemented for mobile use. The original Python modules are not executed on the phone. Keep the Python package for the university's language-specific requirements.

| Stage | Implementation |
|---|---|
| T1 | getUserMedia video, local images, preprocessing, timing, freeze and export |
| T2 | Downscaled adaptive border search, component boundaries, quadrilateral extrema, projection harmonics for 8–16 rows and columns, occupancy checks, inverse bilinear warp and exported neighbor lists |
| T3 | Centered component template correlation, shape penalties, top three scores, four orientations, straight matching and optional tentative fallback |
| T4 | SEARCH / LOCK / READ / TRACK / LOST, three-frame soft vote, sharpness gate, pyramidal Lucas-Kanade, robust pose fit, periodic alignment to a reference, change detection |
| T5 | Reprojected translucent strokes, per-cell visibility masks, dynamic pose smoothing, directional arrowheads |
| T6 | Normalized DLT via Jacobi eigensolver, RANSAC, inverse warping, normalized correlation, morphology and flood-fill components in vision.js |
| B1 | Arabic isolated letter templates, family matching and signed dot estimates, RTL labels |
| B2 | Trie plus backtracking, visited cells, alternative paths and projected polylines |

Differences from desktop include a camera/photo workflow instead of desktop folder and file playback, direct canvas drawing, a different corner estimator, and a 450,000-node guard against explosive free-path searches. The mobile app does not import arbitrary video files, record video, or run the desktop OpenCV numerical comparison scripts. A moving or curled page, weak contrast, tiny dots, unusual fonts, motion blur, glare and partial obstruction can degrade recognition. Clear the page and reset if the wrong board persists. The four examples are finite test fixtures, not a general accuracy claim.

## Build from source

This project has a direct Android SDK build, without Gradle or network downloads. The app assets and template banks are included. The optional tools/assets.py script regenerates reference graphics from the earlier desktop project using NumPy and OpenCV, and is not part of the build.

Required tools are JDK 17 or 21, Android SDK platform 35, Build Tools 36.1.0, Python 3, Bash and zip. On macOS with Android Studio the script looks in the usual SDK and JBR locations.

```bash
export ANDROID_HOME="$HOME/Library/Android/sdk"
bash build.sh
```

The build produces build/WordLens.apk and build/assets/WordLens.html. The asset bundle is embedded in the APK. The self-contained HTML can also be opened for sample and photo use in a recent browser. Browser camera access depends on secure context and permission policies.

The script generates a local development signing key in build if none is supplied. No private signing keys are distributed. A newly built APK will not update the provided APK because the signing keys differ. Use your own keystore for subsequent releases. The optional KEYSTORE and SIGN_PASS environment variables select an existing keystore with a matching key password. This archive is not a Play Store release.

## Validation

Node.js 22+ and sharp are used only for tests. Install the test dependency with npm install, then run npm test after the build. The reports directory records the local run.

- check.js verifies four puzzles at each of four rotations. All 600 cells per rotation matched the fixture transcriptions. It also covers blank rejection, search behavior, morphology and outlier rejection.
- motion.js generates 34 frames per board with motion and an opaque patch. After acquisition, all 29 measured frames per board retained tracking. Mean corner deviations ranged from 0.84 to 1.29 pixels relative to the projected reference detection. This is a synthetic tracking check. The logged counts refer to cells flagged as covered, not mask accuracy.
- app-smoke.js runs the JavaScript from the packaged document with simulated DOM, canvas, image and media APIs. It does not render a screen or exercise Android permissions.
- The APK passed zip alignment and v2/v3 signature checks. Installation, the rendered UI, real-camera permission flow, device frame rate, camera switching and flashlight behavior remain unverified on hardware.
