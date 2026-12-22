"""Write actual, per-candidate detector intermediates to a fresh local folder."""

import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desktop"))
from ar_wordsearch.grid import PITCH, detect, project


def save(path: Path, image: np.ndarray) -> None:
    if not cv.imwrite(str(path), image):
        raise OSError(f"Cannot write {path}")


def plot(path: Path, samples: np.ndarray, start: int = 0) -> None:
    """Plot signed samples against a zero line. Exact values are in CSV."""
    canvas = np.full((220, 800, 3), 255, np.uint8)
    peak = max(float(np.max(np.abs(samples))), 1e-8)
    x = np.linspace(36, 764, len(samples))
    y = 100 - 84 * samples / peak
    cv.line(canvas, (20, 100), (780, 100), (185, 185, 185))
    cv.polylines(canvas, [np.int32(np.column_stack((x, y)))], False, (150, 100, 0), 2, cv.LINE_AA)
    for i in range(0, len(samples), max(1, len(samples) // 12)):
        cv.putText(canvas, str(start + i), (int(x[i]) - 8, 208), 0, 0.45, (30, 30, 30))
    save(path, canvas)


class TraceWriter:
    def __init__(self, path: Path, image: np.ndarray):
        self.path = path
        self.image = image
        self.quads = image.copy()
        self.candidates = []
        self.skipped = Counter()
        self.stats = {}
        self.plain_data = None
        self.masks = {}
        self.evaluated = 0

    def __call__(self, event: str, **data) -> None:
        if event.startswith("plain_"):
            self.plain(event, data)
        elif event == "contours":
            self.source = data["label"]
            base = self.path / self.source
            save(base.with_suffix(".png"), data["mask"])
            contours = cv.cvtColor(data["mask"], cv.COLOR_GRAY2BGR)
            cv.drawContours(contours, data["contours"], -1, (0, 170, 255), 1)
            save(self.path / f"{self.source}_contours.png", contours)
            self.masks[self.source] = len(data["contours"])
        elif event == "skip":
            self.skipped[self.source + "/" + data["reason"]] += 1
        elif event == "candidate":
            self.current = {key: value.tolist() for key, value in data.items()}
            self.candidates.append(self.current)
            self.folder = self.path / f"quad-{len(self.candidates):03}"
            cv.polylines(self.quads, [np.int32(data["refined"])], True, (0, 100, 255), 2)
        elif event == "patch":
            self.evaluated += 1
            self.folder.mkdir()
            for key in ("patch", "binary"):
                save(self.folder / f"{key}.png", data[key])
        elif event == "mask":
            save(self.folder / "cleaned.png", data["cleaned"])
        elif event == "axis":
            self.axis(**data)
        elif event in ("reject", "accept"):
            self.current.update(status=event, **data)
        elif event == "finish":
            self.finish(data["grid"])

    def axis(self, name, profile, low, spectrum, result):
        self.current[name + "_peak"] = asdict(result)
        np.savetxt(
            self.folder / f"{name}_profile.csv", profile, fmt="%d", header="ink_sum", comments=""
        )
        plot(self.folder / f"{name}_profile.png", profile)
        plot(self.folder / f"{name}_scores.png", -spectrum.real, low)
        with (self.folder / f"{name}_spectrum.csv").open("w", newline="") as stream:
            out = csv.writer(stream)
            out.writerow(
                ["count", "normalized_real", "normalized_imag", "magnitude", "center_score"]
            )
            for i, z in enumerate(spectrum, low):
                out.writerow([i, z.real, z.imag, abs(z), -z.real])

    def plain(self, event, data):
        """Draw measured reduced-mask features separately from source-space output."""
        if event == "plain_start":
            self.plain_data = {"fits": [], "coordinate_space": "reduced adaptive mask"}
            self.base = cv.resize(self.image, data["mask"].shape[::-1], interpolation=cv.INTER_AREA)
            save(self.path / "plain_binary.png", data["mask"])
        elif event == "plain_components":
            self.components(data)
        elif event == "plain_neighbors":
            self.neighbors(data)
        elif event == "plain_candidate":
            self.plain_data["fits"].append(data)
            if "corners" in data:
                overlay = self.base.copy()
                accepted = set(data["inliers"])
                for i, pt in enumerate(self.points):
                    color = (90, 170, 0) if i in accepted else (0, 40, 230)
                    cv.circle(overlay, tuple(pt), 4, color, 2, cv.LINE_AA)
                cv.polylines(overlay, [np.int32(data["corners"])], True, (210, 100, 0), 2)
                save(self.path / f"plain-fit-{len(self.plain_data['fits']):02}.png", overlay)
        elif event == "plain_reject":
            self.plain_data["reason"] = data["reason"]

    def components(self, data):
        boxes = data["boxes"]
        body = set(data["body"])
        pairs = {int(i): int(j) for i, j in data["links"]}
        self.points = np.rint(data["centers"]).astype(np.int32)
        self.plain_data.update(
            body_count=len(body),
            components=len(boxes),
            grouped_marks=len(pairs),
            scale=data.get("scale"),
            centers=data["centers"],
            body_indices=data["body"],
        )
        all_view, glyph_view, rest, group = (self.base.copy() for _ in range(4))
        mid = np.int32(boxes[:, :2] + boxes[:, 2:4] / 2)
        with (self.path / "components.csv").open("w", newline="") as stream:
            out = csv.writer(stream)
            out.writerow(
                [
                    "id",
                    "x",
                    "y",
                    "width",
                    "height",
                    "area",
                    "centroid_x",
                    "centroid_y",
                    "kind",
                    "attached_to",
                ]
            )
            for i, (x, y, w, h, area) in enumerate(np.int32(boxes)):
                kind = "body" if i in body else "mark" if i in pairs else "excluded"
                color = {"body": (60, 162, 0), "mark": (235, 105, 0), "excluded": (0, 40, 230)}[
                    kind
                ]
                out.writerow([i, x, y, w, h, area, *data["centroids"][i], kind, pairs.get(i, "")])
                for img in (all_view, rest if kind == "excluded" else glyph_view):
                    cv.rectangle(img, (x, y), (x + w - 1, y + h - 1), color, 1)
                if i in pairs:
                    cv.line(group, tuple(mid[i]), tuple(mid[pairs[i]]), color, 2, cv.LINE_AA)
                    cv.circle(group, tuple(mid[i]), 3, (0, 100, 240), -1)
        for pt in self.points:
            cv.circle(group, tuple(pt), 3, (35, 170, 0), -1, cv.LINE_AA)
        for name, img in zip(
            ("components", "glyphs", "excluded", "grouped-centers"),
            (all_view, glyph_view, rest, group),
        ):
            save(self.path / (name + ".png"), img)

    def neighbors(self, data):
        theta = data["angle"]
        self.plain_data.update(angle_degrees=float(np.degrees(theta)), pitch_xy=data["pitch"])
        plot(self.path / "direction-votes.png", data["histogram"])
        overlay = self.base.copy()
        with (self.path / "neighbors.csv").open("w", newline="") as stream:
            out = csv.writer(stream)
            out.writerow(["source", "target", "axis", "distance_px"])
            for k, edges in enumerate(data["edges"][:2]):
                lengths = data["distances"][k, edges >= 0]
                if len(lengths):
                    plot(
                        self.path / f"spacing-{k}.png",
                        np.histogram(lengths, bins=np.arange(int(lengths.max()) + 3))[0],
                    )
                for i, j in enumerate(edges):
                    if j >= 0:
                        out.writerow([i, j, k, data["distances"][k, i]])
                        cv.line(
                            overlay,
                            tuple(self.points[i]),
                            tuple(self.points[j]),
                            [(180, 100, 0), (0, 155, 90)][k],
                            1,
                            cv.LINE_AA,
                        )
        save(self.path / "neighbors.png", overlay)

    def lattice(self, g, centers):
        overlay = self.image.copy()
        p = np.float32(centers).reshape(g.rows, g.cols, 2)
        for lines, color in [(p, (205, 110, 0)), (p.transpose(1, 0, 2), (5, 155, 90))]:
            for line in lines:
                cv.polylines(overlay, [np.int32(np.rint(line))], False, color, 2, cv.LINE_AA)
        for pt in p.reshape(-1, 2):
            cv.circle(overlay, tuple(np.rint(pt).astype(int)), 3, (0, 60, 230), -1, cv.LINE_AA)
        cv.polylines(overlay, [np.int32(g.q)], True, (140, 45, 165), 3, cv.LINE_AA)
        save(self.path / "lattice.png", overlay)

    def finish(self, g):
        save(self.path / "candidates.png", self.quads)
        final = None
        if g is not None:
            cells = g.cells()
            final = {
                "rows": g.rows,
                "cols": g.cols,
                "score": g.score,
                "corners": g.q,
                "H": g.H,
                "inverse": g.inverse,
                "centers": [c["xy"] for c in cells],
            }
            if self.plain_data is not None:
                self.lattice(g, final["centers"])
            view = self.image.copy()
            cv.polylines(view, [np.int32(g.q)], True, (40, 190, 30), 3)
            save(self.path / "selected.png", view)
            save(self.path / "rectified.png", g.warp(self.image))
            w, h = g.size
            for i in range(1, g.rows):
                y = i * PITCH - 0.5
                self.line(view, [(0, y), (w - 1, y)], g.inverse)
            for i in range(1, g.cols):
                x = i * PITCH - 0.5
                self.line(view, [(x, 0), (x, h - 1)], g.inverse)
            for p in final["centers"]:
                cv.circle(view, tuple(np.rint(p).astype(int)), 2, (0, 0, 230), -1)
            save(self.path / "cells.png", view)
        self.stats = {
            "contours": self.masks,
            "skipped": self.skipped,
            "candidates": self.candidates,
            "evaluated": self.evaluated,
            "selected": final,
            "borderless": self.plain_data,
            "reason": None if g else "No supported grid. See candidate and borderless reasons.",
        }
        (self.path / "trace.json").write_text(
            json.dumps(self.stats, indent=2, default=lambda a: a.tolist())
        )

    @staticmethod
    def line(view, points, inverse):
        a, b = np.rint(project(points, inverse)).astype(int)
        cv.line(view, tuple(a), tuple(b), (210, 115, 0), 1, cv.LINE_AA)


def export(source: Path, path: Path) -> None:
    image = cv.imread(str(source))
    if image is None:
        raise ValueError(f"Cannot read image {source}")
    path.mkdir(parents=True, exist_ok=False)
    gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
    save(path / "original.png", image)
    save(path / "gray.png", gray)
    detect(gray, trace=TraceWriter(path, image))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--out", type=Path, help="New folder. Existing folders are protected.")
    args = parser.parse_args()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    output = args.out or ROOT / "benchmarks/runs" / f"grid-{stamp}"
    try:
        export(args.image, output)
    except (ValueError, OSError, cv.error) as error:
        parser.error(str(error))
    print(output / "trace.json")
