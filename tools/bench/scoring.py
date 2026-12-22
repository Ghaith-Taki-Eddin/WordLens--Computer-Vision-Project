"""Scoring uses labels only after an adapter returns a prediction."""

import csv
import hashlib
import json
from collections import Counter, defaultdict

import cv2 as cv
import numpy as np
from ar_wordsearch.arabic import extract, split

from .data import DOTS, normalized


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8"
    )


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                    for k, v in row.items()
                }
            )


def timing(values):
    a = [v for v in values if v is not None]
    return dict(
        n=len(a),
        median=round(float(np.median(a)), 5) if a else None,
        p95=round(float(np.percentile(a, 95)), 5) if a else None,
    )


def fraction(num, den):
    return round(num / den, 6) if den else None


def metrics(tp, fp, fn):
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=fraction(tp, tp + fp),
        recall=fraction(tp, tp + fn),
        f1=fraction(2 * tp, 2 * tp + fp + fn),
        path_accuracy=fraction(tp, tp + fn),
    )


def score_paths(expected, actual, aligned=True):
    wanted, got = Counter(normalized(expected)), Counter(normalized(actual))
    hits = sum((wanted & got).values()) if aligned else 0
    return metrics(hits, sum(got.values()) - hits, sum(wanted.values()) - hits)


def position(i, rows, cols):
    r, c = divmod(i, cols)
    return ["interior", "edge", "corner"][int(r in (0, rows - 1)) + int(c in (0, cols - 1))]


def save_image(path, image):
    if not cv.imwrite(str(path), image):
        raise OSError(f"Could not write {path}")


