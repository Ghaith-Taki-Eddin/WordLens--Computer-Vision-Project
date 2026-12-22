# Testing and reproduction

## Phase 1 workflow

Use [the test guide](TESTING_GUIDE.md) for setup, switches, dashboard filters and exit codes. See [the benchmark protocol](BENCHMARK_GUIDE.md) for denominators, seeds and severity levels. The original Phase 0 procedures below are retained for independent reproduction on the audited revision. Use the unified runner to evaluate local edits.

1. Before editing, inspect Git status and retain the prior results.json path. Check the original corpus digest and per-engine reference totals against [the measurement record](BASELINE_RESULTS.md).
2. Run `python3 tools/run_tests.py --quick` on small changes. For detection work follow with `python3 tools/run_tests.py --detection --regression --split development`. Check wrong dimensions, accepted negatives and misses in addition to aligned accuracy.
3. Investigate every new failure and unexpected pass in Checks. Verify repeated paths, cell scores, crops, video transitions and stale duration where applicable. Keep the six Phase 0 expectations separate from the three open Phase 1 failures.
4. Freeze design and thresholds before evaluating held-out layouts. Run `python3 tools/run_tests.py --all --compare "$prior"` with prior set to the previous full results.json. Check the number of comparable inputs. Preserve new artifacts and update the change log, bug tracker, results and progress.
5. Collect separate [camera evidence](MANUAL_CAMERA_TESTS.md). A simulated tracker or a packaged smoke check cannot validate physical operation.

## Existing checks in a disposable copy

Run from the repository root on the audited Mac. The commands below use the installed Python packages. For a fresh Python, activate a virtual environment and install `desktop/requirements.txt` first. The archive uses committed HEAD. Copy local changes separately if those become the subject of a later test. The original `bonus_eval.py` and `makeup.compare` write to tracked results when run in place.

```bash
git status -sb
audit=$(mktemp -d /tmp/wordlens-check.XXXXXXXX)
git archive HEAD | tar -xf - -C "$audit"
cd "$audit"
node fixtures/check-paths.js
cd desktop
python3 -m unittest discover -s tests -v
python3 -m makeup.compare
python3 bonus_eval.py
python3 evaluate.py --out evaluation --preview
python3 make_video.py
python3 -m ar_wordsearch --source examples/motion.mp4 --headless --metrics decoded_run.csv
/usr/bin/time -l python3 -m ar_wordsearch --source examples/motion.mp4 --headless
python3 -m ar_wordsearch --source examples/example_1.png --headless --debug --output first
python3 score_captures.py first --truth example_1.png --out first/accuracy.csv
cd ../android
export ANDROID_HOME="$HOME/Library/Android/sdk"
export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
unset KEYSTORE SIGN_PASS
bash build.sh
"$ANDROID_HOME/build-tools/36.1.0/zipalign" -c 4 build/WordLens.apk
npm install --no-audit --no-fund
npm test
cd "$audit"
```

The build creates a fresh local development key inside the temporary copy. Keep that folder private. No deployment is needed. The smoke test needs the packed HTML. When testing JavaScript only, `python3 tools/pack.py build/assets/WordLens.html` inside android produces that input without a signed APK. Generators for bonus sheets and mobile templates replace assets and are outside the test suite.

## Reproduce the 64-image audit

The repository includes a JS transcription checker and historical CSV. There was no image benchmark command for the entire corpus. The following one-off audit commands reproduce counts without changing source. Start at the temporary root after installing the test dependency. JS tolerance is off. Python uses normal orientation and excludes uncertain hits from exact scores.

