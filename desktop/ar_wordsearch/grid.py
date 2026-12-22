"""Locate a framed puzzle or infer its virtual frame from glyph geometry."""
from collections.abc import Callable
from dataclasses import dataclass

import cv2 as cv
import numpy as np

from . import borderless

PITCH = 44
MIN_GRID_ROWS, MAX_GRID_ROWS = 5, 20
MIN_GRID_COLS, MAX_GRID_COLS = 5, 20
PATCH_SIZE = 384
BORDER_TRIM = 11
MIN_RESPONSE = 0.10
MIN_LEAD = 0.05
MIN_FILL = 0.78
BASE_PHASE_LIMIT = 1 / 16  # cycles of one cell at equal-axis sampling
MAX_ASPECT = 1.3 * max(MAX_GRID_ROWS / MIN_GRID_COLS, MAX_GRID_COLS / MIN_GRID_ROWS)
Trace = Callable[..., None]
DIRS = [(i,j) for i in (-1,0,1) for j in (-1,0,1) if i or j]


def ordered(points):
    """Clockwise in image space. Reading later resolves the cyclic ambiguity."""
    p = np.float32(points).reshape(4,2)
    x,y = (p-p.mean(0)).T
    p = p[np.argsort(np.arctan2(y,x))]
    return np.roll(p,-np.argmin(p.sum(1)),axis=0)


def rect(h,w):
    return np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])


def project(p,H):
    return cv.perspectiveTransform(np.float32(p).reshape(-1,1,2),H).reshape(-1,2)


@dataclass
class Grid:
    q: np.ndarray
    rows: int
    cols: int
    score: float

    @property
    def size(self):
        return self.cols*PITCH, self.rows*PITCH

    @property
    def H(self):
        return cv.getPerspectiveTransform(np.float32(self.q),rect(*self.size[::-1]))

    @property
    def inverse(self):
        return np.linalg.inv(self.H)

    def warp(self,frame):
        return cv.warpPerspective(frame,self.H,self.size)

    def turn(self,k):
        self.q = np.roll(self.q,-k,axis=0)
        if k%2:
            self.rows,self.cols = self.cols,self.rows

    def cells(self):
        idx = list(np.ndindex(self.rows,self.cols))
        xy = project([(PITCH*(c+.5)-.5,PITCH*(r+.5)-.5) for r,c in idx], self.inverse)
        return [dict(row=r,col=c,xy=p.tolist(),neighbors=[
                (r+i,c+j) for i,j in DIRS if 0<=r+i<self.rows and 0<=c+j<self.cols])
                for (r,c),p in zip(idx,xy)]


def ink(gray):
    return cv.adaptiveThreshold(cv.GaussianBlur(gray,(3,3),0),255,
            cv.ADAPTIVE_THRESH_GAUSSIAN_C,cv.THRESH_BINARY_INV,31,9)


