// node dashboard_allgraph_arrange.mjs <assets/dashboard directory> <request.json>
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const [assets, requestPath] = process.argv.slice(2);
const load = (rel) => import(pathToFileURL(path.join(assets, rel)).href);
const { bodyWidth, compose } = await load("views/allgraph/compose.js");
const arrange = await load("views/allgraph/arrange.js");
const { scaleOf, wrapsKey } = await load("views/graph/arrange.js");
const { layout } = await load("views/graph/layout.js");

if (requestPath === "--seeded") {
  verifySeededTrees();
  process.exit(0);
}

const { repos, sizes, options, view, documents = {}, prev, dimensions } = JSON.parse(readFileSync(requestPath, "utf8"));

const describe = ({ frames, order, width, height, rows }) => ({
  frames: Object.fromEntries(frames), order, width, height, rows, scale: scaleOf({ width, height }, view),
});
const depths = compose(repos, sizes, options).frames;
const calls = {};
const graphs = {};
const layoutAt = (doc, width) => layout(doc.scopes, doc.cleanup, { mode: "nest", range: options.range, width }, {});
const withLayout = (size, { width, height }) => ({ ...size, w: width, h: height });

for (const [key, doc] of Object.entries(documents)) {
  const current = bodyWidth(options.width, depths.get(key).depth);
  sizes[key] = withLayout(sizes[key], layoutAt(doc, current));
  calls[key] = [];
  graphs[key] = {
    current,
    measure(width) {
      calls[key].push(width);
      const result = layoutAt(doc, width);
      return { width: result.width, height: result.height, key: wrapsKey(result.wraps) };
    },
  };
}

if (dimensions) {
  for (const [key, { current, narrow, wide, threshold }] of Object.entries(dimensions)) {
    graphs[key] = { current, measure: (width) => width < threshold ? narrow : wide };
  }
  const input = { repos, sizes, options, graphs, view, prev };
  const plan = arrange.planArrange(input);
  const base = arrange.planArrangeBase(input);
  console.log(JSON.stringify({ plan, base }));
  process.exit(0);
}

const baseline = compose(repos, sizes, options);
const plan = arrange.planArrangeBase({ repos, sizes, options, graphs, view, prev });
const selectedSizes = { ...sizes };
const wraps = {};
for (const [key, width] of Object.entries(plan.graph)) {
  const result = layoutAt(documents[key], width);
  selectedSizes[key] = withLayout(sizes[key], result);
  wraps[key] = wrapsKey(result.wraps);
}
const placed = compose(repos, selectedSizes, { ...options, plan });
console.log(JSON.stringify({ plan, calls, baseline: describe(baseline), placed: describe(placed), wraps }));

