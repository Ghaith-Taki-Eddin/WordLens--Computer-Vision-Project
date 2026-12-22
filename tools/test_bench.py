"""Invariants for the evaluator itself. Executed by the unified command."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.extend(map(str, [ROOT / "desktop", ROOT / "desktop/tests"]))
from bench.data import DIMS, layout, normalized, oracle, references, verify
from bench.motion import frames
from bench.scoring import evaluate, position, score_paths, timing


class BenchmarkTests(unittest.TestCase):
    def test_baseline(self):
        baseline = json.loads((ROOT / "tools/bench/phase0.json").read_text())
        for key, cells, paths in [("desktop", 2671, 177), ("android", 2694, 179)]:
            data = baseline[key]
            self.assertEqual(len(data), 64)
            self.assertEqual(sum(r[2] for r in data.values()), cells)
            self.assertEqual(sum(r[3] for r in data.values()), paths)
            self.assertEqual(sum(data[c["id"]][:2] == [c["rows"], c["cols"]] for c in references()), 18)

    def test_isolation(self):
        class Probe:
            name = "probe"

            def process(self, pixels, lang, words, **options):
                self.inputs = (pixels.shape, lang, words, options)
                return dict(
                    rows=0,
                    cols=0,
                    board=[],
                    ms=0,
                    read_ms=None,
                    detect_ms=0,
                    q=[],
                    exact={},
                    uncertain={},
                )

        e = Probe()
        case = next(references())
        with patch("bench.scoring.save_image"):
            row = evaluate(Path("."), e, case, np.zeros((8, 9, 3), np.uint8), "reference")
        self.assertEqual(e.inputs, ((8, 9, 3), case["lang"], case["words"], {"tolerant": False}))
        self.assertEqual(row["fn"], len(case["words"]))
        self.assertEqual(row["category"], "detection")

    def test_layout_integrity(self):
        with patch("bench.data.font_files", return_value=[Path("Test.ttf")]):
            boards = set()
            for split in ("development", "validation"):
                for lang in ("ar", "en"):
                    for i, (r, c) in enumerate(DIMS):
                        args = (501, split, i, lang, Path("."))
                        item = layout(*args)
                        self.assertEqual(item, layout(*args))
                        verify(item)
                        self.assertEqual((r, c), (item["rows"], item["cols"]))
                        self.assertNotIn(tuple(item["truth"]), boards)
                        boards.add(tuple(item["truth"]))
            item["expected"] = {}
            with self.assertRaises(ValueError):
                verify(item)

    def test_repeated_queries_and_paths(self):
        hits = oracle(["ABABA"], ["ABA", "ABA"])
        self.assertEqual(len(normalized(hits)), 2)
        self.assertEqual(score_paths(hits, hits)["f1"], 1)
        self.assertEqual(score_paths(hits, hits, False)["tp"], 0)
        self.assertEqual(score_paths(hits, {"ABA": [[0, 1, 2], [0, 1, 2]]})["fp"], 1)
        self.assertEqual(score_paths({}, {})["recall"], None)

    def test_labels_and_timing(self):
        zones = [position(i, 5, 10) for i in range(50)]
        self.assertEqual([zones.count(k) for k in ("corner", "edge", "interior")], [4, 22, 24])
        self.assertEqual(timing([None, 1, 2, 3])["p95"], 2.9)

    def test_geometry(self):
        for name in ("distance", "perspective", "rotation"):
            for _, im, _, q, _, _ in frames(name):
                self.assertEqual(im.shape, (640, 640, 3))
                self.assertEqual(q.shape, (4, 2))
                self.assertTrue(np.isfinite(q).all())