def clean_rules(bw: np.ndarray, *, simultaneous: bool = False) -> np.ndarray:
    """Remove long internal rulings and remnants of the outside border."""
    h, w = bw.shape
    horizontal = cv.morphologyEx(bw, cv.MORPH_OPEN, np.ones((1, w // 4), np.uint8))
    # Recognition uses the original sequential removal on its own warp.
    src = bw if simultaneous else cv.subtract(bw, cv.dilate(horizontal, None))
    vertical = cv.morphologyEx(src, cv.MORPH_OPEN, np.ones((h // 4, 1), np.uint8))
    if simultaneous:
        vertical = cv.bitwise_or(horizontal, vertical)
    return cv.subtract(src, cv.dilate(vertical, None))


@dataclass(frozen=True)
class Axis:
    count: int
    response: float
    lead: float
    phase: float

    @property
    def reliable(self) -> bool:
        return self.response >= MIN_RESPONSE and self.lead >= MIN_LEAD


def periodic(
    profile: np.ndarray, low: int, high: int, trace: Trace | None = None, name: str = ""
) -> Axis:
    """Score each cell count by its centered first harmonic, normalized by ink."""
    # A cell center is half a cycle from a boundary. Its coefficient is
    # negative real, while rules and even harmonics have the opposite sign.
    spectrum = np.fft.rfft(profile)[low : high + 1] / max(1, profile.sum())
    scores = -spectrum.real
    best = int(scores.argmax())
    runner_up = np.partition(scores, -2)[-2]
    axis = Axis(
        low + best,
        float(scores[best]),
        float(scores[best] - runner_up),
        float(np.angle(-spectrum[best]) / (2 * np.pi)),
    )
    if trace:
        trace("axis", name=name, profile=profile, low=low, spectrum=spectrum, result=axis)
    return axis


def frame_support(gray: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Fraction of normal scans crossing a dark stroke on each side.

    A single intensity step (e.g. a shadow) can close a contour, but lacks
    the two brighter flanks of a printed rule. Skip the corner junctions.
    """
    edge = np.roll(q, -1, axis=0) - q
    lengths = np.linalg.norm(edge, axis=1)
    normal = np.stack([-edge[:, 1], edge[:, 0]], axis=1) / lengths[:, None]
    along = np.linspace(0.08, 0.92, 32, dtype=np.float32)
    centers = q[:, None, :] + along[None, :, None] * edge[:, None, :]
    radius = np.clip(lengths.min() * 0.035, 7, 18)
    offsets = np.linspace(-radius, radius, 31, dtype=np.float32)
    xy = centers[:, :, None, :] + offsets[None, None, :, None] * normal[:, None, None, :]
    scans = cv.remap(
        gray,
        xy.reshape(-1, 31, 2),
        None,
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_CONSTANT,
        borderValue=255,
    ).reshape(4, -1, 31)
    flanks = np.minimum(scans[:, :, :5].max(2), scans[:, :, -5:].max(2))
    trough = scans[:, :, 5:-5].min(2)
    return np.mean(flanks.astype(np.int16) - trough >= 10, axis=1)


def inspect(gray: np.ndarray, q: np.ndarray, trace: Trace | None = None) -> Grid | None:
    """Estimate dimensions in normalized coordinates. Retain the source corners."""
    n = PATCH_SIZE
    H = cv.getPerspectiveTransform(q, rect(n, n))
    patch = cv.warpPerspective(gray, H, (n, n))
    binary = ink(patch)
    if trace:
        trace("patch", q=q, patch=patch, binary=binary)

    # Open both directions before erasing crossings. This keeps vertical
    # lines intact while measuring them even on densely ruled grids.
    bw = clean_rules(binary, simultaneous=True)
    bw[:BORDER_TRIM] = bw[-BORDER_TRIM:] = 0
    bw[:, :BORDER_TRIM] = bw[:, -BORDER_TRIM:] = 0
    if trace:
        trace("mask", cleaned=bw)
    y = periodic(
        cv.reduce(bw, 1, cv.REDUCE_SUM, dtype=cv.CV_32S).ravel(),
        MIN_GRID_ROWS,
        MAX_GRID_ROWS,
        trace,
        "rows",
    )
    x = periodic(
        cv.reduce(bw, 0, cv.REDUCE_SUM, dtype=cv.CV_32S).ravel(),
        MIN_GRID_COLS,
        MAX_GRID_COLS,
        trace,
        "cols",
    )
    if not (x.reliable and y.reliable):
        if trace:
            trace("reject", reason="weak or ambiguous periodicity")
        return None
    # The square patch samples the longer lattice more coarsely. Allow a
    # displacement of 1/16 of the geometric mean pitch on that axis, keeping
    # the same fractional minimum on the short axis.
    ratio = (x.count / y.count) ** 0.5
    if abs(x.phase) > BASE_PHASE_LIMIT * max(1.0, ratio) or abs(y.phase) > BASE_PHASE_LIMIT * max(
        1.0, 1 / ratio
    ):
        if trace:
            trace("reject", reason="off-center periodic ink")
        return None
    counts = cv.resize(bw, (x.count, y.count), interpolation=cv.INTER_AREA) / 255.0
    valid = float(np.mean((counts > 0.024) & (counts < 0.51)))
    if valid < MIN_FILL:
        if trace:
            trace("reject", reason="insufficient populated cells", fill=valid)
        return None
    support = frame_support(gray, q)
    if support.min() < 0.25:
        if trace:
            trace("reject", reason="missing border stroke", support=support)
        return None
    score = x.response + y.response + valid
    if trace:
        trace("accept", score=score, fill=valid, rows=y.count, cols=x.count, support=support)
    return Grid(q, y.count, x.count, score)


def detect(gray: np.ndarray, *, trace: Trace | None = None) -> Grid | None:
    """Prefer a verified printed frame. Only try a glyph lattice if none passes."""
    scale = min(1.0, 800 / max(gray.shape))
    small = cv.resize(gray, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    h, w = small.shape
    masks = [ink(small), cv.threshold(small, 0, 255, cv.THRESH_BINARY_INV | cv.THRESH_OTSU)[1]]
    quads = []
    seen = []
    for label, mask in zip(("adaptive", "otsu"), masks):
        contours = cv.findContours(mask, cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE)[-2]
        if trace:
            trace("contours", label=label, mask=mask, contours=contours)
        for contour in contours:
            if cv.contourArea(contour) < 0.023 * w * h:
                if trace:
                    trace("skip", reason="small contour")
                continue
            poly = cv.approxPolyDP(contour, 0.02 * cv.arcLength(contour, True), True)
            if len(poly) != 4 or not cv.isContourConvex(poly):
                if trace:
                    trace("skip", reason="not a convex quadrilateral")
                continue
            q = (ordered(poly) + 0.5) / scale - 0.5
            side = np.linalg.norm(q - np.roll(q, 1, axis=0), axis=1)
            if min(side) < 100 or max(side) > MAX_ASPECT * min(side):
                if trace:
                    trace("skip", reason="side length or aspect")
                continue
            if any(np.max(abs(q - prev)) < 1.6 for prev in seen):
                if trace:
                    trace("skip", reason="duplicate")
                continue
            seen.append(q.copy())
            win = int(np.clip(min(side) * 0.006, 2, 7))
            refined = cv.cornerSubPix(
                gray,
                q.copy(),
                (win, win),
                (-1, -1),
                (cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 25, 0.03),
            )
            if np.max(abs(refined - q)) < win * 1.5:
                q = refined
            quads.append((cv.contourArea(q), seen[-1], q))

    # Inner cell blocks can have stronger periodicity than the complete frame.
    # Inspect large quads first, pruning only after a supported frame exists.
    result = None
    min_area = 0.0
    for area, original, q in sorted(quads, key=lambda quad: -quad[0]):
        if trace:
            trace("candidate", original=original, refined=q)
        if area < min_area:
            if trace:
                trace("reject", reason="less than half the supported frame area")
            continue
        grid = inspect(gray, q, trace)
        if grid is not None and (result is None or grid.score > result.score):
            if result is None:
                min_area = 0.5 * area
            result = grid
    if result is None:
        bounds = MIN_GRID_ROWS, MAX_GRID_ROWS, MIN_GRID_COLS, MAX_GRID_COLS
        fit = borderless.fit(masks[0], bounds, trace)
        if fit is not None:
            result = Grid((fit.corners + .5) / scale - .5, fit.rows, fit.cols, fit.confidence)
    if trace:
        trace("finish", grid=result)
    return result
