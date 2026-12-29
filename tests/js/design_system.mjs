import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const root = new URL("../../src/spec_dock/assets/spec_dock/design-system/", import.meta.url);
const asset = name => readFileSync(new URL(name, root), "utf8");

for (const fallback of [false, true]) {
  test("two consecutive copies restore the original label, fallback=" + fallback, async () => {
    const window = {};
    const writes = [];
    const timers = new Set();
    const raw = "x < y\n&";
    let selected;
    vm.runInNewContext(asset("code-block.js"), {
      window,
      navigator: fallback ? {} : { clipboard: { writeText: text => writes.push(text) } },
      document: {
        createElement: () => ({ style: {}, select() { selected = this.value; }, remove() { selected = null; } }),
        body: { append() {} },
        execCommand(name) {
          assert.equal(name, "copy");
          writes.push(selected);
          return true;
        },
      },
      setTimeout(fn) { timers.add(fn); return fn; },
      clearTimeout(fn) { timers.delete(fn); },
    });
    const label = { textContent: "コピー" };
    let click;
    const button = {
      dataset: {},
      querySelector: () => label,
      addEventListener(name, fn) { assert.equal(name, "click"); click = fn; },
    };
    window.DSCode.hydrate({
      querySelector: name => name === ".ds-code__copy" ? button : { content: { textContent: raw } },
    });
    await click({ currentTarget: button });
    await click({ currentTarget: button });
    assert.deepEqual(writes, [raw, raw]);
    assert.equal(label.textContent, "コピーしました");
    assert.equal(button.dataset.copied, "true");
    for (const fn of timers) fn();
    assert.equal(button.dataset.copied, "false");
    assert.equal(label.textContent, "コピー");
    assert.equal(timers.size, 1);
    if (fallback) assert.equal(selected, null);
  });
}

// Observe the inputs to document-design without loading remote libraries or running a browser.
function start({ url = "https://example.test/guide.html", src = "/assets/ds.js",
  vendor, format, embedded = true, origin } = {}) {
  const scripts = [], starts = [], notices = [];
  const location = new URL(url);
  const window = {
    origin: origin ?? location.origin, __dsState: { phase: "idle" },
    DS: { start(options) {
      starts.push(options);
      window.__dsState.phase = "waiting";
      return options.waitFor;
    } },
  };
  if (embedded) Object.assign(window, { marked: {}, DSCode: {} });
  const document = {
    currentScript: { src: new URL(src, location).href },
    baseURI: "https://other.test/",
    readyState: "complete",
    querySelector(selector) {
      const value = { 'meta[name="ds-vendor-base"]': vendor, 'meta[name="ds-source-format"]': format }[selector];
      return value == null ? null : { content: value, getAttribute: () => value };
    },
    createElement: () => ({
      style: {}, children: [], setAttribute() {}, append(...items) { this.children.push(...items); },
    }),
    getElementById: id => id === "ds-source" ? { textContent: "<img>原稿" } : null,
    head: { append: el => scripts.push(el) },
    body: { append: el => notices.push(el) },
  };
  const context = vm.createContext({ document, window, location, URL });
  const host = readFileSync(new URL("../../scripts/design-system-host.js", import.meta.url), "utf8");
  vm.runInContext(host, context);
  document.currentScript = null;
  vm.runInContext(host, context);
  assert.equal(starts.length, 1);
  assert.equal(starts[0].code, true);
  return { options: starts[0], scripts, notices, window };
}

test("thin pages capture adjacent scripts synchronously and wait for both", async () => {
  const { scripts, options } = start({ embedded: false, url: "file:///example/page.html" });
  assert.equal(options.sourceFormat, "specdock");
  assert.deepEqual(scripts.map(el => el.src), ["file:///assets/vendor/marked.umd.js", "file:///assets/code-block.js"]);
  let ready = false;
  options.waitFor.then(() => { ready = true; });
  scripts[1].onload();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(ready, false);
  scripts[0].onload();
  await options.waitFor;
  assert.equal(ready, true);
});

test("an unavailable part explains recovery and leaves the manuscript as text", async () => {
  const { scripts, options, notices } = start({ embedded: false });
  scripts[0].onerror();
  await assert.rejects(options.waitFor, /marked\.umd\.js/);
  assert.equal(notices.length, 1);
  assert.equal(notices[0].className, "ds-fatal");
  assert.match(notices[0].textContent, /installation update/);
  assert.equal(notices[0].children.at(-1).textContent, "<img>原稿");
});

test("embedded parts are reused and only v1 pages opt into the new source format", async () => {
  const { scripts, options } = start({ src: "data:text/javascript;base64,YQ==", format: "v1" });
  assert.deepEqual(scripts, []);
  assert.equal(options.sourceFormat, "v1");
  await options.waitFor;
  assert.equal(start({ format: "future" }).options.sourceFormat, "specdock");
});

test("metadata and base cannot opt Dashboard pages into external requests", () => {
  for (const settings of [
    { url: "https://example.test/r/host/owner/project/files/x/explanation.html" },
    { url: "https://example.test/r/host/owner/project/scopes/id/doc/spec" },
    { src: "/ds/ds.js" },
    { origin: "null" },
  ]) {
    const { options } = start({ ...settings, vendor: "https://other.test/" });
    assert.equal(options.network, "local");
    assert.equal(options.vendorBase, "/vendor/");
  }
  const { options } = start({ vendor: "parts" });
  assert.equal(options.network, "cdn");
  assert.equal(options.vendorBase, "parts/");
  assert.equal(start({ url: "file:///tmp.html" }).options.network, "cdn");
  assert.equal(start({ url: "about:blank", src: "data:text/javascript;base64,YQ==" }).options.network, "none");
});
