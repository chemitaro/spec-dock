import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, install, json, settle } from "./fake_dom.mjs";

const examples = JSON.parse(readFileSync(0, "utf8"));
const { band } = examples;
const load = path => import(pathToFileURL(process.argv[2] + "/" + path).href);
const requests = [];
const page = install({ fetch: url => new Promise((resolve, reject) => requests.push({ url, resolve, reject })) });
const { parseRoute } = await load("core/route.js");
const { repository } = band.structure;
const route = parseRoute(`/r/${repository}/gantt?embed=1`);
assert.equal(route.view, "gantt");
assert.equal(route.embed, true);
assert.equal(parseRoute("/gantt").view, "overview");
assert.equal(parseRoute(`/r/${repository}/`).view, "graph");
const { gantt } = (await load("views/index.js")).VIEWS;
const root = new Element("main");
const ctx = { repository, route, data: band.structure, current: () => ctx };
const render = () => gantt.render(root, ctx);
const tick = async () => { await settle(2); page.flushFrames(); };
const click = async selector => { root.querySelector(selector).dispatch("click"); await tick(); };
const range = value => click(`[data-range="${value}"]`);
const answer = async (body, status) => { requests.at(-1).resolve(json(body, status)); await tick(); };
render();
render();
assert.equal(requests.length, 1);
assert.equal(requests[0].url, `/api/v1/r/${repository}/gantt?range=now`);
await range("next");
await range("now");
assert.equal(requests.length, 3);
const empty = { ...band.now, gantt: { range: "now", nodes: [], edges: [], focus: [] } };
await answer(empty);
requests[0].resolve(json(band.now));
requests[1].reject(new Error("late"));
await tick();
assert.match(root.textContent, /対象なし/);
for (const bad of [null, { ...band.now, revision: "old" }, band.next, ...[
  c => c.nodes.push(c.nodes[0]), c => c.nodes[0].id = "bad", c => c.nodes[0].readiness.in_progress = 1,
  c => c.edges.push({from: 99, to: 2}), c => c.focus[0].direct.push(999),
].map(mutate => { const doc = structuredClone(band.now); mutate(doc.gantt); return doc; })]) {
  await range("all");
  await range("now");
  await answer(bad);
  assert.ok(root.querySelector("[data-retry]"));
  assert.match(root.textContent, bad?.revision === "old" ? /同期待ち/ : /形式/);
}
for (const code of [404, 503, 0]) {
  await click("[data-retry]");
  if (code) await answer({}, code);
  else { requests.at(-1).reject(Error("<img>")); await tick(); }
  assert.ok(root.querySelector("[data-retry]"));
  assert.equal(root.querySelector("img"), null);
}
await click("[data-retry]");
await answer({ ...empty, snapshot: { ...empty.snapshot, stale: true } });
assert.match(root.textContent, /古い/);
await range("next");
gantt.dispose();
render();
requests.at(-2).resolve(json(band.next));
await tick();
assert.match(root.textContent, /読込/);
await answer(band.now);
assert.match(root.textContent, /Scope 1/);
gantt.dispose();