def crops(out, row, im):
    """One contact sheet per failing case bounds file count. Store each crop's offset."""
    w, h = row["cols"] * 44, row["rows"] * 44
    H = cv.getPerspectiveTransform(
        np.float32(row["q"]), np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    )
    patch = cv.warpPerspective(im, H, (w, h))
    chips = None
    if row["engine"] == "desktop" and row["lang"] == "ar":
        chips = extract(
            cv.warpPerspective(cv.cvtColor(im, cv.COLOR_BGR2GRAY), H, (w, h)), row["rows"], row["cols"]
        )
    errors = row["errors"]
    cols = min(16, len(errors))
    sheet = np.full((44 * ((len(errors) + cols - 1) // cols), 44 * cols, 3), 255, np.uint8)
    file = f"crops/{row['engine']}-{row['id']}.png"
    for j, e in enumerate(errors):
        y, x = e["row"] * 44, e["col"] * 44
        v, u = (j // cols) * 44, (j % cols) * 44
        sheet[v : v + 44, u : u + 44] = patch[y : y + 44, x : x + 44]
        e.update(crop=file, x=u, y=v)
        if chips is not None:
            chip = chips[e["row"] * row["cols"] + e["col"]]
            body, marks, _ = split(chip)
            for label, mask in (("body", body), ("mark", marks)):
                for component in cv.connectedComponentsWithStats(mask)[2][1:]:
                    _, _, bw, bh, _ = component
                    if max(bw, bh) == len(chip) and min(bw, bh) <= 3:
                        e["segmentation"] = f"Full-span {bw}×{bh} strip selected as {label}"
    save_image(out / file, sheet)


def evaluate(out, engine, case, image, suite, tolerant=False):
    pred = engine.process(image, case["lang"], case["words"], tolerant=tolerant)
    rows, cols = case["rows"], case["cols"]
    aligned = bool(rows and (rows, cols) == (pred["rows"], pred["cols"]))
    exact = score_paths(case["expected"], pred["exact"], aligned)
    tentative = score_paths(case["expected"], pred["uncertain"], aligned)
    row = {
        **case,
        "pixels": hashlib.sha256(image).hexdigest(),
        "suite": suite,
        "engine": engine.name,
        "aligned": aligned,
        "detected_rows": pred["rows"],
        "detected_cols": pred["cols"],
        **{k: pred[k] for k in ("ms", "read_ms", "detect_ms", "board", "q", "exact", "uncertain")},
        **exact,
        "tentative_tp": tentative["tp"],
        "tentative_fp": tentative["fp"],
        "correct": 0,
        "errors": [],
        "scores": pred.get("scores", []),
        "dots": pred.get("dots", []),
    }
    category = ""
    if not rows:
        if pred["rows"]:
            category = "false grid"
    elif not pred["rows"]:
        category = "detection"
    elif not aligned:
        category = "dimensions"
    if pred["q"] and case.get("corners"):
        q = np.float32(pred["q"])
        errors = [
            float(np.linalg.norm(np.roll(q, i, axis=0) - case["corners"], axis=1).mean())
            for i in range(4)
        ]
        row.update(corner_px=min(errors), orientation_shift=errors.index(min(errors)))
        if min(errors) < 0.1 * np.linalg.norm(q[0] - q[1]) and row["orientation_shift"]:
            category = "orientation"
    if aligned:
        for i, (a, b) in enumerate(zip("".join(case["truth"]), "".join(pred["board"]), strict=True)):
            if a == b:
                row["correct"] += 1
            else:
                r, c = divmod(i, cols)
                row["errors"].append(
                    dict(
                        row=r,
                        col=c,
                        expected=a,
                        predicted=b,
                        score=row["scores"][i],
                        top=pred["top"][i],
                        zone=position(i, rows, cols),
                        dots=row["dots"][i],
                        expected_dots=DOTS.get(a, 0) if case["lang"] == "ar" else None,
                    )
                )
        if row["errors"]:
            crops(out, row, image)
            category = category or (
                "segmentation" if any("segmentation" in e for e in row["errors"]) else "recognition"
            )
        elif exact["fn"] or exact["fp"]:
            category = category or "search"
    if suite == "absent" and (pred["exact"] or pred["uncertain"]):
        category = category or "unknown"
    row.update(category=category or "none", result="miss" if category else "pass")
    if category or case["transform"] == "clean":
        path = f"images/{case['id']}.png"
        if not (out / path).exists():
            save_image(out / path, image)
        row["image"] = path
    return row


def summarize(rows):
    s = Counter()
    groups = defaultdict(Counter)
    cm = defaultdict(Counter)
    confidence = defaultdict(Counter)
    for r in rows:
        s.update(
            images=1,
            detected=int(bool(r["detected_rows"])),
            dimensions=int(r["aligned"]),
            rows_correct=int(r["rows"] == r["detected_rows"]),
            cols_correct=int(r["cols"] == r["detected_cols"]),
            cells=r["rows"] * r["cols"],
            correct=r["correct"],
            tp=r["tp"],
            fp=r["fp"],
            fn=r["fn"],
            tentative_tp=r["tentative_tp"],
            tentative_fp=r["tentative_fp"],
            aligned_cells=0,
        )
        if not r["aligned"]:
            continue
        lang = r["lang"]
        for i, (a, b) in enumerate(zip("".join(r["truth"]), "".join(r["board"]), strict=True)):
            s["aligned_cells"] += 1
            cm[a][b] += 1
            score = r["scores"][i]
            band = min(9, max(0, int(score * 10)))
            confidence["correct" if a == b else "incorrect"][band] += 1
            for key in (
                "letter/" + a,
                "zone/" + position(i, r["rows"], r["cols"]),
                f"size/{r['rows']}x{r['cols']}",
                "font/" + r["font"],
                "transform/" + r["transform"],
            ):
                groups[key].update(total=1, correct=int(a == b))
            if lang == "ar":
                d = DOTS.get(a, 0)
                count = r["dots"][i]
                for key in ["dots/all"] + (["dots/dotted", "dots/" + a] if d else []):
                    groups[key].update(total=1, correct=int(count == d))
                if d and count == 0:
                    s["missing_marks"] += 1
                elif abs(d) > 1 and 0 < abs(count) < abs(d):
                    s["undercounted_marks"] += 1
    for g in groups.values():
        g["accuracy"] = fraction(g["correct"], g["total"])
    return {
        **s,
        **metrics(s["tp"], s["fp"], s["fn"]),
        "breakdown": groups,
        "grid_false_positive_rate": fraction(s["detected"], s["images"])
        if rows[0]["suite"] == "negative"
        else None,
        "false_word_queries": sum(len(r["exact"]) for r in rows)
        if rows[0]["suite"] in ("negative", "absent")
        else None,
        "tentative_false_word_queries": sum(len(r["uncertain"]) for r in rows)
        if rows[0]["suite"] in ("negative", "absent")
        else None,
        "accuracy": fraction(s["correct"], s["aligned_cells"]),
        "confusion": cm,
        "confidence_deciles": confidence,
        "times": {
            k: timing(r.get(k) for r in rows) for k in ("ms", "read_ms", "detect_ms", "corner_px")
        },
    }


def aggregate(rows):
    by = defaultdict(list)
    for row in rows:
        by["/".join(row[k] for k in ("engine", "suite", "split", "lang"))].append(row)
    return {k: summarize(group) for k, group in by.items()}
