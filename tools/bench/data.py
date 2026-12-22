"""Independent test labels, reproducible glyph placement and controlled perturbations."""

import itertools
import json
import string

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .engines import ROOT

DATA = ROOT / "fixtures/WordLens-Tests"
ALPHABET = {"en": string.ascii_uppercase, "ar": "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"}
DOTS = dict(zip("بتثجخذزشضظغفقني", [-1, 2, 3, -1, 1, 1, 1, 3, 1, 1, 1, 1, 2, 1, -2]))
RECTANGLES = [(5, 10), (8, 12), (10, 15), (12, 8), (15, 20), (20, 10)]
DIMS = [(n, n) for n in range(5, 21)] + RECTANGLES


def oracle(board, words):
    """Enumerate rays from their endpoints without using either production search."""
    rows, cols = len(board), len(board[0])
    result = {}
    flat = "".join(board)
    for word in dict.fromkeys(words):
        seen = set()
        for start, ch in enumerate(flat):
            if ch != word[0]:
                continue
            r, c = divmod(start, cols)
            for dr, dc in itertools.product(range(-1, 2), repeat=2):
                if not dr and not dc:
                    continue
                if not (0 <= r + dr * (len(word) - 1) < rows and 0 <= c + dc * (len(word) - 1) < cols):
                    continue
                path = tuple(start + k * (dr * cols + dc) for k in range(len(word)))
                if path[::-1] not in seen and "".join(flat[i] for i in path) == word:
                    result.setdefault(word, []).append(list(path))
                    seen.add(path)
    return result


def normalized(paths):
    return sorted((word, tuple(p)) for word, pp in paths.items() for p in pp)


def verify(case):
    board = case["truth"]
    if len(board) != case["rows"] or any(len(row) != case["cols"] for row in board):
        raise ValueError(f"Bad matrix dimensions in {case['id']}")
    if normalized(case["expected"]) != normalized(oracle(board, case["words"])):
        raise ValueError(f"Path labels disagree in {case['id']}")
    if "centers" in case:
        corners = np.float32(case["corners"])
        if len(case["centers"]) != case["rows"] * case["cols"] or any(
            cv.pointPolygonTest(corners, tuple(xy), False) < 0 for xy in case["centers"]
        ):
            raise ValueError(f"Invalid positions in {case['id']}")


def references():
    cases = json.loads((DATA / "cases.json").read_text())
    if len(cases) != 64:
        raise ValueError("Expected 64 original cases")
    for item in cases:
        c = dict(
            id=item["id"],
            lang=item["lang"],
            rows=item["n"],
            cols=item["n"],
            truth=item["truth"],
            words=item["words"],
            split="reference",
            border="ruled" if item["frame"] else "none",
            font="reference",
            transform="clean",
            expected={a["word"]: [a["path"]] for a in item["answers"]},
        )
        verify(c)
        yield c


def font_files(lang, folder):
    files = []
    for family in ("Arial", "Tahoma", "DejaVuSans", "LiberationSans", "Verdana"):
        if lang == "ar" and family in ("Verdana", "LiberationSans"):
            continue
        for suffix in ("", " Bold", "-Regular", "-Bold"):
            file = folder / (family + suffix + ".ttf")
            if file.is_file():
                files.append(file)
    if not files:
        raise FileNotFoundError(
            f"No {lang} fonts under {folder}. Use --fonts with Arial, Tahoma or DejaVuSans TTF files."
        )
    return files


