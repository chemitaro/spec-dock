import assert from "node:assert/strict";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [assets, name] = process.argv.slice(2);
const load = (file) => import(pathToFileURL(path.join(assets, file)).href);

const cases = {
  async level() {
    const { LITE, levelOf } = await load("views/allgraph/virtual.js");
    assert.deepEqual(LITE, { enter: 0.3, leave: 0.34 });
    assert.equal(levelOf(null, 0.299), "lite");
    assert.equal(levelOf(null, 0.3), "detail");
    assert.equal(levelOf(null, 0.33), "detail");
    assert.equal(levelOf("detail", 0.299), "lite");
    assert.equal(levelOf("detail", 0.3), "detail");
    assert.equal(levelOf("lite", 0.3), "lite");
    assert.equal(levelOf("lite", 0.339), "lite");
    assert.equal(levelOf("lite", 0.34), "detail");
  },
  async window() {
    const { covers, windowOf } = await load("views/allgraph/virtual.js");
    const win = windowOf({ x1: -40, y1: 50, x2: 60, y2: 90 });
    assert.deepEqual(win, { x1: -90, y1: 30, x2: 110, y2: 110 });
    assert.equal(covers(win, { x1: -90, y1: 30, x2: 110, y2: 110 }), true);
    assert.equal(covers(win, { x1: -89, y1: 31, x2: 109, y2: 109 }), true);
    assert.equal(covers(win, { x1: -91, y1: 30, x2: 110, y2: 110 }), false);
    assert.equal(covers(win, { x1: -90, y1: 30, x2: 110, y2: 111 }), false);
  },
  async rect() {
    const { nodeRect, meets } = await load("views/allgraph/virtual.js");
    const rect = nodeRect({ x: 100, y: -30 }, { x1: 3, y1: 4, x2: 17, y2: 24 });
    assert.deepEqual(rect, { x1: 103, y1: -26, x2: 117, y2: -6 });
    assert.equal(meets(rect, { x1: 116, y1: -7, x2: 124, y2: 0 }), true);
    assert.equal(meets(rect, { x1: 117, y1: -20, x2: 124, y2: 0 }), false);
    assert.equal(meets(rect, { x1: 110, y1: -6, x2: 124, y2: 0 }), false);
    assert.equal(meets(rect, { x1: 104, y1: -25, x2: 105, y2: -24 }), true);
    assert.equal(meets(rect, { x1: 104, y1: -25, x2: 104, y2: -24 }), false);
  },
  async pick() {
    const { pick } = await load("views/allgraph/virtual.js");
    const inside = { x1: 10, y1: 10, x2: 15, y2: 15 };
    const outside = { x1: 20, y1: 10, x2: 25, y2: 15 };
    const box = { id: "box", type: "box", ...inside };
    const frame = { id: "frame", type: "frame", ...inside };
    const pinnedFrame = { id: "pinned", type: "frame", ...outside };
    const treeFrame = { id: "tree-frame", type: "tframe", ...inside };
    const farBox = { id: "far", type: "box", ...outside };
    const farChip = { key: "far-group", ...outside };
    const chip = { key: "group", ...inside };
    const layout = { nodes: [box, frame, pinnedFrame, treeFrame, farBox], groups: [farChip, chip] };
    const base = { x: 100, y: -50 };
    const win = { x1: 105, y1: -45, x2: 120, y2: -30 };
    const pinned = new Set(["n:pinned", "c:far-group"]);

    assert.deepEqual(pick(layout, base, { win, level: "detail", pinned }), [
      { kind: "frame", key: "n:frame", n: frame, lite: false },
      { kind: "frame", key: "n:pinned", n: pinnedFrame, lite: false },
      { kind: "box", key: "n:box", n: box, lite: false },
      { kind: "box", key: "n:tree-frame", n: treeFrame, lite: false },
      { kind: "chip", key: "c:far-group", n: farChip, lite: false },
      { kind: "chip", key: "c:group", n: chip, lite: false },
    ]);
    assert.deepEqual(pick(layout, base, { win, level: "lite", pinned }), [
      { kind: "frame", key: "n:frame", n: frame, lite: true },
      { kind: "frame", key: "n:pinned", n: pinnedFrame, lite: false },
      { kind: "box", key: "n:box", n: box, lite: true },
      { kind: "box", key: "n:tree-frame", n: treeFrame, lite: true },
      { kind: "box", key: "n:far", n: farBox, lite: true },
      { kind: "chip", key: "c:far-group", n: farChip, lite: false },
      { kind: "chip", key: "c:group", n: chip, lite: true },
    ]);
  },
  async html() {
    const { liteBoxHtml, liteFrameHtml, liteChipHtml } = await load("views/allgraph/virtual.js");
    const n = { x1: -3, y1: 8, x2: 17, y2: 23 };
    const scope = { id: 'sc&"', title: '<a>\'s', state: "ready", kind: "initiative" };
    const style = 'style="left:-3px;top:8px;width:20px;height:15px"';
    const button = 'data-id="sc&amp;&quot;" role="button" tabindex="0" aria-label="sc&amp;&quot; &lt;a&gt;&#39;s"';
    const box = (cls) =>
      `<div class="gx-box is-lite${cls}" data-id="sc&amp;&quot;" data-st="ready" ` +
      `role="button" tabindex="0" aria-label="sc&amp;&quot; &lt;a&gt;&#39;s" ${style}></div>`;
    const frame = (cls) =>
      `<section class="gx-frame ${cls} is-lite" data-id="sc&amp;&quot;" data-st="ready" ${style}>` +
      `<div class="gx-fh" ${button}></div></section>`;
    assert.equal(liteBoxHtml(scope, { ...n, type: "box" }), box(""));
    assert.equal(liteBoxHtml(scope, { ...n, type: "tframe" }), box(" is-frame"));
    assert.equal(liteFrameHtml(scope, n), frame("gx-ini"));
    assert.equal(liteFrameHtml({ ...scope, kind: "epic" }, n), frame("gx-epic"));
    assert.equal(
      liteChipHtml({ ...n, key: 'g"&', ids: ["a<", "b'"] }),
      `<button type="button" class="gx-clean is-lite" data-clean="g&quot;&amp;" data-ids="a&lt; b&#39;" ${style} ` +
      'aria-label="片付けの候補 2件（押すと一覧）"></button>',
    );
  },
  async svg() {
    const { svg, svgMerged } = await load("views/graph/router.js");
    const route = (...pts) => ({ pts: pts.map(([x, y]) => ({ x, y })) });
    const routes = [
      route([0, 20], [80, 20]),
      route([10, 70], [40, 70], [40, 0], [90, 0]),
      route([0, 100], [80, 100]),
      route([0.25, 120], [80.75, 120]),
      route([0, 140], [80, 140]),
      route([0, 160], [80, 160]),
    ];
    const classes = ["is-wait is-p1", "is-off", "is-wait", "is-wait is-p1", "is-done", "is-wait"];
    const graph = { frames: [] };
    const full = svg(graph, routes, classes);
    assert.match(full, /class="cut is-view"/);

    const groups = /<g class="e ([^"]+)"><path class="ln" d="([^"]*)"\/><path class="ah" d="([^"]*)"\/><\/g>/g;
    const expected = new Map();
    for (const [, cls, line, arrow] of full.split('<g class="cuts">')[0].matchAll(groups)) {
      const [lines, arrows] = expected.get(cls) ?? [[], []];
      lines.push(line);
      arrows.push(arrow);
      expected.set(cls, [lines, arrows]);
    }
    assert.deepEqual([...expected.keys()], ["is-off", "is-wait", "is-done", "is-wait is-p1"]);

    const merged = svgMerged(graph, routes, classes);
    const splitD = (d) => d.split(/(?=M)/).map((part) => part.trim());
    const actual = [...merged.matchAll(groups)].map(([, cls, line, arrow]) => [cls, [splitD(line), splitD(arrow)]]);
    assert.deepEqual(actual, [...expected]);
    assert.equal(merged.replace(groups, ""), '<g class="lines"></g>');
    assert.equal(svgMerged(graph, [], []), '<g class="lines"></g>');
  },
};

await cases[name]();
