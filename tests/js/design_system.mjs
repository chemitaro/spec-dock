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
