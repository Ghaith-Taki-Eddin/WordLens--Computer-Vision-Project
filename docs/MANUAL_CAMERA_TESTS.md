# Physical camera validation

Status on 2026-12-22 — pending on Mac and Android. The automated ledger marks both HARDWARE. Keep real captures local, separate from the benchmark generator and free of private surroundings. Record the date, revision and local edits, camera model, OS, actual resolution, lighting, distance, printed page, word list and search mode.

## Desktop on macOS

Print `desktop/examples/example_1.png` on flat paper. From the repository root with the desktop dependencies active, use a fresh session directory.

```bash
cd desktop
run=$(mktemp -d "$PWD/live.XXXXXXXX")
python3 -m ar_wordsearch --source 0 --words words.txt --output "$run" --metrics "$run/times.csv" --record "$run/view.mp4"
python3 score_captures.py "$run" --truth example_1.png --out "$run/accuracy.csv"
```

Allow camera access to the terminal when requested. Select source 1 if needed. Keep the whole dark border visible and start above 30 camera pixels per cell. Use lower-case s to save raw and annotated images with JSON, d for diagnostics, r for reset, n for free-path alternatives, Space to pause and q to finish. Use Shift-Command-5 for a continuous 2–4 minute live screen recording. The MP4 writer uses nominal timing. Measure elapsed latency independently of processing FPS.

1. Acquire the first page. Check for eight exact paths and absent ROBOT. Time the first correct overlay and record the first TRACK frame separately.
2. Save about ten poses of this page only. Include a centered reference, clockwise and counterclockwise rotation, tilt, near and far, bright and dim, a shadow and an off-center pose. Log failures too. Compare independently_correct with live_correct and inspect state_at_capture. The scorer supports only example_1.png and example_2.jpg. Use a fresh directory and matching truth for the second page.
3. In a separate run, move slowly and then rapidly. After stopping, confirm the expected word actually reappears. Approach and retreat. Cover a quarter with a hand, cover a narrow band, then hide the whole grid and remove it. Count frames to clear and recover. Note any visible stale word, jitter, covered path or unnecessary reread.
4. Switch to another board of the same size, then change a row containing a highlighted word while holding the border steady. Observe for at least 2.5 seconds before resetting. Repeat using a different size. Record any old coordinates still displayed. Reset before the next independent trial.
5. Check mirrored diagnostics away from the image center. Compare visible markers to the reflected page and retain raw coordinates in JSON. Test blank paper, text, an empty table, a number table and circles. Count false grids, exact paths and tentative paths separately.

Run each additional trial from desktop with its matching page. Pages 22 and 54 in `fixtures/WordLens-5x5-20x20.pdf` are the English pair. Pages 6 and 38 are the Arabic pair. Also try small and large grids. Check Arabic letters and free paths against their labels manually. Keep these out of the English capture scorer.

```bash
python3 -m ar_wordsearch --source 0 --words words.txt --mirror --debug
python3 -m ar_wordsearch --source 0 --words ../fixtures/WordLens-Tests/en/en_10.txt
python3 -m ar_wordsearch --source 0 --lang ar --words ../fixtures/WordLens-Tests/ar/ar_10.txt
python3 -m ar_wordsearch --source 0 --lang ar --words bonus/arabic.txt
python3 -m ar_wordsearch --source 0 --free --words bonus/bent.txt
```

## Physical Android device

Use the installed test build and record the device, WebView version, resolution and active lens. The automated test build is temporary and is never deployed by the suite.

- Exercise denied permission and recovery, camera start, lens switch, torch if available, rotation, backgrounding and resume.
- Repeat the desktop page, speed, cover and replacement trials. Check for duplicate camera frames across callbacks, correct overlay position, time to the first correct path, recovery and stale duration.
- Test freeze, image and list import, Arabic RTL presentation, straight and free paths, inspector and export. Verify exported content locally. Record actual display behavior and device heat or throttling over several minutes.

## Trial record

| Device / page / mode | Condition | First TRACK / correct path (ms) | Correct cells / total | Exact / tentative / false paths | Stale / recovery (frames and ms) | Overlay error / drift (px) | Evidence / notes |
|---|---|---|---|---|---|---|---|

Use recording timestamps and a manually marked reference for geometric errors. Mark missing values unavailable. Report failures, skipped features, processing median and p95, delivered FPS and session duration separately for each device.
