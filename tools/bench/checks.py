"""Assertions for search, historical defects and the unchanged project suites."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from ar_wordsearch.engine import Engine
from ar_wordsearch.search import load_words
from evaluate import scene

from .data import oracle
from .engines import ROOT
from .motion import probe
from .scoring import metrics, score_paths, timing

ABSENT = "CAT DOG TREE HOUSE MOON ROBOT EGG SUN SEA".split()


def absent_case():
    im, board, _ = probe()
    if oracle(board, ABSENT):
        raise ValueError("Negative probe unexpectedly contains a target")
    return dict(
        id="absent",
        lang="en",
        truth=board,
        rows=10,
        cols=10,
        expected={},
        words=ABSENT,
        split="development",
        font="Duplex",
        border="outer",
        transform="clean",
        corners=[[63, 63], [577, 63], [577, 577], [63, 577]],
    ), im


def regression(engine, rows, videos, check):
    name = engine.name
    by = {r["id"]: r for r in rows if r["engine"] == name}
    v = next(r for r in videos if r["engine"] == name and r["id"] == "partial-replacement")
    if v["acquisition_frame"] is None or v["acquisition_frame"] >= 7:
        check(name, "BUG-01", False, "Could not acquire original word")
    else:
        check(name, "BUG-01", not v["stale_frames"], f"{v['stale_frames']}/60 stale frames", known=True)
    a = by["absent"]
    if not a["aligned"]:
        check(name, "BUG-02", False, "Could not evaluate orientation")
    else:
        good = a.get("orientation_shift") == 0 and not (a["exact"] or a["uncertain"])
        check(
            name,
            "BUG-02",
            good,
            f"Turn {a.get('orientation_shift')}, tentative {a['uncertain']}",
            known=good
            or (a.get("orientation_shift") == 1 and "MOON" in a["uncertain"] and not a["exact"]),
        )
    for key in ("en_05_grid", "ar_18_grid", "en_20_grid", "en_10_plain", "ar_10_plain"):
        r = by[key]
        check(
            name,
            "BUG-03/" + key,
            r["aligned"],
            f"Detected {r['detected_rows']}×{r['detected_cols']}",
            known=True,
        )
    if name == "desktop":
        for key in ("ar_10_grid", "ar_15_grid"):
            r = by[key]
            errors = [e for e in r["errors"] if e["zone"] != "interior"]
            check(
                name,
                "BUG-04/" + key,
                r["aligned"] and not errors,
                f"{len(errors)} perimeter errors",
                known=r["aligned"],
            )
        im, _ = scene(side=380, tx=-200)
        e = Engine("CAMERA PIXEL KERNEL FILTER CORNER VISION MATRIX EDGE ROBOT".split(), mirror=True)
        view = e.process(im, still=True, debug=True)
        if not e.grid:
            check(name, "BUG-05", False, "Missing grid")
        else:
            x, y = map(int, e.grid.cells()[55]["xy"])
            u = im.shape[1] - 1 - x
            marker = (255, 122, 0)
            mirrored = np.array_equal(view[y, u], marker)
            raw = np.array_equal(view[y, x], marker)
            check(
                name,
                "BUG-05",
                mirrored and not raw,
                f"x={x} marker={raw}, mirror x={u} marker={mirrored}",
                known=bool(raw or mirrored),
            )
    else:
        for bug in ("BUG-04/border", "BUG-05"):
            check(name, bug, None, "Desktop-specific", status="SKIP")
    ar = [r for r in by.values() if r["suite"] == "reference" and r["lang"] == "ar" and r["aligned"]]
    mistakes = sum(e["expected"] == "ش" and e["predicted"] == "ض" for r in ar for e in r["errors"])
    check(
        name,
        "BUG-04/dots",
        not mistakes and len(ar) >= 9,
        f"{mistakes} substitutions of ش with ض",
        known=len(ar) >= 9,
    )
    r = by["circles"]
    check(
        name,
        "BUG-06",
        not r["detected_rows"],
        f"Detected {r['detected_rows']}×{r['detected_cols']}",
        known=True,
    )


def stress(engine):
    # Bound input and time in a separate process, including any result explosion.
    command = [sys.executable, str(ROOT / "tools/run_tests.py"), "--stress-worker", engine.name]
    job = subprocess.run(command, timeout=12, capture_output=True, text=True, check=True)
    return json.loads(job.stdout)


def search_suite(engine, cases, check):
    log = []

    def test(key, board, words, expected, free=False):
        actual, ms = engine.search(board, words, free)
        score = score_paths(expected, actual)
        log.append(dict(id=key, ms=ms, expected=expected, actual=actual, **score))
        check(engine.name, "search/" + key, not (score["fp"] or score["fn"]), str(score))

    for c in cases:
        test(c["id"], c["truth"], c["words"], c["expected"])
    refs = sum(r["tp"] for r in log)
    for key, board, words in [
        ("overlap", ["ABABA", "BCDEF", "ABCDE"], ["ABA", "ABC", "EDC", "BA", "ZZZ"]),
        ("reversed", ["EDCBA"], ["ABCDE", "EDCBA"]),
        ("long", ["ABCDEFGHIJKLMNOPQRST"], ["ABCDEFGHIJKLMNOPQRST", "ABCDEFGHIJKLMNOPQRSTU"]),
        ("duplicate", ["ABC"], ["ABC", "ABC"]),
        ("empty", ["ABC"], []),
        ("invalid-path", ["ABX", "XXC"], ["ABC", "AXA"]),
    ]:
        test(key, board, words, oracle(board, words))
    test(
        "turns",
        ["AB", "XC"],
        ["AB", "ABC", "ACB", "ABCA", "ABX"],
        {"AB": [[0, 1]], "ABC": [[0, 1, 3]], "ACB": [[0, 3, 1]], "ABX": [[0, 1, 2]]},
        True,
    )
    test("jump", ["AXB"], ["AB", "AXA"], {}, True)
    # A two by two king graph is complete. All permutations are valid.
    from itertools import permutations

    test(
        "multiple",
        ["AA", "AA"],
        ["AAA", "AAAAA"],
        {"AAA": [list(p) for p in permutations(range(4), 3)]},
        True,
    )
    if engine.name == "desktop":
        with tempfile.TemporaryDirectory() as d:
            for label, content in [("invalid-list", "ON3"), ("blank-list", "  \n")]:
                path = Path(d) / "list.txt"
                path.write_text(content)
                try:
                    load_words(path)
                except ValueError:
                    check(engine.name, label, True, "Rejected")
                else:
                    check(engine.name, label, False, "Accepted")
    else:
        # The JS kernel accepts already parsed words. UI checks run in the smoke harness.
        test("invalid-symbol", ["ABC"], ["A3C"], {})
    result = stress(engine)
    check(engine.name, "bounded-stress", result["valid"], str(result))
    return dict(
        log=log,
        reference_hits=refs,
        stress=result,
        times=timing(r["ms"] for r in log),
        **metrics(*(sum(r[k] for r in log) for k in ("tp", "fp", "fn"))),
    )


def legacy(name, out, quick, check):
    """Use a scratch copy of current sources for scripts with fixed output paths."""
    with tempfile.TemporaryDirectory() as tmp:
        base = ROOT / name
        work = Path(tmp) / name
        work.mkdir()

        def execute(key, args, cwd=work, env=None):
            result = subprocess.run(
                args,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=240,
                text=True,
                env=env,
                check=False,
            )
            (out / (key + ".log")).write_text(result.stdout)
            check(name, key, result.returncode == 0, result.stdout[-350:])
            return result.returncode == 0

        if name == "desktop":
            execute(
                "unittest", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], base
            )
            if quick:
                return
            for sub in ("ar_wordsearch", "makeup", "examples", "bonus"):
                shutil.copytree(
                    base / sub, work / sub, ignore=shutil.ignore_patterns("*.mp4", "__pycache__")
                )
            for file in [*base.glob("*.py"), base / "words.txt"]:
                shutil.copy(file, work)
            (work / "results").mkdir()
            for script in ("makeup.compare", "bonus_eval", "evaluate", "make_video"):
                execute(script, [sys.executable, "-m", script])
            execute(
                "video-cli",
                [
                    sys.executable,
                    "-m",
                    "ar_wordsearch",
                    "--headless",
                    "--source",
                    "examples/motion.mp4",
                    "--metrics",
                    "decoded.csv",
                ],
            )
            execute(
                "snapshot",
                [
                    sys.executable,
                    "-m",
                    "ar_wordsearch",
                    "--headless",
                    "--debug",
                    "--source",
                    "examples/example_1.png",
                    "--output",
                    "first",
                ],
            )
            execute(
                "score-captures",
                [sys.executable, "score_captures.py", "first", "--out", "first/accuracy.csv"],
            )
            for rel in (
                "evaluation/summary.json",
                "evaluation/frames.csv",
                "evaluation/stills.csv",
                "results/bonus.json",
                "results/t6.json",
                "decoded.csv",
            ):
                if (work / rel).exists():
                    shutil.copy(work / rel, out)
        else:
            execute("fixture-paths", ["node", "fixtures/check-paths.js"], ROOT)
            if quick:
                return
            for sub in ("app", "tools", "tests"):
                shutil.copytree(base / sub, work / sub)
            os.symlink(base / "node_modules", work / "node_modules")
            execute("bundle", [sys.executable, "tools/pack.py", "build/assets/WordLens.html"])
            for script in ("check", "motion", "app-smoke"):
                execute(script, ["node", "tests/" + script + ".js"])
            # Exercise the actual packaged editor with the existing in-memory DOM.
            smoke = (work / "tests/app-smoke.js").read_text()
            prefix = smoke.split("(async()=>{")[0]
            (work / "tests/editor.js").write_text(
                prefix
                + """
