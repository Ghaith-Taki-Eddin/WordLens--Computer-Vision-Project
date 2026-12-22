"""Estimate a projective lattice from printed glyphs. All coordinates are image pixels."""

from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import cv2 as cv
import numpy as np


Trace = Callable[..., None]
Bounds = tuple[int, int, int, int]
MIN_BODIES = 20  # allow five missing cells on the smallest supported board
MAX_BODIES = 1000  # bound neighbor search on high-texture images
MAX_GROUPS = 5
RANSAC_ERROR = 0.22  # expressed in lattice cells, independent of resolution


@dataclass
class Fit:
    corners: np.ndarray
    rows: int
    cols: int
    confidence: float


def glyphs(mask: np.ndarray, trace: Trace | None) -> tuple[np.ndarray, float, np.ndarray] | None:
    """Use a robust body scale, attaching small nearby pieces only for geometry."""
    _, _, stats, centroids = cv.connectedComponentsWithStats(mask)
    boxes = stats[1:].astype(np.float32)
    w, h, area = boxes[:, 2:].T
    size = np.maximum(w, h)
    plausible = (area >= 4) & (size < min(mask.shape) * 0.28) & (size <= 10 * np.minimum(w, h))
    pool = np.flatnonzero(plausible)
    if len(pool) < MIN_BODIES:
        if trace:
            trace(
                "plain_components",
                boxes=boxes,
                centroids=centroids[1:],
                body=[],
                marks=[],
                links=[],
                centers=[],
            )
        return None
    ranked = pool[np.argsort(-area[pool])]
    scale = np.median(size[ranked[: max(MIN_BODIES, len(pool) // 3)]])
    body = np.flatnonzero(
        plausible & (size >= 0.40 * scale) & (size < 1.85 * scale) & (area >= 0.045 * scale**2)
    )
    if not MIN_BODIES <= len(body) <= MAX_BODIES:
        if trace:
            trace(
                "plain_components",
                boxes=boxes,
                centroids=centroids[1:],
                body=body,
                marks=[],
                links=[],
                centers=[],
            )
        return None
    lo = boxes[:, :2]
    hi = lo + boxes[:, 2:4] - 1
    mid = (lo + hi) * 0.5
    a, b = lo[body], hi[body]
    marks = np.flatnonzero((size < 0.4 * scale) & (area >= 0.002 * scale**2))
    links = []
    if 0 < len(marks) <= 3 * len(body):
        d, idx = cv.batchDistance(mid[marks], mid[body], cv.CV_32F, K=1)
        close = d[:, 0] < 0.74 * scale
        marks = marks[close]
        nearest = idx[close, 0]
        np.minimum.at(a, nearest, lo[marks])
        np.maximum.at(b, nearest, hi[marks])
        if trace:
            links = np.column_stack((marks, body[nearest]))
    centers = (a + b) * 0.5
    if trace:
        trace(
            "plain_components",
            boxes=boxes,
            centroids=centroids[1:],
            body=body,
            marks=marks,
            links=links,
            centers=centers,
            scale=scale,
        )
    return centers, float(scale), boxes[body]


def neighbors(points: np.ndarray, scale: float, trace: Trace | None) -> np.ndarray | None:
    """Vote for a pair of perpendicular directions, then measure each pitch."""
    distances, ids = cv.batchDistance(points, points, cv.CV_32F, K=10)
    ids = ids[:, 1:]
    d = distances[:, 1:]
    vectors = points[ids] - points[:, None, :]
    angle = np.arctan2(vectors[:, :, 1], vectors[:, :, 0])
    # Fold all four directions onto one 90-degree interval.
    phase = np.degrees(angle) % 90
    valid = (d > scale * 1.12) & (d < scale * 4.5)
    hist = np.bincount(np.int32(phase[valid]) % 90, weights=(scale / d[valid]) ** 3, minlength=90)
    smooth = sum(np.roll(hist, i) for i in range(-9, 10))
    theta = np.radians(float((smooth.argmax() + 45) % 90 - 45))
    near = valid & (np.abs((angle - theta + np.pi / 4) % (np.pi / 2) - np.pi / 4) < 0.30)
    if near.sum() < 32:
        return None
    theta += np.angle(np.sum(np.exp(4j * (angle[near] - theta)) / d[near] ** 2)) / 4
    theta = (theta + np.pi / 4) % (np.pi / 2) - np.pi / 4
    # Match the closest consistent neighbor in each directed cone.
    axis = np.rint((angle - theta) / (np.pi / 2)).astype(int)
    aligned = valid & (np.abs(angle - theta - axis * np.pi / 2) < 0.39)
    axis %= 4
    sources = np.arange(len(points))
    adj = np.full((4, len(points)), -1, int)
    length = np.full(adj.shape, np.inf)
    for k in range(4):
        local = np.where(aligned & (axis == k), d, np.inf)
        first = local.argmin(1)
        adj[k] = ids[sources, first]
        length[k] = local[sources, first]
    pitch = []
    for k in (0, 1):
        steps = length[k::2]
        lengths = steps[np.isfinite(steps)]
        if len(lengths) < 16:
            return None
        p = np.median(lengths)
        pitch.append(float(p))
        adj[k::2][(steps < 0.60 * p) | (steps > 1.45 * p)] = -1
    # Keep reciprocal edges to suppress bridges into captions.
    reverse = adj[((np.arange(4) + 2) % 4)[:, None], adj]
    adj[reverse != sources] = -1
    if trace:
        trace(
            "plain_neighbors",
            angle=float(theta),
            pitch=pitch,
            edges=adj,
            distances=length,
            histogram=hist,
        )
    return adj


def clusters(adj: np.ndarray) -> Iterator[np.ndarray]:
    """Propagate integer cell offsets in connected regions of the neighbor graph."""
    seen = np.zeros(adj.shape[1], bool)
    offsets = ((1, 0), (0, 1), (-1, 0), (0, -1))
    for root in range(len(seen)):
        if seen[root]:
            continue
        queue = deque([(root, 0, 0)])
        seen[root] = True
        cells = []
        while queue:
            i, x, y = queue.popleft()
            cells.append((i, x, y))
            for j, (dx, dy) in zip(adj[:, i], offsets):
                if j >= 0 and not seen[j]:
                    seen[j] = True
                    queue.append((j, x + dx, y + dy))
        if len(cells) >= MIN_BODIES:
            yield np.asarray(cells)


def transform(points, H: np.ndarray) -> np.ndarray:
    return cv.perspectiveTransform(np.float32(points).reshape(-1, 1, 2), H).reshape(-1, 2)


def ruled(mask: np.ndarray, corners: np.ndarray, rows: int, cols: int) -> bool:
    """Check for repeated long strokes along inferred cell boundaries."""
    step = 12
    w, h = cols * step, rows * step
    dest = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    warp = cv.warpPerspective(mask, cv.getPerspectiveTransform(corners, dest), (w, h))
    for view in (warp, warp.T):
        profile = view.mean(1) / 255
        lines = profile.reshape(-1, step)[1:-1]
        if np.mean(lines[:, [0, 1, -1]].max(1) > 0.55) > 0.5:
            return True
    return False


def candidate(
    points: np.ndarray,
    boxes: np.ndarray,
    cells: np.ndarray,
    bounds: Bounds,
    mask: np.ndarray,
    trace: Trace | None,
) -> Fit | None:
    """Robustly assign cells, find supported extents and extrapolate half a pitch."""

    def reject(reason):
        if trace:
            trace("plain_candidate", reason=reason)
        return None

    indices = cells[:, 0]
    lattice = cells[:, 1:].astype(np.float32)
    H, keep = cv.findHomography(
        points[indices], lattice, cv.RANSAC, RANSAC_ERROR, maxIters=200, confidence=0.99
    )
    if H is None or keep.sum() < MIN_BODIES:
        return reject("insufficient RANSAC consensus")
    uv = transform(points, H)
    if not np.isfinite(uv).all():
        return reject("singular projection")
    ij = np.rint(uv)
    residual = np.linalg.norm(ij - uv, axis=1)
    good = residual < 0.24
    # Supported bands inside the connected component exclude sparse text outliers.
    anchors = ij[indices[keep.ravel() > 0]]
    near = np.all((ij >= anchors.min(0) - 2) & (ij <= anchors.max(0) + 2), axis=1)
    strong = boxes[:, 4] >= 0.40 * np.median(boxes[indices[keep.ravel() > 0], 4])
    anchors = np.unique(ij[near & (residual < RANSAC_ERROR) & strong], axis=0)
    if len(anchors) < 16:
        return reject("too few distinct anchors")
    axes = []
    for col, minimum in zip(anchors.T, (bounds[2], bounds[0])):
        keys, counts = np.unique(col, return_counts=True)
        band = keys[counts >= max(3, 0.55 * counts.max())]
        if len(band) < minimum:
            return reject("too few supported bands")
        axes.append((int(band.min()), int(band.max())))
    (left, right), (top, bottom) = axes
    rows, cols = bottom - top + 1, right - left + 1
    if not (bounds[0] <= rows <= bounds[1] and bounds[2] <= cols <= bounds[3]):
        return reject("dimensions outside supported range")
    inside = (ij[:, 0] >= left) & (ij[:, 0] <= right) & (ij[:, 1] >= top) & (ij[:, 1] <= bottom)
    use = np.flatnonzero(inside & good)
    # Several bodies can quantize to one lattice point. Prefer the larger
    # stroke, and count only comparable extra bodies against occupancy.
    use = use[np.argsort(-boxes[use, 4])]
    keys = (ij[use, 1] - top) * cols + ij[use, 0] - left
    _, first = np.unique(keys, return_index=True)
    inliers = use[first]
    if len(inliers) < 4:
        return reject("too few unique correspondences")
    fill = len(inliers) / (rows * cols)
    err = float(np.median(residual[inliers]))
    score = fill * (1 - err)
    reason = None
    substantial = inside & (boxes[:, 4] > 0.40 * np.median(boxes[inliers, 4]))
    # Reject degenerate repetitions of identical component boxes and areas.
    # This geometric check cannot identify an alphabet.
    signatures = len(np.unique(boxes[inliers, 2:], axis=0))
    if signatures < min(12, len(inliers) / 8):
        reason = "repetitive component geometry"
    elif fill < 0.84 or err > 0.135 or substantial.sum() > rows * cols * 1.18:
        reason = "weak support or crowded cells"
    inverse, _ = cv.findHomography(ij[inliers], points[inliers], 0)
    if inverse is None:
        return reject("degenerate inverse fit")
    q = transform(
        [
            [left - 0.5, top - 0.5],
            [right + 0.5, top - 0.5],
            [right + 0.5, bottom + 0.5],
            [left - 0.5, bottom + 0.5],
        ],
        inverse,
    )
    if not np.isfinite(q).all() or not cv.isContourConvex(q):
        return reject("invalid virtual corners")
    if not reason and ruled(mask, q, rows, cols):
        reason = "continuous internal rulings"
    if trace:
        trace(
            "plain_candidate",
            rows=rows,
            cols=cols,
            score=score,
            fill=fill,
            error=err,
            inliers=inliers,
            reason=reason,
            corners=q,
            signatures=signatures,
        )
    if reason:
        return None
    return Fit(q, rows, cols, score)


def fit(mask: np.ndarray, bounds: Bounds, trace: Trace | None = None) -> Fit | None:
    """Fit the best supported lattice on the reduced adaptive mask, without OCR."""

    def reject(reason):
        if trace:
            trace("plain_reject", reason=reason)
        return None

    if trace:
        trace("plain_start", mask=mask)
    components = glyphs(mask, trace)
    if components is None:
        return reject("body count outside work limits")
    points, scale, boxes = components
    adj = neighbors(points, scale, trace)
    if adj is None:
        return reject("insufficient directional neighbors")
    fits = []
    for group in sorted(clusters(adj), key=len, reverse=True)[:MAX_GROUPS]:
        f = candidate(points, boxes, group, bounds, mask, trace)
        if f:
            fits.append(f)
    if not fits:
        return reject("no supported lattice")
    return max(fits, key=lambda f: f.rows * f.cols * f.confidence)
