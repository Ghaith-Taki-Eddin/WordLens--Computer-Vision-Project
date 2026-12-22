"""Synthetic tracking with physical inner corners and a known highlighted word."""

from collections import Counter

import cv2 as cv
import numpy as np
from test_project import printed

from .scoring import fraction, timing

SCENARIOS = (
    "stationary",
    "slow",
    "fast",
    "rotation",
    "perspective",
    "distance",
    "partial-cover",
    "full-cover",
    "removal",
    "replacement",
    "partial-replacement",
    "blur",
    "lighting",
)
FPS = 24


def probe():
    image, board = printed(10, 10)
    return image, board, board[0][:6]


def frames(name):
    image, board, word = probe()
    changed = image.copy()
    for r in range(1 if name == "partial-replacement" else 10):
        changed[65 + 52 * r : 107 + 52 * r] = image[65 + 52 * (9 - r) : 107 + 52 * (9 - r)]
    corners = np.float32([[63, 63], [577, 63], [577, 577], [63, 577]])
    for i in range(67 if name == "partial-replacement" else 27):
        t = np.clip((i - 6) / 12, 0, 1)
        active = 7 <= i < 17
        swapped = name in ("replacement", "partial-replacement") and i >= 7
        a = changed.copy() if swapped else image.copy()
        q = corners.copy()
        if name in ("slow", "fast", "rotation", "perspective", "distance"):
            if name == "perspective":
                q += np.float32([[65, 24], [-60, 0], [0, -25], [0, 0]]) * t
            elif name == "rotation":
                q = cv.transform(q[None], cv.getRotationMatrix2D((320, 320), 12 * t, 1))[0]
            elif name == "distance":
                q = np.float32(320 + (q - 320) * (1 - 0.32 * t))
            elif name == "slow":
                q[:, 0] += 46 * t
            elif active:
                q[:, 0] += 50 * (-1) ** i
            a = cv.warpPerspective(
                a, cv.getPerspectiveTransform(corners, q), (640, 640), borderValue=(255,) * 3
            )
        elif active:
            if name == "partial-cover":
                a[200:430, 200:430] = (95, 145, 215)
            elif name == "full-cover":
                a[:] = (95, 145, 215)
            elif name == "removal":
                a[:] = 255
            elif name == "blur":
                a = cv.blur(a, (17, 1))
            elif name == "lighting":
                a = np.uint8(a * np.linspace(0.35, 1, 640)[None, :, None])
        visible = not (active and name in ("full-cover", "removal"))
        path = (
            []
            if not visible or (swapped and name == "partial-replacement")
            else list(range(90, 96) if swapped else range(6))
        )
        yield i, a, word, q, visible, path


def project(q, indices):
    H = cv.getPerspectiveTransform(np.float32([[0, 0], [10, 0], [10, 10], [0, 10]]), np.float32(q))
    xy = np.float32([[(v % 10 + 0.5, v // 10 + 0.5) for v in indices]])
    return cv.perspectiveTransform(xy, H)[0]


def run_motion(engine, name):
    log, transitions = [], []
    for i, im, word, q, visible, path in frames(name):
        p = engine.process(im, "en", [word], "next" if i else "start", True)
        if not transitions or p["state"] != transitions[-1][1]:
            transitions.append([i, p["state"]])
        hits = p["exact"].get(word, []) + p["uncertain"].get(word, [])
        shown = [h for h in hits if set(h) - set(p["covered"])]
        stale = any(h != path for h in shown)
        tracked = bool(p["pose"]) and visible
        item = dict(
            frame=i,
            state=p["state"],
            ms=p["ms"],
            reads=p["reads"],
            searches=p["searches"],
            visible=visible,
            tracked=tracked,
            stale=stale,
            expected=path,
            shown=shown,
            correct=bool(path and path in shown),
            covered=p["covered"],
        )
        if tracked:
            delta = np.asarray(p["pose"]) - q
            item.update(corner_px=float(np.linalg.norm(delta, axis=1).mean()), delta=delta.tolist())
            if path and path in shown and p["rows"] == p["cols"] == 10:
                item["overlay_px"] = float(
                    np.linalg.norm(project(p["pose"], path) - project(q, path), axis=1).mean()
                )
        log.append(item)
    stable = [r for r in log[4:] if r["visible"]]
    valid = [r for r in stable if r["tracked"]]
    first = next((r["frame"] for r in log if r["correct"]), None)
    restart = 17 if name in ("removal", "full-cover") else 7 if name == "replacement" else None
    if restart is None:
        restart = next(
            (
                r["frame"]
                for r in stable
                if r["expected"] and not r["correct"] and first is not None and r["frame"] > first
            ),
            None,
        )
    recovery = (
        next((r["frame"] - restart for r in log[restart:] if r["correct"]), None) if restart else None
    )
    stale = sum(r["stale"] for r in log)
    drift = None
    if len(valid) > 1:
        drift = float(np.linalg.norm(np.array(valid[-1]["delta"]) - valid[0]["delta"], axis=1).mean())
    tracked_ms = timing(r["ms"] for r in valid if r["reads"] == log[r["frame"] - 1]["reads"])
    return dict(
        engine=engine.name,
        id=name,
        frames=len(log),
        fps=FPS,
        transitions=transitions,
        acquisition_frame=first,
        acquisition_ms=first * 1000 / FPS if first is not None else None,
        processing_to_lock_ms=sum(r["ms"] for r in log[: first + 1]) if first is not None else None,
        reacquisition_required=restart is not None,
        reacquisition_frames=recovery,
        reacquisition_ms=1000 * recovery / FPS if recovery is not None else None,
        tracking_rate=fraction(len(valid), len(stable)),
        stale_frames=stale,
        stale_ms=1000 * stale / FPS,
        drift_px=drift,
        reads=p["reads"],
        searches=p["searches"],
        tracking_ms=tracked_ms,
        times={k: timing(r.get(k) for r in log) for k in ("ms", "corner_px", "overlay_px")},
        states=Counter(r["state"] for r in log),
        log=log,
    )
