"""Independent development probes for lattice geometry, controls and full printed pages."""

import argparse
import json
import shutil
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desktop"))
from ar_wordsearch.engine import Engine
from ar_wordsearch.grid import detect
from bench.data import DATA, DIMS, layout, negatives, references, render
from bench.engines import Desktop
from bench.scoring import score_paths
from check_framed import center_errors, geometry, views


def scenes(case, image):
    """Render a simulated page without adding any outline around the puzzle."""
    gray = image[:, :, 0]
    h, w = gray.shape
    yield "unequal-pitch", cv.resize(gray, None, fx=1.30, fy=0.91)
    yield "wide", cv.copyMakeBorder(gray, 200, 200, 280, 280, cv.BORDER_CONSTANT, value=255)
    yield "asymmetric", cv.copyMakeBorder(gray, 21, 166, 35, 361, cv.BORDER_CONSTANT, value=255)
    page = cv.copyMakeBorder(gray, 138, 190, 75, 278, cv.BORDER_CONSTANT, value=250)
    for txt, at, size in [
        ("Find the hidden words", (56, 80), 1.2),
        ("WORD LIST", (w + 94, 200), 0.65),
        ("LENS   GRID   CODE", (75, h + 206), 0.8),
        ("Scan each row", (w + 94, 246), 0.58),
        ("and column.", (w + 94, 275), 0.58),
    ]:
        cv.putText(page, txt, at, 0, size, 35, 2, cv.LINE_AA)
    yield "title-list-side", page
    ph, pw = page.shape
    corners = np.float32([[0, 0], [pw - 1, 0], [pw - 1, ph - 1], [0, ph - 1]])
    dst = np.float32([[140, 30], [pw + 55, 135], [pw + 130, ph + 145], [46, ph + 45]])
    rng = np.random.default_rng(92)
    y, x = np.indices((ph + 190, pw + 200), dtype=np.float32)
    desk = np.uint8(
        np.clip(124 + 10 * np.sin(0.07 * y + 0.008 * x) + rng.normal(0, 3, y.shape), 0, 255)
    )
    cv.warpPerspective(
        page,
        cv.getPerspectiveTransform(corners, dst),
        (desk.shape[1], desk.shape[0]),
        dst=desk,
        borderMode=cv.BORDER_TRANSPARENT,
    )
    desk = np.uint8(desk * (0.60 + 0.40 * x / desk.shape[1]))
    yield "desk-tilt-gradient", desk
    yield "desk-far", cv.resize(desk, None, fx=0.58, fy=0.58, interpolation=cv.INTER_AREA)
    yield "page-rotated", dict(views(page))["rotate"]


def controls(fonts):
    for name, bgr in negatives(501):
        yield name, bgr[:, :, 0]
    rng = np.random.default_rng(2026)
    for name in (
        "arabic-prose",
        "random-letters",
        "word-list",
        "title-list",
        "mixed-text",
        "plain-digits",
        "plain-circles",
    ):
        im = np.full((640, 640), 255, np.uint8)
        if name == "arabic-prose":
            canvas = Image.fromarray(im)
            font = ImageFont.truetype(str(fonts / "Arial.ttf"), 23)
            draw = ImageDraw.Draw(canvas)
            for i in range(12):
                draw.text(
                    (40, 46 + 41 * i),
                    "هذه فقرة عربية عادية لا تحتوي على شبكة من الحروف",
                    font=font,
                    fill=0,
                )
            im = np.array(canvas)
        elif name == "random-letters":
            for j in range(130):
                cv.putText(
                    im, chr(65 + j % 26), tuple(rng.integers(10, 610, size=2)), 0, 0.75, 0, 2
                )
        elif name.startswith("plain-"):
            for r, c in np.ndindex(10, 10):
                x, y = 64 + 56 * c, 64 + 56 * r
                if name == "plain-digits":
                    cv.putText(im, str(rng.integers(10)), (x - 10, y + 10), 0, 1, 0, 2)
                else:
                    cv.circle(im, (x, y), 10, 0, -1)
        else:
            if name != "word-list":
                cv.putText(im, "WORD SEARCH", (30, 70), 0, 1.3, 0, 2)
            for j, s in enumerate(
                ("ALPHA", "BETA", "ROBOT", "VISION", "OPTICS", "GAMMA", "LINE", "PIXELS")
            ):
                cv.putText(im, s, (56, 125 + 53 * j), 0, 0.76, 0, 2)
            if name == "mixed-text":
                for i in range(6):
                    cv.putText(im, "Letters and numbers", (300, 225 + i * 30), 0, 0.67, 0, 1)
        yield name, im


