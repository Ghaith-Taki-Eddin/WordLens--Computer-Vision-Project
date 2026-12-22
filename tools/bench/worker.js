"use strict";
// A single Node process amortizes template initialization and IPC setup.
const path = require("node:path");
const readline = require("node:readline");
const dir = path.resolve(__dirname, "../../android");
const sharp = require(require.resolve("sharp", { paths: [dir] }));
const assets = dir + "/app/src/main/assets/";
const L = require(assets + "vision.js");
require(assets + "tracking.js");
let tracker,
  reads = 0;
const originalSolve = L.solve;
L.solve = (...args) => {
  reads++;
  return originalSolve(...args);
};

function paths(results, uncertain = false) {
  return Object.fromEntries(
    results.filter((x) => !!x.uncertain === uncertain && x.paths.length).map((x) => [x.word, x.paths]),
  );
}
function run(req) {
  if (req.op === "ready") return { ready: true };
  if (req.op === "search") {
    const cells = [...req.board.join("")].map((ch) => ({ ch }));
    const start = performance.now();
    const results = (req.free ? L.freePaths : L.straight)(
      cells,
      req.board.length,
      req.board[0].length,
      req.words,
      false,
    );
    return { ms: performance.now() - start, exact: paths(results) };
  }
  const im = { w: req.w, h: req.h, p: new Uint8Array(Buffer.from(req.pixels, "base64")) };
  const config = { words: req.words, lang: req.lang, tolerant: req.tolerant, free: false };
  const still = req.op === "still";
  if (req.op !== "next") {
    tracker = new L.Tracker();
    reads = 0;
  }
  let grid,
    result,
    detect_ms = null,
    read_ms = null;
  const start = performance.now();
  if (still) {
    grid = L.detect(im);
    const mid = performance.now();
    detect_ms = mid - start;
    if (grid) {
      result = L.solve(im, config, grid);
      read_ms = performance.now() - mid;
    }
  } else result = tracker.process(im, config);
  const ms = performance.now() - start;
  const board = [];
  if (result) {
    for (let i = 0; i < result.rows; i++)
      board.push(
        result.cells
          .slice(i * result.cols, (i + 1) * result.cols)
          .map((x) => x.ch)
          .join(""),
      );
  }
  return {
    ms,
    detect_ms,
    read_ms,
    board,
    rows: result?.rows || 0,
    cols: result?.cols || 0,
    q: result?.q || [],
    pose: result?.q || [],
    reads,
    searches: reads,
    state: still ? (result ? "TRACK" : "SEARCH") : tracker.state,
    exact: paths(result?.results || []),
    uncertain: paths(result?.results || [], true),
    covered: [...tracker.covered],
    scores: still ? result?.cells.map((v) => v.score) : undefined,
    top: still ? result?.cells.map((v) => v.top.map((t) => [t.ch, t.score])) : undefined,
    dots: still ? result?.cells.map((v) => v.dots) : undefined,
  };
}
(async () => {
  for (const lang of ["en", "ar"]) {
    const { data, info } = await sharp(assets + lang + ".png")
      .greyscale()
      .raw()
      .toBuffer({ resolveWithObject: true });
    L.install(lang, { p: new Uint8Array(data), w: info.width, h: info.height });
  }
  for await (const line of readline.createInterface({ input: process.stdin })) {
    try {
      console.log(JSON.stringify(run(JSON.parse(line))));
    } catch (err) {
      console.log(JSON.stringify({ error: String(err.stack) }));
    }
  }
})();
