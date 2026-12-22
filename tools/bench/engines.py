"""Production entry points behind pixel-only adapters. Search is a separate API."""

import base64
import json
import subprocess
from pathlib import Path
from time import perf_counter

import cv2 as cv
import numpy as np
from ar_wordsearch.engine import Engine
from ar_wordsearch.paths import free_paths
from ar_wordsearch.search import find

ROOT = Path(__file__).resolve().parents[2]


def paths(found, width, status="exact"):
    return {
        word: [[int(i * width + j) for i, j in p["cells"]] for p in entry["paths"]]
        for word, entry in found.items()
        if entry["status"] == status
    }


class Desktop:
    name = "desktop"

    def search(self, board, words, free=False):
        start = perf_counter()
        result = (free_paths if free else find)(board, words)
        ms = 1000 * (perf_counter() - start)
        return paths(result, len(board[0])), ms

    def process(self, image, lang, words, mode="still", tolerant=False):
        if mode != "next":
            self.e = Engine(words, lang=lang)
        e = self.e
        start = perf_counter()
        e.process(image, still=mode == "still")
        ms = (perf_counter() - start) * 1000
        g = e.grid
        cols = g.cols if g else 0
        active = e.state == "TRACK" and not e.changed
        data = dict(
            ms=ms,
            detect_ms=e.times.get("detect"),
            read_ms=e.times.get("read"),
            state=e.state,
            rows=g.rows if g else 0,
            cols=cols,
            board=e.board,
            q=g.q.tolist() if g else [],
            pose=e.pose.tolist() if active else [],
            exact=paths(e.found, cols) if active else {},
            uncertain=paths(e.found, cols, "uncertain") if active else {},
            covered=np.flatnonzero(e.covered).tolist() if active else [],
            reads=e.reads,
            searches=e.searches,
        )
        if active and mode == "still":
            cells = e.report()["cells"]
            data.update(
                scores=[c["confidence"] for c in cells],
                dots=[c.get("last_frame_signed_dots") for c in cells],
                top=[c["top3"] for c in cells],
            )
        return data


class Android:
    name = "android"

    def __init__(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("worker.js"))],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        self.call(op="ready")

    def call(self, **request):
        self.proc.stdin.write(json.dumps(request) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Node engine exited. Check Node 22+ and android/node_modules/sharp.")
        result = json.loads(line)
        if "error" in result:
            raise RuntimeError(result["error"])
        return result

    def process(self, image, lang, words, mode="still", tolerant=False):
        gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
        return self.call(
            op=mode,
            lang=lang,
            words=words,
            tolerant=tolerant,
            w=gray.shape[1],
            h=gray.shape[0],
            pixels=base64.b64encode(gray).decode("ascii"),
        )

    def search(self, board, words, free=False):
        r = self.call(op="search", board=board, words=words, free=free)
        return r["exact"], r["ms"]

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=10)
        self.proc.stdout.close()
