// The structure graph's "整えて収める" on the page (iss-00682 T-03, T-05), with the fake DOM.
//   node dashboard_graph_arrange_screen.mjs <dashboard assets dir> <request.json>
// request: {doc: structure document, runs: [{name, doc?, view: {width, height}, saved?: {mode, range}, focus?, reduced?,
//           orca?: {summary}, steps}]}
// step: {act: "arrange" | "fit" | "zin" | "zout" | "z100" | "mode"}, {range: "all" | "now" | "next"}, {key: "0"},
//       {wheel: {dy}}, {drag: true}, {revision: "r2"}, {view: {width, height}} (the room changes size; the page's resize
//       settles), {focus: id | null}, {tap: Scope id}, {advance: ms, frames?: n} (the page's clock moves, then the animation frames
//       asked for run), {observe: true} (the marks' ResizeObserver fires), {hiddenView: bool}.
// Prints {runs: {name: [snapshot after the first render, snapshot after each step]}}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, fakeOrca, hooks, install, json, settle } from "./fake_dom.mjs";

const [assets, requestPath] = process.argv.slice(2);
const request = JSON.parse(readFileSync(requestPath, "utf8"));
const page = install({ fetch: async () => json({ error: { message: "not found" } }, 404) });

let room = { width: 1200, height: 800 };
let reduced = false;
const computed = globalThis.getComputedStyle;
globalThis.getComputedStyle = (el) => ({ ...computed(el), position: el?.classList?.contains("gx") ? "absolute" : "" });
globalThis.matchMedia = (q) => ({ matches: reduced && q.includes("reduce"), addEventListener() {}, removeEventListener() {} });
hooks.sizes = (el) => (el.classList?.contains("gx-view") ? { width: room.width, height: room.height } : null);
hooks.rect = (el) =>
  ["gx-next", "gx-crumbs", "gx-tools"].some((c) => el.classList?.contains(c))
    ? { left: 0, top: 0, right: 100, bottom: 40, width: 100, height: 40 }
    : el.classList?.contains("gx-view")
      ? { left: 0, top: 0, right: room.width, bottom: room.height, width: room.width, height: room.height }
      : null;
// the page's clock, moved by {advance}
const realNow = performance.now.bind(performance);
let skew = 0;
performance.now = () => realNow() + skew;
// the marks' ResizeObserver: {observe} calls it as the browser would
let observers = [];
globalThis.ResizeObserver = class {
  constructor(fn) {
    this.fn = fn;
    observers.push(this);
  }
  observe() {}
  disconnect() {}
};

const graph = (await import(pathToFileURL(`${assets}/views/graph.js`).href)).default;

function snap(root) {
  const world = root.querySelector(".gx-world");
  const audit = globalThis.window.specdockArrangeAudit?.() ?? null;
  const boxes = {};
  const moves = {};
  for (const el of world.querySelectorAll(".gx-box, .gx-frame")) {
    boxes[el.dataset.id] = el.getAttribute("style");
    const t = el.style.transform;
    if (t) moves[el.dataset.id] = t;
  }
  const opacity = {};
  for (const el of world.querySelectorAll(".gx-box, .gx-frame, .gx-clean")) if (el.style.opacity) opacity[el.dataset.id ?? el.dataset.clean] = el.style.opacity;
  return {
    audit,
    boxes,
    moves,
    opacity,
    arranging: world.classList.contains("is-arranging"),
    transform: world.style.transform,
    size: [world.style.width, world.style.height],
    tools: root.querySelector(".gx-tools").innerHTML,
    label: root.querySelector(".gx-view").getAttribute("aria-label"),
    selected: world.querySelectorAll(".is-sel").map((el) => el.dataset.id),
    focused: globalThis.document.activeElement?.dataset?.id ?? null,
  };
}

const target = (root, sel) => {
  const el = root.querySelector(sel);
  if (!el) throw new Error(`nothing at ${sel}`);
  return el;
};

