// node dashboard_allgraph_arrange.mjs <assets/dashboard directory> <request.json>
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const [assets, requestPath] = process.argv.slice(2);
const load = (rel) => import(pathToFileURL(path.join(assets, rel)).href);
const { bodyWidth, compose } = await load("views/allgraph/compose.js");
const { planArrange } = await load("views/allgraph/arrange.js");
const { scaleOf, wrapsKey } = await load("views/graph/arrange.js");
const { layout } = await load("views/graph/layout.js");
const { repos, sizes, options, view, documents, prev } = JSON.parse(readFileSync(requestPath, "utf8"));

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

const baseline = compose(repos, sizes, options);
const plan = planArrange({ repos, sizes, options, graphs, view, prev });
const selectedSizes = { ...sizes };
const wraps = {};
for (const [key, width] of Object.entries(plan.graph)) {
  const result = layoutAt(documents[key], width);
  selectedSizes[key] = withLayout(sizes[key], result);
  wraps[key] = wrapsKey(result.wraps);
}
const placed = compose(repos, selectedSizes, { ...options, plan });
console.log(JSON.stringify({ plan, calls, baseline: describe(baseline), placed: describe(placed), wraps }));
