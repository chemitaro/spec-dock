// Exercise the common notice band with the structure GET responses and the real structure screen.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, install, json, settle } from "./fake_dom.mjs";

const [assets, request] = process.argv.slice(2);
const [cyclic, fixed, other] = JSON.parse(readFileSync(request, "utf8"));
let served = cyclic;
install({ fetch: async (url) => (/\/(structure|revision)$/.test(url) ? json(served) : json({}, 404)) });
globalThis.setInterval = () => 0;
globalThis.clearInterval = () => {};
const { renderNotices } = await import(pathToFileURL(`${assets}/core/topbar.js`).href);
const graph = (await import(pathToFileURL(`${assets}/views/allgraph.js`).href)).default;
const reset = await (await import("./shared_state.mjs")).sharedState(assets);
const band = new Element("aside");
const selector = '[data-code="DEPENDENCY_CYCLE"]';
function checkNotice() {
  assert.equal(band.hidden, false);
  assert.equal(band.querySelectorAll(selector).length, 1);
  const item = band.querySelector(selector);
  assert.equal(item.dataset.level, "error");
  assert.match(item.textContent, /依存が循環しています（対象 2 件、#6、#7）。/);
  assert.deepEqual(item.querySelectorAll("code").map((c) => c.textContent), [
    "spec-dock workspace sync --source github", "spec-dock workspace validate",
  ]);
}

for (const range of ["all", "now", "next"]) {
  for (const embed of [false, true]) {
    const { repository } = cyclic;
    const repositories = [{ repository, parent: null }];
    reset(repositories, { value: range });
    const root = new Element("main");
    const ctx = {
      data: null, repository: null, repositories, embed, orca: null, baseline: null,
      route: { params: new URLSearchParams(), path: "/graph" },
      current: () => ctx, navigate: () => {}, href: (p) => p,
    };
    served = cyclic;
    renderNotices(band, cyclic);
    graph.render(root, ctx);
    await settle(40);
    checkNotice();
    assert.ok(root.querySelector(".ax-repo .gx-box"));
    assert.equal(root.querySelector("img"), null);
    if (range === "next") {
      for (const id of ["iss-00006", "iss-00007"]) assert.equal(root.querySelector(`[data-id="${id}"]`), null);
    }
    if (range === "all") {
      const target = root.querySelector('[data-id="iss-00008"]');
      assert.ok(target.textContent.includes("<img src=x onerror=alert(1)>"));
    }
    graph.dispose();
  }
}
for (const replacement of [fixed, other]) {
  renderNotices(band, cyclic);
  checkNotice();
  renderNotices(band, replacement);
  assert.equal(band.querySelector(selector), null);
}
