// Exercise the common notice band with the structure GET responses and the real graph renderer.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, install, json, settle } from "./fake_dom.mjs";

const [assets, request] = process.argv.slice(2);
const [cyclic, fixed, other] = JSON.parse(readFileSync(request, "utf8"));
const calls = [];
const page = install({ fetch: async (url) => { calls.push(url); return json({}, 404); } });
const { renderNotices } = await import(pathToFileURL(`${assets}/core/topbar.js`).href);
const graph = (await import(pathToFileURL(`${assets}/views/graph.js`).href)).default;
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
    page.store.set("specdock.graph.v3", JSON.stringify({ mode: "nest", range }));
    const root = new Element("main");
    const ctx = {
      data: cyclic, repository: cyclic.repository, embed, orca: null, baseline: null,
      route: { params: new URLSearchParams(), path: "/r/github.com/o/r/" },
      current: () => ctx, navigate: () => {}, href: (p) => p,
    };
    renderNotices(band, cyclic);
    graph.render(root, ctx);
    await settle();
    checkNotice();
    assert.ok(root.querySelector(".gx-world"));
    assert.equal(root.querySelector(".gx-world").querySelectorAll(".is-sel").length, 0);
    assert.equal(root.querySelector("img"), null);
    if (range === "now") assert.ok(root.querySelector(".gx-clean"));
    if (range === "next") {
      for (const id of ["iss-00006", "iss-00007"]) assert.equal(root.querySelector(`[data-id="${id}"]`), null);
    }
    if (range === "all") {
      const target = root.querySelector('[data-id="iss-00008"]');
      assert.ok(target.textContent.includes("<img src=x onerror=alert(1)>"));
      const view = root.querySelector(".gx-view");
      const event = { pointerId: 1, pointerType: "mouse", button: 0, clientX: 10, clientY: 10, target };
      for (const fn of view.listeners.pointerdown) fn(event);
      for (const fn of view.listeners.pointerup) fn({ ...event, type: "pointerup" });
      await settle();
      assert.ok(root.querySelector('[data-id="iss-00008"].is-sel'));
      checkNotice();
    }
    ctx.data = { ...cyclic, revision: "empty", scopes: [], cleanup: [] };
    graph.render(root, ctx);
    await settle();
    assert.equal(root.querySelector(".gx-empty").hidden, false);
    checkNotice();
    graph.dispose();
  }
}
assert.equal(calls.filter((url) => String(url).includes("/structure")).length, 0);
for (const replacement of [fixed, other]) {
  renderNotices(band, cyclic);
  checkNotice();
  renderNotices(band, replacement);
  assert.equal(band.querySelector(selector), null);
}