def pdf_pages():
    exe = (
        shutil.which("pdftoppm")
        or Path.home()
        / ".cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/bin/pdftoppm"
    )
    if not Path(exe).exists():
        raise RuntimeError("Install Poppler pdftoppm to run --pdf")
    pdf = ROOT / "fixtures/WordLens-5x5-20x20.pdf"
    pages = {c["id"]: c["page"] for c in json.loads((DATA / "cases.json").read_text())}
    for c in references():
        n = pages[c["id"]]
        pixels = subprocess.check_output(
            [
                str(exe),
                "-scale-to",
                "1400",
                "-gray",
                "-f",
                str(n),
                "-l",
                str(n),
                "-singlefile",
                str(pdf),
            ]
        )
        gray = cv.imdecode(np.frombuffer(pixels, dtype=np.uint8), 0)
        yield c, n, gray


def profile_references(out):
    """Time the detector without recognition. Count proposals in a separate pass."""
    from unittest.mock import patch

    from ar_wordsearch import borderless

    results = []
    fit = borderless.fit
    for case in references():
        im = cv.imread(str(DATA / case["lang"] / (case["id"] + ".png")))
        gray = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
        events = Counter()
        detect(gray, trace=lambda event, **kwargs: events.update([event]))
        fallback = []

        def timed(*args, **kwargs):
            start = perf_counter()
            result = fit(*args, **kwargs)
            fallback.append((perf_counter() - start) * 1000)
            return result

        times = []
        with patch.object(borderless, "fit", timed):
            for _ in range(3):
                start = perf_counter()
                detect(gray)
                times.append((perf_counter() - start) * 1000)
        results.append(
            dict(
                id=case["id"],
                border=case["border"],
                ms=times,
                alternative_ms=fallback,
                inspected=events["patch"],
                groups=events["plain_candidate"],
            )
        )
    (out / "profile.json").write_text(json.dumps(results, indent=2))
    for border in ("none", "ruled"):
        group = [t for t in results if t["border"] == border]
        elapsed = np.array([np.median(t["ms"]) for t in group])
        lattice = np.array([np.median(t["alternative_ms"] or [0]) for t in group])
        print(
            border,
            "total / fallback / first route (ms, median p95 max)",
            np.percentile([elapsed, lattice, elapsed - lattice], [50, 95, 100], axis=1).T,
            "quad / lattice evaluations",
            sum(t["inspected"] for t in group),
            sum(t["groups"] for t in group),
        )


def sweep_pairs():
    """Render a fresh printed board and omit its frame before running detection."""
    sys.path.insert(0, str(ROOT / "desktop/tests"))
    from test_project import printed

    for i, j in np.ndindex(16, 16):
        dims = (i + 5, j + 5)
        gray = printed(*dims)[0][:, :, 0].copy()
        gray[:65] = gray[-65:] = 255
        gray[:, :65] = gray[:, -65:] = 255
        yield dims, gray


def rotated_check(frame, case):
    """At 135 degrees either raw axis can be first. Check the final reading orientation."""
    h, w = frame.shape[:2]
    side = round(np.hypot(w, h))
    rot = cv.getRotationMatrix2D((w / 2, h / 2), 135, 1)
    rot[:, 2] += [(side - w) / 2, (side - h) / 2]
    image = cv.warpAffine(frame, rot, (side, side), borderValue=(255,) * 3)
    engine = Engine(case["words"], lang=case["lang"])
    engine.process(image, still=True)
    truth = cv.transform(np.float32([case["corners"]]), rot)[0]
    g = engine.grid
    error = float(np.max(np.linalg.norm(g.q - truth, axis=1))) if g else None
    return g, error