function verifySeededTrees() {
  const trials = 240;
  let seed = 693;
  const random = (n) => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return Math.floor((seed / 2 ** 32) * n);
  };
  for (let trial = 0; trial < trials; trial++) {
    const repos = [];
    const sizes = new Map();
    const graphs = {};
    const bands = {};
    const keep = [];
    let measures = 0;
    const view = { width: 300 + random(1700), height: 250 + random(1000) };
    const options = {
      width: view.width, range: trial % 2 ? "all" : "next", bands, keep,
      other: trial % 3 ? { w: random(1600), h: 56, ...(trial % 2 ? { wrap: { lead: 70, items: Array.from({ length: 1 + (trial % 9) }, (_, i) => [90 + 37 * i, 28]) } } : {}) } : null,
    };
    const addSiblings = (parent, depth) => {
      const siblings = 1 + random(5);
      for (let i = 0; i < siblings; i++) {
        const key = `example/r${repos.length}`;
        repos.push({ repository: key, parent });
        const status = ["ok", "ok", "ok", "loading", "failed"][random(5)];
        const shown = random(4) ? 5 : 0;
        const current = bodyWidth(view.width, depth);
        const narrow = 120 + random(250);
        const step = 60 + random(280);
        const tall = 270 + random(500);
        const short = 80 + random(180);
        const measure = (width) => {
          const fold = Math.max(0, Math.min(3, Math.floor((width - narrow) / step)));
          return { width: narrow + fold * step, height: tall - fold * short / 4, key: String(fold) };
        };
        const { width: w, height: h } = measure(current);
        sizes.set(key, { status, shown, scopes: 5, warns: random(3), w, h });
        if (status === "ok" && shown) {
          graphs[key] = { current, measure: (width) => { measures++; return measure(width); } };
        }
        if (random(3) === 0) {
          // iss-00704 T-04: half the bands carry their row in numbers and wrap at each candidate's contents
          bands[key] = { w: 150 + random(600), h: 48 };
          if (random(2)) bands[key].wrap = { lead: 59, items: Array.from({ length: 1 + random(8) }, () => [80 + random(300), 28 + 24 * random(2)]) };
        }
        if (random(4) === 0) keep.push(key);
        if (depth < trial % 4 && random(2) === 0) addSiblings(key, depth + 1);
      }
    };
    addSiblings(null, 0);
    const prev = trial % 5 ? undefined : { outer: view.width * 2, limits: {} };
    const input = { repos, sizes: trial % 2 ? sizes : Object.fromEntries(sizes), options, graphs, view, prev };
    const label = `seeded tree ${trial}`;
    const base = arrange.planArrangeBase(input);
    assert.equal(measures, base.counts.layouts, label);
    measures = 0;
    const plan = arrange.planArrange(input);
    assert.ok(plan.predicted.scale >= base.predicted.scale - 1e-9, label);
    assert.equal(plan.counts.layouts, measures, label);
    assert.equal(measures, base.counts.layouts, label);
    assert.deepEqual(arrange.planArrange(input), plan, label);

    const selectedSizes = new Map(sizes);
    for (const [key, width] of Object.entries(plan.graph)) {
      const result = graphs[key].measure(width);
      selectedSizes.set(key, { ...sizes.get(key), w: result.width, h: result.height });
      assert.equal(plan.wraps[key], result.key, label);
    }
    const plain = compose(repos, sizes, options);
    const placed = compose(repos, selectedSizes, { ...options, plan });
    const greedy = compose(repos, selectedSizes, { ...options, plan: { outer: plan.outer, limits: plan.limits } });
    assert.deepEqual(plan.breaks, greedy.rows, label);
    assert.deepEqual(placed, greedy, label);
    assert.deepEqual(Object.keys(plan.breaks), Object.keys(placed.rows), label);
    assert.deepEqual(placed.order, plain.order, label);
    assert.deepEqual(
      Object.fromEntries(Object.entries(placed.rows).map(([key, row]) => [key, row.ids])),
      Object.fromEntries(Object.entries(plain.rows).map(([key, row]) => [key, row.ids])),
      label,
    );
    for (const [key, frame] of placed.frames) assert.equal(frame.depth, plain.frames.get(key).depth, label);
    // iss-00704 T-04: the band's top, from which arrange measures a candidate, is the heading and warnings alone
    for (const frame of placed.frames.values()) assert.equal(frame.band.y1 - frame.y1, 40 + (frame.warn.y2 - frame.warn.y1), label);
    assert.equal(plan.predicted.width, placed.width, label);
    assert.equal(plan.predicted.height, placed.height, label);
    assert.equal(plan.predicted.scale, scaleOf(placed, view), label);
    const occupied = (placed.rows[""]?.ids ?? []).reduce((sum, key) => {
      const { x1, y1, x2, y2 } = placed.frames.get(key);
      return sum + (x2 - x1) * (y2 - y1);
    }, 0);
    assert.equal(plan.predicted.fill, occupied / (placed.width * placed.height), label);
  }
  console.log(JSON.stringify({ trials }));
}
