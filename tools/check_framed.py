"""Additional Phase 2A geometry checks. Uses only development layouts."""

import argparse
import sys
from collections import Counter
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desktop"))
from ar_wordsearch.engine import Engine
from ar_wordsearch.grid import PITCH, detect, project, rect
from bench.data import DIMS, layout, render


def views(gray):
    h, w = gray.shape
    yield "base", gray
    yield "scale", cv.resize(gray, None, fx=0.52, fy=0.52, interpolation=cv.INTER_AREA)
    yield "turn", cv.rotate(gray, cv.ROTATE_90_CLOCKWISE)
    side = int(np.hypot(w, h))
    rot = cv.getRotationMatrix2D((w / 2, h / 2), 23, 1)
    rot[:, 2] += [(side - w) / 2, (side - h) / 2]
    yield "rotate", cv.warpAffine(gray, rot, (side, side), borderValue=255)
    q = rect(h, w)
    dest = q + np.float32([[0.13 * w, 0.06 * h], [-0.08 * w, 0], [0, -0.04 * h], [0, 0]])
    H = cv.getPerspectiveTransform(q, dest)
    yield "perspective", cv.warpPerspective(gray, H, (w, h), borderValue=255)


def geometry(g, image, expected):
    if g is None or (g.rows, g.cols) != expected:
        return False
    h, w = (n * PITCH for n in expected)
    corners = rect(h, w)
    return (
        g.warp(image).shape[:2] == (h, w)
        and np.allclose(project(g.q, g.H), corners, atol=0.01, rtol=0)
        and np.allclose(project(corners, g.inverse), g.q, atol=0.01, rtol=0)
    )


def center_errors(g, case, k, height, width):
    """Compare projected centers with nominal cell centers, excluding glyph jitter."""
    p, m = case["pitch"], case["margin"]
    y, x = np.indices((case["rows"], case["cols"])).reshape(2, -1)
    x, y = m + (x + 0.5) * p, m + (y + 0.5) * p
    expected = np.column_stack((y, width - 1 - x) if k == 1 else (height - 1 - y, x))
    actual = np.asarray([cell["xy"] for cell in g.cells()])
    return np.linalg.norm(actual - expected, axis=1)


def run(seed, fonts, orientation):
    totals, failures = Counter(), Counter()
    distances = []
    for i, dims in enumerate(DIMS):
        for lang in ("en", "ar"):
            case = layout(seed, "development", i, lang, fonts)
            for border in ("outer", "ruled"):
                case["border"] = border
                image = render(case, fonts)
                for name, view in views(cv.cvtColor(image, cv.COLOR_BGR2GRAY)):
                    totals[name] += 1
                    g = detect(view)
                    expected = dims[::-1] if name == "turn" else dims
                    if not geometry(g, view, expected):
                        failures[name] += 1
                        print("FAIL", case["id"], border, name, expected, g)
                if not orientation or dims[0] == dims[1]:
                    continue
                for k in (1, 3):
                    name = f"engine-{90 * k}"
                    totals[name] += 1
                    frame = np.rot90(image, k).copy()
                    engine = Engine(case["words"], lang=lang)
                    engine.process(frame, still=True)
                    if not geometry(engine.grid, frame, dims):
                        failures[name] += 1
                        print("FAIL", case["id"], border, name, dims, engine.grid)
                        continue
                    delta = center_errors(engine.grid, case, k, *image.shape[:2])
                    distances.extend(delta)
                    if delta.max() >= case["pitch"] / 2:
                        failures[name] += 1
                        print(
                            "FAIL center outside half pitch", case["id"], border, name, delta.max()
                        )
    for name, n in totals.items():
        print(seed, name, n - failures[name], "/", n)
    if distances:
        print(
            "Cell center errors (px)",
            len(distances),
            "median/p95/max",
            np.percentile(distances, [50, 95, 100]),
        )
    return sum(failures.values())


def sweep():
    """Exercise every pair with the original independent OpenCV renderer."""
    sys.path.insert(0, str(ROOT / "desktop/tests"))
    from test_project import printed

    failures = 0
    for rows, cols in np.ndindex(16, 16):
        expected = (rows + 5, cols + 5)
        for ruled in (False, True):
            image, _ = printed(*expected, ruled=ruled)
            gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
            g = detect(gray)
            if not geometry(g, gray, expected):
                failures += 1
                print("FAIL", expected, ruled, g)
    print("English OpenCV sweep", 512 - failures, "/", 512)
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=501)
    parser.add_argument("--fonts", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    parser.add_argument(
        "--orientation", action="store_true", help="Also test the full engine on rotated rectangles"
    )
    parser.add_argument("--sweep", action="store_true", help="Also test all row-column pairs")
    args = parser.parse_args()
    failures = run(args.seed, args.fonts, args.orientation)
    if args.sweep:
        failures += sweep()
    sys.exit(int(failures > 0))