async function step(root, s, ctx) {
  // iss-00685 D-02: the shape is two buttons; {act: "mode"} presses the one not chosen (the other shape)
  if (s.act) target(root, s.act === "mode" ? '[data-act="mode"][aria-pressed="false"]' : `[data-act="${s.act}"]`).dispatch("click");
  else if (s.range) target(root, `[data-act="range"][data-range="${s.range}"]`).dispatch("click");
  else if (s.key) {
    const ev = { key: s.key, shiftKey: false, target: target(root, ".gx-view"), defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    for (const fn of page.docListeners.keydown || []) fn(ev);
  } else if (s.wheel) {
    const view = target(root, ".gx-view");
    const ev = { deltaX: 0, deltaY: s.wheel.dy, deltaMode: 1, shiftKey: false, ctrlKey: false, metaKey: false, clientX: 300, clientY: 300, preventDefault() {} };
    for (const fn of view.listeners.wheel || []) fn(ev);
  } else if (s.drag) {
    const view = target(root, ".gx-view");
    const ev = { pointerId: 2, pointerType: "mouse", button: 0, target: view };
    for (const fn of view.listeners.pointerdown || []) fn({ ...ev, clientX: 100, clientY: 100 });
    for (const x of [110, 130, 150]) for (const fn of view.listeners.pointermove || []) fn({ ...ev, clientX: x, clientY: 100 });
    for (const fn of view.listeners.pointerup || []) fn({ ...ev, type: "pointerup", clientX: 150, clientY: 100 });
  } else if (s.revision) {
    ctx.data = { ...ctx.data, revision: s.revision };
    graph.render(root, ctx);
  } else if (s.view) {
    room = { ...s.view };
    for (const fn of page.winListeners.resize || []) fn({});
    await new Promise((r) => setTimeout(r, 260)); // the page lays out again once the size holds for 200ms
  } else if (s.focus !== undefined) {
    ctx.route = { ...ctx.route, params: new URLSearchParams(s.focus ? `focus=${s.focus}` : "") };
    graph.render(root, ctx);
  } else if (s.tap) {
    const el = target(root, `.gx-box[data-id="${s.tap}"]`);
    const view = target(root, ".gx-view");
    const ev = { pointerId: 1, pointerType: "mouse", button: 0, clientX: 10, clientY: 10, target: el };
    for (const fn of view.listeners.pointerdown || []) fn(ev);
    for (const fn of view.listeners.pointerup || []) fn({ ...ev, type: "pointerup" });
  } else if (s.focusBox) {
    globalThis.document.activeElement = target(root, `.gx-box[data-id="${s.focusBox}"]`);
  } else if (s.advance || s.frames) {
    skew += s.advance ?? 0;
    if (s.frames) page.flushFrames(s.frames);
  }
  else if (s.observe) for (const o of observers) o.fn([]);
  else if (s.hiddenView !== undefined) target(root, ".gx-view").hidden = s.hiddenView;
  await settle();
}

// a focused element moves to the new one with the same id when the page calls focus() on it
Element.prototype.focus = function focus() {
  globalThis.document.activeElement = this;
};

const runs = {};
for (const run of request.runs || []) {
  room = { ...(run.view ?? { width: 1200, height: 800 }) };
  reduced = !!run.reduced;
  observers = [];
  page.store.clear();
  globalThis.document.activeElement = null;
  if (run.saved) page.store.set("specdock.graph.v3", JSON.stringify(run.saved));
  const root = new Element("main");
  const orca = run.orca ? fakeOrca({}) : null; // run.orca: {summary}, orca-web's summary (the command band)
  if (orca) orca.set({ summary: run.orca.summary });
  const ctx = {
    data: run.doc ?? request.doc,
    route: { params: new URLSearchParams(run.focus ? `focus=${run.focus}` : ""), path: "/r/github.com/o/r/" },
    orca,
    repository: "github.com/o/r",
    baseline: null,
    navigate: () => {},
    href: (p) => p,
  };
  ctx.current = () => ctx;
  graph.render(root, ctx);
  await settle();
  const shots = [snap(root)];
  for (const s of run.steps || []) {
    await step(root, s, ctx);
    shots.push(snap(root));
  }
  graph.dispose();
  runs[run.name] = shots;
}
process.stdout.write(JSON.stringify({ runs }));