def layout(seed, split, index, lang, folder, series=0):
    # Split and puzzle identity are independent of iteration order and transforms.
    rng = np.random.default_rng([seed, int(split == "validation"), index, int(lang == "ar"), series])
    rows, cols = DIMS[index % len(DIMS)]
    words = ["LENS", "GRID", "CODE"] if lang == "en" else ["كتاب", "علم", "قلم"]
    matrix = rng.choice(list(ALPHABET[lang]), (rows, cols))
    planted = {}
    for i, word in enumerate(words):
        for _ in range(200):
            dr, dc = rng.choice([-1, 0, 1], 2)
            if not (dr or dc):
                continue
            r, c = rng.integers([rows, cols])
            route = [(int(r + k * dr), int(c + k * dc)) for k in range(len(word))]
            path = [y * cols + x for y, x in route]
            if all(0 <= y < rows and 0 <= x < cols for y, x in route) and not any(
                set(path).intersection(p) for p in planted.values()
            ):
                break
        else:
            raise ValueError("Could not place synthetic word")
        for (y, x), ch in zip(route, word):
            matrix[y, x] = ch
        planted[word] = path
    board = ["".join(row) for row in matrix]
    expected = oracle(board, words)
    if any(p not in expected[w] for w, p in planted.items()):
        raise ValueError("Independent verification rejected planted word")
    files = font_files(lang, folder)
    font = files[index % len(files)]
    pitch = int(rng.integers(43, 61))
    margin = int(rng.integers(25, 85))
    jitter = int(rng.integers(0, 4))
    centers = [
        [
            margin + (x + 0.5) * pitch + int(rng.integers(-jitter, jitter + 1)),
            margin + (y + 0.5) * pitch + int(rng.integers(-jitter, jitter + 1)),
        ]
        for y, x in np.ndindex(rows, cols)
    ]
    key = f"{split}-{lang}-{index:03d}"
    return dict(
        id=key,
        parent=key,
        split=split,
        lang=lang,
        truth=board,
        words=words,
        expected=expected,
        rows=rows,
        cols=cols,
        font=font.stem,
        pitch=pitch,
        margin=margin,
        centers=centers,
        jitter=jitter,
        thickness=int(rng.integers(2, 8)),
        size=round(pitch * (0.62 if lang == "ar" else 0.56)),
        transform="clean",
        border=("outer", "ruled", "none")[index % 3],
        corners=[
            [margin + x * cols * pitch, margin + y * rows * pitch]
            for x, y in [(0, 0), (1, 0), (1, 1), (0, 1)]
        ],
    )


