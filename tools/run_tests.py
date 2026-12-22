#!/usr/bin/env python3
"""WordLens local quality runner. No application or fixture writes."""

import argparse
import datetime as dt
import hashlib
import itertools
import json
import os
import platform
import subprocess
import sys
import traceback
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.extend(map(str, [ROOT / "desktop", ROOT / "desktop/tests"]))
RUNS = ROOT / "benchmarks/runs"
BASE = Path(__file__).parent / "bench"
GROUPS = (
    "detection",
    "recognition",
    "search",
    "tracking",
    "robustness",
    "regression",
    "performance",
    "negative",
)


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("all", "quick", "desktop", "android", "report", *GROUPS):
        parser.add_argument("--" + key, action="store_true")
    parser.add_argument("--seed", type=int, default=501)
    parser.add_argument("--size", type=int, help="Generated layouts per language per split")
    parser.add_argument("--split", choices=["development", "validation", "both"])
    parser.add_argument("--levels", nargs="+", type=int, choices=[1, 2, 3])
    parser.add_argument("--fonts", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    parser.add_argument("--compare", help="Timestamped run directory or results.json")
    parser.add_argument("--stress-worker", choices=["desktop", "android"], help=argparse.SUPPRESS)
    a = parser.parse_args()
    if a.seed < 0 or (a.size is not None and a.size < 1) or (a.quick and a.all):
        parser.error("Use a nonnegative seed, positive size and only one of --quick or --all.")
    a.fonts = str(a.fonts.resolve())
    a.size = a.size or (2 if a.quick else 22)
    a.levels = sorted(set(a.levels or ([1] if a.quick else [1, 2, 3])))
    a.split = a.split or ("development" if a.quick else "both")
    a.engines = [e for e in ("desktop", "android") if getattr(a, e)] or ["desktop", "android"]
    a.groups = [k for k in GROUPS if getattr(a, k)]
    a.report_only = a.report and not (a.all or a.quick or a.desktop or a.android or a.groups)
    a.complete = a.all or not a.groups
    if a.complete:
        a.groups = list(GROUPS)
    return a


def command(*args):
    try:
        return subprocess.check_output(args, cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def digest(directory, suffixes):
    h = hashlib.sha256()
    for p in sorted(directory.rglob("*")):
        if p.suffix in suffixes:
            h.update(p.relative_to(directory).as_posix().encode() + p.read_bytes())
    return h.hexdigest()


def worker(name):
    engine = Desktop() if name == "desktop" else Android()
    try:
        expected = {
            p
            for p in itertools.permutations(range(9), 6)
            if all(max(abs(a // 3 - b // 3), abs(a % 3 - b % 3)) == 1 for a, b in zip(p, p[1:]))
        }
        hits, ms = engine.search(["AAA"] * 3, ["AAAAAA"], True)
        actual = hits.get("AAAAAA", [])
        print(
            json.dumps(
                dict(
                    paths=len(actual),
                    ms=ms,
                    valid=len(actual) == len(expected) and set(map(tuple, actual)) == expected,
                )
            )
        )
    finally:
        if name == "android":
            engine.close()


def inputs(a, refs):
    groups = set(a.groups)
    if groups & {"detection", "recognition", "regression", "performance"}:
        for c in refs:
            yield "reference", c, cv.imread(str(DATA / c["lang"] / (c["id"] + ".png")))
    if groups & {"negative", "regression", "detection"}:
        for kind, im in negatives(a.seed):
            yield (
                "negative",
                dict(
                    id=kind,
                    lang="en",
                    words=["CAMERA", "PIXEL", "ROBOT", "EDGE"],
                    split="development",
                    truth=[],
                    rows=0,
                    cols=0,
                    expected={},
                    font="control",
                    transform="clean",
                    border="control",
                ),
                im,
            )
        yield "absent", *absent_case()
    splits = ("development", "validation") if a.split == "both" else (a.split,)
    seen = {}
    for split, lang in itertools.product(splits, ("en", "ar")):
        folder = Path(a.fonts)

        def synthetic():
            if groups & {"detection", "recognition", "performance"}:
                for index in range(a.size):
                    c = layout(a.seed, split, index, lang, folder)
                    yield "generated", c, render(c, folder)
            if "robustness" in groups:
                for c, im in variants(a.seed, split, lang, folder, a.quick, a.levels):
                    yield "robustness", c, im

        for suite, c, im in synthetic():
            key = tuple(c["truth"])
            if seen.setdefault(key, split) != split:
                raise ValueError("A layout crossed the validation boundary")
            yield suite, c, im


def main(a):
    if a.stress_worker:
        return worker(a.stress_worker)
    if a.report_only:
        dirs = sorted(RUNS.glob("*/results.json"))
        if not dirs:
            raise SystemExit("No completed benchmark. Run --quick first.")
        out = dirs[-1].parent
        dashboard(out, json.loads(dirs[-1].read_text()))
        print(out / "index.html")
        return 0
    if a.compare:
        selected = Path(a.compare)
        if not (selected / "results.json" if selected.is_dir() else selected).is_file():
            raise SystemExit("Cannot find comparison results.json at " + a.compare)
    now = dt.datetime.now(dt.timezone.utc)
    out = RUNS / now.strftime("%Y%m%dT%H%M%S.%fZ")
    for folder in ("images", "crops"):
        (out / folder).mkdir(parents=True)
    print("Run", out, flush=True)
    status = command("git", "status", "--porcelain")
    info = dict(
        date=now.isoformat(),
        revision=command("git", "rev-parse", "HEAD"),
        dirty=bool(status) if status is not None else None,
        os=platform.platform(),
        hardware=command("sysctl", "-n", "machdep.cpu.brand_string") or platform.machine(),
        memory_bytes=command("sysctl", "-n", "hw.memsize"),
        cores=os.cpu_count(),
        python=platform.python_version(),
        opencv=cv.__version__,
        numpy=np.__version__,
        pillow=PIL.__version__,
        node=command("node", "-v"),
        config=vars(a),
        dataset=digest(DATA, {".json", ".png", ".csv", ".txt"}),
        generator=digest(BASE, {".py", ".js"}),
        seeds=dict(synthetic=a.seed, regression=501, legacy=[42, 99, 501, 7, 10, 413]),
    )
    info["sharp"] = command("node", "-p", "require('./android/node_modules/sharp').versions.sharp")
    info["source_hashes"] = {
        name: digest(ROOT / name, {".py", ".js", ".html", ".java"})
        for name in ("desktop/ar_wordsearch", "android/app/src/main")
    }
    info["dataset_version"] = "WordLens-Tests + synthetic-v1"
    write_json(out / "metadata.json", info)
    rows, tests, videos, search, engines = [], [], [], {}, []

    def check(engine, key, ok, message="", known=False, status=None):
        state = status or (("XPASS" if ok else "XFAIL") if known else ("PASS" if ok else "FAIL"))
        tests.append(dict(engine=engine, id=key, status=state, detail=message))
        if state in ("FAIL", "XPASS", "UNAVAILABLE"):
            print(state, engine, key, message, flush=True)

    def attempt(name, key, fn):
        try:
            return fn()
        except Exception:
            check(name, key, False, traceback.format_exc())
            return None

    phase0 = json.loads((BASE / "phase0.json").read_text())
    check("shared", "reference-digest", info["dataset"] == phase0["dataset"], info["dataset"])
    refs = list(references())
    check("shared", "ground-truth", len(refs) == 64 and sum(len(c["expected"]) for c in refs) == 656)
    if a.complete:
        unit = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tools", "-p", "test_bench.py", "-v"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        (out / "framework.log").write_text(unit.stdout)
        check(
            "shared",
            "framework",
            unit.returncode == 0 and "Ran 0 tests" not in unit.stdout,
            unit.stdout[-300:],
        )
    for name in a.engines:
        if name == "android" and (
            not info["node"] or int(info["node"][1:].split(".")[0]) < 22 or not info["sharp"]
        ):
            check(
                name,
                "dependencies",
                None,
                "Install Node 22+ and run npm --prefix android install --no-package-lock",
                status="UNAVAILABLE",
            )
            continue
        engine = attempt(name, "setup", Desktop if name == "desktop" else Android)
        if engine:
            engines.append(engine)
        if a.complete:
            print("Existing checks", name, flush=True)
            attempt(name, "legacy", lambda: legacy(name, out, a.quick, check))
        if engine and "search" in a.groups:
            search[name] = attempt(name, "search", lambda: search_suite(engine, refs, check))

    def images():
        for j, (suite, c, im) in enumerate(inputs(a, refs)):
            if j % 40 == 0:
                print("Images", j, suite, flush=True)
            for e in engines:
                r = attempt(
                    e.name, c["id"], lambda: evaluate(out, e, c, im, suite, suite != "reference")
                )
                if not r:
                    continue
                rows.append(r)
                if suite == "negative" and c["id"] != "circles":
                    check(
                        e.name,
                        "reject/" + c["id"],
                        not r["detected_rows"],
                        f"Detected {r['detected_rows']}×{r['detected_cols']}, {r['fp']} exact false paths",
                    )
                if suite == "reference":
                    before = phase0[e.name][c["id"]]
                    after = [r["detected_rows"], r["detected_cols"], r["correct"], r["tp"]]
                    r["phase0"] = before
                    if before[:2] == [c["rows"], c["cols"]] and (
                        not r["aligned"] or after[2] < before[2] or after[3] < before[3] or r["fp"]
                    ):
                        check(e.name, "regressed/" + c["id"], False, f"{before} → {after}")
                    if before[:2] == [0, 0] and after[0] and not r["aligned"]:
                        check(e.name, "wrong-grid/" + c["id"], False, f"{before} → {after}")

    try:
        if engines:
            attempt("shared", "dataset", images)
        for e in engines:
            motion = bool({"tracking", "performance"} & set(a.groups))
            if motion or "regression" in a.groups:
                print("Synthetic video", e.name, flush=True)
                for key in SCENARIOS:
                    if key != "partial-replacement" and (
                        not motion or (a.quick and key not in ("stationary", "removal"))
                    ):
                        continue
                    v = attempt(e.name, key, lambda: run_motion(e, key))
                    if v:
                        videos.append(v)
                        check(
                            e.name,
                            "acquire/" + key,
                            v["acquisition_frame"] is not None,
                            str(v["transitions"]),
                        )
                        if key != "partial-replacement":
                            check(
                                e.name,
                                "final-path/" + key,
                                v["log"][-1]["correct"] and not v["stale_frames"],
                                f"Last paths {v['log'][-1]['shown']}, stale frames {v['stale_frames']}",
                            )
            if "regression" in a.groups:
                attempt(e.name, "regression", lambda: regression(e, rows, videos, check))
            check(e.name, "physical-camera", None, "Hardware session required", status="HARDWARE")
    finally:
        for e in engines:
            if e.name == "android":
                e.close()
    report = dict(
        metadata=info,
        rows=rows,
        tests=tests,
        videos=videos,
        search=search,
        summary=aggregate(rows),
        phase0=phase0,
    )
    attempt("shared", "compare", lambda: comparisons(out, report, a.compare))
    video_summary = out / "summary.json"
    if video_summary.exists():
        (out / "legacy-video.json").write_bytes(video_summary.read_bytes())
        report["legacy_video"] = json.loads(video_summary.read_text())
    write_json(out / "results.json", report)
    write_json(out / "summary.json", report["summary"])
    write_csv(out / "checks.csv", tests)
    write_csv(
        out / "cases.csv",
        [{k: v for k, v in r.items() if k not in ("centers", "scores", "errors", "dots")} for r in rows],
    )
    write_csv(
        out / "errors.csv",
        [dict(engine=r["engine"], id=r["id"], **err) for r in rows for err in r["errors"]],
    )
    write_csv(
        out / "tracking.csv",
        [dict(engine=v["engine"], id=v["id"], **item) for v in videos for item in v["log"]],
    )
    write_csv(
        out / "search.csv", [dict(engine=k, **item) for k, v in search.items() if v for item in v["log"]]
    )
    write_csv(
        out / "recognition.csv",
        [
            dict(group=k, axis=axis, **g)
            for k, s in report["summary"].items()
            for axis, g in s["breakdown"].items()
        ],
    )
    write_csv(
        out / "confusion.csv",
        [
            dict(group=k, expected=letter, predicted=pred, count=n)
            for k, s in report["summary"].items()
            for letter, counts in s["confusion"].items()
            for pred, n in counts.items()
        ],
    )
    dashboard(out, report)
    for name in a.engines:
        ref = [r for r in rows if r["engine"] == name and r["suite"] == "reference"]
        if ref:
            print(
                name,
                "reference",
                sum(r["aligned"] for r in ref),
                "/",
                len(ref),
                "dimensions,",
                sum(r["correct"] for r in ref),
                "correct cells,",
                sum(r["tp"] for r in ref),
                "exact paths",
            )
    print(Counter(t["status"] for t in tests), out / "index.html")
    return int(any(t["status"] in ("FAIL", "UNAVAILABLE") for t in tests))


if __name__ == "__main__":
    args = parse()
    try:
        import cv2 as cv
        import numpy as np
        import PIL
        from bench.checks import absent_case, legacy, regression, search_suite
        from bench.data import DATA, layout, negatives, references, render, variants
        from bench.engines import Android, Desktop
        from bench.motion import SCENARIOS, run_motion
        from bench.report import comparisons, dashboard
        from bench.scoring import aggregate, evaluate, write_csv, write_json
    except ImportError as exc:
        sys.exit(
            f"Missing test dependency: {exc}. Run python3 -m pip install -r desktop/requirements.txt Pillow"
        )
    sys.exit(main(args))
