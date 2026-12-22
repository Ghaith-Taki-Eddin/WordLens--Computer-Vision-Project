"""Comparison snapshots and local self-contained viewer."""

import json
from pathlib import Path

from .scoring import write_csv

BASE = Path(__file__).parent


def identity(r):
    return r["engine"] + "/" + r["id"]


def comparisons(out, report, selected):
    refs = {}
    previous = sorted(p for p in out.parent.glob("*/results.json") if p.parent.name < out.name)
    if previous:
        refs["previous"] = previous[-1]
    if selected:
        path = Path(selected)
        refs["selected"] = path / "results.json" if path.is_dir() else path
    report["comparisons"] = {}
    diffs = []
    for label, path in refs.items():
        old = json.loads(path.read_text())
        index = {identity(r): r for r in old["rows"]}
        matches = {}
        for r in report["rows"]:
            key = identity(r)
            prior = index.get(key)
            if not prior or any(
                prior.get(k) != r.get(k) for k in ("truth", "pixels", "words", "expected", "suite")
            ):
                continue
            fields = (
                "detected_rows",
                "detected_cols",
                "correct",
                "tp",
                "fp",
                "ms",
                "aligned",
                "category",
            )
            matches[key] = {k: prior[k] for k in fields}
            diffs.append(
                dict(
                    source=label,
                    key=key,
                    **{k: r[k] - prior[k] for k in ("correct", "tp", "fp", "ms", "aligned")},
                )
            )
        old_videos = {identity(v): v for v in old["videos"]}
        motion = {}
        for v in report["videos"]:
            prior = old_videos.get(identity(v))
            if prior and prior["frames"] == v["frames"]:
                motion[identity(v)] = {
                    k: [prior[k], v[k]]
                    for k in (
                        "tracking_rate",
                        "stale_frames",
                        "drift_px",
                        "reads",
                        "searches",
                        "acquisition_ms",
                        "reacquisition_ms",
                    )
                }
        search = {
            e: [old["search"][e]["reference_hits"], s["reference_hits"]]
            for e, s in report["search"].items()
            if s and old["search"].get(e)
        }
        report["comparisons"][label] = dict(
            date=old["metadata"]["date"], matches=matches, tracking=motion, standalone_hits=search
        )
    write_csv(out / "comparison.csv", diffs)


def dashboard(out, report):
    view = dict(report)
    view["rows"] = [
        {k: v for k, v in r.items() if k not in ("centers", "dots", "scores")} for r in report["rows"]
    ]
    data = json.dumps(view, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = (BASE / "dashboard.html").read_text().replace("BENCHMARK_DATA", data)
    (out / "index.html").write_text(html, encoding="utf-8")