(async()=>{
  for(let i=0;i<60&&!call('res');i++)await new Promise(r=>setTimeout(r,60));
  assert(call('res'));
  els.input=new Element();
  els.edit.onclick();
  for(const bad of ['', 'ON3', 'A'.repeat(25)]){
    els.input.value=bad;
    els.sheetBody.children.at(-1).onclick();
    assert.equal(els.toast.textContent,call("tr('invalid')"));
    assert.equal(els.veil.hidden,false);
  }
  call('clearTimeout(timer)');
  console.log('Invalid lists rejected');
})().catch(err=>{console.error(err);process.exitCode=1});
"""
            )
            execute("editor", ["node", "tests/editor.js"])
            sdk = Path(os.environ.get("ANDROID_HOME", Path.home() / "Library/Android/sdk"))
            align = sdk / "build-tools" / os.environ.get("BUILD_TOOLS", "36.1.0") / "zipalign"
            if not align.exists() or not (sdk / "platforms/android-35/android.jar").exists():
                check(
                    name,
                    "apk",
                    None,
                    "Android SDK platform 35 or Build Tools missing",
                    status="UNAVAILABLE",
                )
            else:
                shutil.copy(base / "build.sh", work)
                env = os.environ.copy()
                for key in ("KEYSTORE", "SIGN_PASS"):
                    env.pop(key, None)
                if execute("apk", ["bash", "build.sh"], env=env):
                    execute("alignment", [str(align), "-c", "4", "build/WordLens.apk"])
