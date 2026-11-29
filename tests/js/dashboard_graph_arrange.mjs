// node dashboard_graph_arrange.mjs <assets/dashboard directory> <request.json>
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const [assets, requestPath] = process.argv.slice(2);
const load = (rel) => import(pathToFileURL(path.join(assets, rel)).href);
const A = await load("views/graph/arrange.js");
const request = JSON.parse(readFileSync(requestPath, "utf8"));
let out;
switch (request.op) {
  case "choose": {
    const { options, measurements, fallback } = request;
    const calls = [];
    const measure = (W) => {
      calls.push(W);
      return measurements[W] ?? fallback;
    };
    out = { choice: A.chooseWidth({ ...options, measure }), calls };
    break;
  }
  case "layout": {
    const { document, options } = request;
    const L = await load("views/graph/layout.js");
    const layoutAt = (width) => L.layout(document.scopes, document.cleanup, { mode: "nest", range: "now", width }, {});
    const measured = new Map();
    const calls = [];
    const geometry = ({ width, height, nodes }) => ({ width, height, nodes });
    const measure = (W) => {
      calls.push(W);
      const layout = layoutAt(W);
      measured.set(W, geometry(layout));
      return { width: layout.width, height: layout.height, key: A.wrapsKey(layout.wraps) };
    };
    const before = layoutAt(options.current);
    const choice = A.chooseWidth({ ...options, area: before.width * before.height, measure });
    out = {
      choice,
      baseline: geometry(before),
      measured: measured.get(choice.width),
      repeated: geometry(layoutAt(choice.width)),
      calls,
    };
    break;
  }
  case "scale":
    out = A.scaleOf(request.size, request.view, request.maxScale);
    break;
  case "keep":
    out = request.comparisons.map(([before, after]) => A.keepCurrent(before, after));
    break;
  case "keepsPlan":
    {
      const num = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v === "NaN" ? NaN : v]));
      out = request.cases.map(([view, now]) => A.keepsPlan(num(view), num(now)));
    }
    break;
  case "slack":
    out = A.ARRANGE.heightSlack;
    break;
  case "key":
    out = request.maps.map((entries) => A.wrapsKey(new Map(entries)));
    break;
}
console.log(JSON.stringify(out));