```bash
cd "$audit/android"
node <<'JS'
const sharp = require('sharp'), fs = require('node:fs');
const assets = './app/src/main/assets/', L = require(assets+'vision.js');
const dir = '../fixtures/WordLens-Tests/';
async function load(path) {
  const {data,info} = await sharp(path).greyscale().raw().toBuffer({resolveWithObject:true});
  return {p:new Uint8Array(data), w:info.width, h:info.height};
}
(async () => {
  for (const lang of ['en','ar']) L.install(lang,await load(assets+lang+'.png'));
  const output = {};
  for (const {id,lang,words} of require(dir+'cases.json')) {
    const im = await load(dir+lang+'/'+id+'.png');
    const r = L.solve(im,{lang,words,free:false,tolerant:false});
    output[id] = [r?.rows || 0,r?.cols || 0,r?.cells.map(v=>v.ch).join('') || '',
                  r?.results.map(v=>v.paths) || []];
  }
  fs.writeFileSync('../js-audit.json',JSON.stringify(output));
})();
JS
cd ../desktop
python3 - <<'PY'
import csv, json
from pathlib import Path
from collections import Counter
import cv2 as cv
from ar_wordsearch.engine import Engine
from ar_wordsearch.search import find

root = Path('../fixtures/WordLens-Tests')
js = json.loads(Path('../js-audit.json').read_text())
old = {r['id']: r for r in csv.DictReader((root/'results.csv').open())}
cases = json.loads((root/'cases.json').read_text())
assert len(cases) == len(js) == len(old) == 64
stats = {(engine,language): Counter() for engine in ('py','js') for language in ('ar','en')}

def exact_paths(result, width):
    if result['status'] != 'exact':
        return []
    return [[int(i*width+j) for i,j in p['cells']] for p in result['paths']]

for case in cases:
    name, lang, words = case['id'], case['lang'], case['words']
    e = Engine(words, lang=lang)
    e.process(cv.imread(str(root/lang/(name+'.png'))), still=True)
    py = (e.grid.rows, e.grid.cols, ''.join(e.board),
          [exact_paths(e.found[w], e.grid.cols) for w in words]) if e.grid else (0,0,'',[])
    n, truth = case['n'], case['truth']
    expected = [a['path'] for a in case['answers']]
    direct = find(truth, words)
    assert [exact_paths(direct[w], n) for w in words] == [[p] for p in expected]
    for engine, (rows, cols, board, paths) in [('py',py), ('js',js[name])]:
        ok = rows == cols == n
        good = sum(x == y for x,y in zip(''.join(truth),board,strict=True)) if ok else 0
        hits = sum(p in pp for p,pp in zip(expected,paths,strict=True)) if ok else 0
        stats[engine,lang].update(detected=bool(rows), right=ok, cells=good,
                                  aligned=n*n*ok, paths=hits, possible=len(words)*ok,
                                  total_words=len(words))
        if engine == 'js':
            keys = ('detected_rows','detected_cols','exact_cells','exact_paths')
            assert [rows,cols,good,hits] == [int(old[name][k]) for k in keys], name
for key, counts in stats.items():
    print(key, counts)
PY
```

The historical assertion applies to the Phase 0 revision. Future improvements should report deltas. Do not treat this CSV as a required prediction.

## Physical checklist

Run from desktop with the matching printed example. Each session must use fresh filenames. Press lowercase s for snapshots, d for debug, r to reset, n for free alternatives, Space to pause and q to finish. Use camera index 1 if appropriate.

```bash
run=$(mktemp -d "$PWD/live.XXXXXXXX")
python3 -m ar_wordsearch --source 0 --words words.txt --output "$run" --metrics "$run/times.csv" --record "$run/view.mp4"
python3 score_captures.py "$run" --truth example_1.png --out "$run/accuracy.csv"
```

1. Print example_1.png flat. Start with the entire dark frame and at least 30 camera pixels per cell. Verify eight exact and ROBOT absent. Record actual resolution, first successful frame and time.
2. Collect around ten saved poses of this board only. Include rotation, tilt, near and far, bright and dim, shadow and slow/fast movement. Inspect corners and overlay position away from the center. Try debug with mirror separately.
3. After lock, cover a quarter, then a thin strip and uncover. Check occlusion, drift, recovery, false reads and unnecessary re-acquisition. Remove the page completely and check overlay removal.
4. Use separate runs for a different board, the same-size replacement and a partial change. Observe stale results before resetting. Repeat for Arabic and free path. The scorer supports only the two supplied English transcriptions.
5. Compare pages 22 and 54 with en_10.txt, then pages 6 and 38 with ar_10.txt. Try small, large and empty scenes. Log any incorrect board or word.
6. Use Shift-Command-5 for a continuous 2–4 minute real screen recording. The MP4 writer uses nominal timing. Test permission denial and recovery, camera switch, torch, freeze, import, export, RTL and lifecycle on a physical Android device.

## Further validation

Phase 1 covers split layouts, seeded transformations, bounded free search, false detections, path and character diagnostics and synthetic video. Future work includes unseen font families, independent photographs, fine-grained detector instrumentation, resolution-normalized corner errors, live capture timestamps, pose jitter and long-session CPU and memory measurements.