def render(c, folder):
    p, m = c["pitch"], c["margin"]
    w, h = c["cols"] * p, c["rows"] * p
    canvas = Image.new("RGB", (w + 2 * m, h + 2 * m), "white")
    draw = ImageDraw.Draw(canvas)
    if c["border"] == "ruled":
        for x in range(m + p, m + w, p):
            draw.line((x, m, x, m + h), fill="black", width=max(1, c["thickness"] // 3))
        for y in range(m + p, m + h, p):
            draw.line((m, y, m + w, y), fill="black", width=max(1, c["thickness"] // 3))
    if c["border"] != "none":
        t = c["thickness"]
        draw.rectangle((m - t, m - t, m + w + t, m + h + t), outline="black", width=t)
    font = ImageFont.truetype(str(folder / (c["font"] + ".ttf")), c["size"])
    for letter, (x, y) in zip("".join(c["truth"]), c["centers"], strict=True):
        a, b, d, e = draw.textbbox((0, 0), letter, font=font)
        draw.text((round(x - (a + d) / 2), round(y - (b + e) / 2)), letter, font=font, fill="black")
    verify(c)
    return np.array(canvas)


LEVELS = {
    "rotation": (12, 47, 135),
    "perspective": (0.04, 0.10, 0.18),
    "scale": (0.85, 0.6, 0.35),
    "glyph": (0.9, 0.76, 0.58),
    "gaussian": (0.7, 1.4, 2.2),
    "motion": (3, 7, 13),
    "noise": (5, 14, 30),
    "brightness": (-25, -65, -115),
    "contrast": (0.8, 0.5, 0.25),
    "gradient": (0.25, 0.55, 0.85),
    "shadow": (0.20, 0.45, 0.75),
    "cover": (0.04, 0.12, 0.25),
    "background": (15, 45, 75),
    "jpeg": (80, 40, 12),
}


def variants(seed, split, lang, folder, quick, levels):
    base = layout(seed, split, 5, lang, folder, series=1)
    base.update(border="outer", id=base["id"] + "-stress", parent=base["id"] + "-stress")
    original = render(base, folder)
    yield base, original
    jobs = [({k: v[j - 1]}, j) for k, v in LEVELS.items() for j in levels]
    if not quick:
        jobs += [({"rotation": a}, 0) for a in (0, 90, 180, 225, 270, 315, 360)]
    jobs += [
        ({"rotation": 12, "noise": 5, "jpeg": 80}, 1),
        ({"perspective": 0.1, "shadow": 0.45, "motion": 7}, 2),
    ]
    for params, level in jobs:
        transform = "+".join(params)
        name = f"{base['id']}-{transform}-{level or params['rotation']}"
        rng = np.random.default_rng([seed, *name.encode()])
        c = dict(base, id=name, transform=transform, severity=level, params=params)
        im = original.copy()
        h, w = im.shape[:2]
        matrix = np.eye(3)
        for k, v in params.items():
            if k == "glyph":
                c["size"] = round(base["size"] * v)
                im = render(c, folder)
            elif k == "rotation":
                side = int(np.ceil(np.hypot(w, h)))
                rot = cv.getRotationMatrix2D((w / 2, h / 2), v, 1)
                rot[:, 2] += [(side - w) / 2, (side - h) / 2]
                matrix = np.vstack((rot, [0, 0, 1]))
                im = cv.warpPerspective(im, matrix, (side, side), borderValue=(255,) * 3)
            elif k == "perspective":
                src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
                dst = np.float32([[v * w, 0], [w, v * h], [w * 0.97, h], [0, h * (1 - v)]])
                matrix = cv.getPerspectiveTransform(src, dst)
                im = cv.warpPerspective(im, matrix, (w, h), borderValue=(255,) * 3)
            elif k == "scale":
                im = cv.resize(im, None, fx=v, fy=v, interpolation=cv.INTER_AREA)
                matrix = np.diag([v, v, 1.0])
            elif k == "gaussian":
                im = cv.GaussianBlur(im, (0, 0), v)
            elif k == "motion":
                im = cv.blur(im, (v, 1))
            elif k == "jpeg":
                im = cv.imdecode(cv.imencode(".jpg", im, [cv.IMWRITE_JPEG_QUALITY, v])[1], 1)
            elif k == "cover":
                cv.rectangle(
                    im,
                    (w // 4, h // 4),
                    (int(w * (0.25 + v**0.5)), int(h * (0.25 + v**0.5))),
                    (95, 135, 180),
                    -1,
                )
            else:
                x = im.astype(np.float32)
                if k == "noise":
                    x += rng.normal(0, v, im.shape)
                elif k == "brightness":
                    x += v
                elif k == "contrast":
                    x = (x - 128) * v + 128
                elif k == "gradient":
                    x *= np.linspace(1 - v, 1, w)[None, :, None]
                elif k == "shadow":
                    x[:, w // 4 : w // 2] *= 1 - v
                elif k == "background":
                    m = c["margin"] - c["thickness"] - 2
                    bg = rng.normal(145, v, im.shape)
                    bg[m:-m, m:-m] = x[m:-m, m:-m]
                    x = bg
                im = np.uint8(np.clip(x, 0, 255))
        c["matrix"] = matrix.tolist()
        for field in ("corners", "centers"):
            c[field] = cv.perspectiveTransform(np.float32([base[field]]), matrix)[0].tolist()
        verify(c)
        yield c, im


def negatives(seed):
    rng = np.random.default_rng(seed)
    for kind in (
        "white",
        "black",
        "paragraph",
        "shapes",
        "circles",
        "empty",
        "numbers",
        "checkerboard",
        "invalid",
        "text",
    ):
        im = np.full((640, 640, 3), 0 if kind == "black" else 255, np.uint8)
        if kind in ("circles", "empty", "numbers", "invalid"):
            cv.rectangle(im, (60, 60), (580, 580), (0,) * 3, 5)
        for r, c in np.ndindex(10, 10):
            x, y = 60 + 52 * c, 60 + 52 * r
            if kind in ("empty", "numbers"):
                cv.rectangle(im, (x, y), (x + 52, y + 52), (0,) * 3, 1)
            if kind == "circles":
                cv.circle(im, (x + 26, y + 26), 10, (0,) * 3, -1)
            elif kind == "numbers":
                cv.putText(im, str((r + c) % 10), (x + 14, y + 38), 0, 1, (0,) * 3, 2)
            elif kind == "checkerboard" and (r + c) % 2:
                cv.rectangle(im, (x, y), (x + 52, y + 52), (0,) * 3, -1)
            elif kind == "shapes":
                cv.fillConvexPoly(
                    im,
                    rng.integers(0, 620, (1, 2), dtype=np.int32)
                    + rng.integers(0, 38, (3, 2), dtype=np.int32),
                    (0,) * 3,
                )
            elif kind == "invalid" and (r + c) % 3:
                cv.putText(im, "Z", (x + int(rng.integers(0, 22)), y + 32), 0, 0.8, (0,) * 3, 2)
            elif kind == "paragraph" and not c:
                cv.putText(
                    im, "The library opens at nine every morning.", (40, y + 28), 0, 0.74, (0,) * 3, 1
                )
        if kind == "text":
            cv.putText(im, "BOOK STORE", (75, 330), 0, 2.2, (0,) * 3, 4)
        yield kind, im