def main(args):
    out = ROOT / "benchmarks/runs" / datetime.now(UTC).strftime("plain-%Y%m%dT%H%M%S.%fZ")
    out.mkdir(parents=True)
    if args.profile:
        profile_references(out)
    records = []

    def record(group, key, dims, g, ok, **kw):
        row = dict(
            group=group,
            key=key,
            rows=dims[0],
            cols=dims[1],
            detected_rows=g.rows if g else 0,
            detected_cols=g.cols if g else 0,
            ok=bool(ok),
            **kw,
        )
        records.append(row)
        if not ok:
            print("MISS", group, key, dims, (row["detected_rows"], row["detected_cols"]))

    for seed in args.seed:
        for i, dims in enumerate(DIMS):
            for lang in ("en", "ar"):
                c = layout(seed, "development", i, lang, args.fonts)
                c["border"] = "none"
                frame = render(c, args.fonts)
                key = f"{seed}-{lang}-{dims[0]}x{dims[1]}"
                for name, gray in views(frame[:, :, 0]):
                    expected = dims[::-1] if name == "turn" else dims
                    g = detect(gray)
                    record(name, key, expected, g, geometry(g, gray, expected))
                if args.sweep:
                    for name, factor in [("small-type", 0.80), ("large-type", 1.14)]:
                        gray = render(dict(c, size=round(c["size"] * factor)), args.fonts)[:, :, 0]
                        g = detect(gray)
                        record(name, key, dims, g, geometry(g, gray, dims))
                    for name, gray in scenes(c, frame):
                        g = detect(gray)
                        record(name, key, dims, g, geometry(g, gray, dims))
                if args.orientation and dims[0] != dims[1]:
                    g, error = rotated_check(frame, c)
                    record(
                        "engine-135",
                        key,
                        dims,
                        g,
                        g is not None and (g.rows, g.cols) == dims and error < c["pitch"] / 2,
                        corner_max=error,
                    )
                    for k in (1, 3):
                        im = np.rot90(frame, k).copy()
                        e = Engine(c["words"], lang=lang)
                        e.process(im, still=True)
                        g = e.grid
                        ok = geometry(g, im, dims)
                        errors = center_errors(g, c, k, *frame.shape[:2]) if ok else np.array([])
                        record(
                            f"engine-{90 * k}",
                            key,
                            dims,
                            g,
                            ok and errors.max() < c["pitch"] / 2,
                            center_errors=errors.tolist(),
                        )
    if args.sweep:
        for dims, gray in sweep_pairs():
            g = detect(gray)
            record("all-pairs", str(dims), dims, g, geometry(g, gray, dims))
    for name, gray in controls(args.fonts):
        g = detect(gray)
        record("negative", name, (0, 0), g, g is None)
    if args.pdf:
        for case, page, im in pdf_pages():
            engine = Desktop()
            v = engine.process(cv.cvtColor(im, cv.COLOR_GRAY2BGR), case["lang"], case["words"])
            expected = (case["rows"], case["cols"])
            ok = (v["rows"], v["cols"]) == expected
            hit = score_paths(case["expected"], v["exact"], ok)
            correct = (
                sum(a == b for a, b in zip("".join(case["truth"]), "".join(v["board"])))
                if ok
                else 0
            )
            record(
                "pdf-" + case["border"],
                case["id"],
                expected,
                engine.e.grid,
                ok,
                page=page,
                correct=correct,
                tp=hit["tp"],
                fp=hit["fp"],
                tentative=sum(map(len, v["uncertain"].values())),
                complete=bool(
                    ok
                    and correct == expected[0] * expected[1]
                    and hit["fp"] == hit["fn"] == 0
                    and not v["uncertain"]
                ),
            )
    (out / "checks.json").write_text(json.dumps(records, indent=2))
    for group in dict.fromkeys(t["group"] for t in records):
        sample = [t for t in records if t["group"] == group]
        print(group, sum(t["ok"] for t in sample), "/", len(sample))
    print(out)
    return int(
        any(not t["ok"] and (t["group"], t["key"]) != ("negative", "circles") for t in records)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", nargs="+", type=int, default=[501, 903])
    parser.add_argument(
        "--sweep", action="store_true", help="Include page, desk and spacing probes"
    )
    parser.add_argument(
        "--orientation", action="store_true", help="Check the solver on rotated rectangles"
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Measure framed and fallback detection on reference inputs",
    )
    parser.add_argument(
        "--pdf", action="store_true", help="Also render and solve all 64 pages using Poppler"
    )
    parser.add_argument("--fonts", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    sys.exit(main(parser.parse_args()))
