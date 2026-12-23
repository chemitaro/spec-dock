// The cross-repository structure's "整えて収める" on the page (iss-00683 T-03 to T-05), with the fake DOM.
//   node dashboard_allgraph_arrange_screen.mjs <dashboard assets dir> <request.json>
// request: {runs: [{name, repos, docs: {key: structure document}, view?: {width, height}, reduced?, hold?, steps}]}
// step: {act: "arrange" | "fit" | "zin" | "zout" | "z100"}, {range: "all" | "now" | "next"}, {key: "0"},
//       {wheel: {dy}}, {drag: true}, {tap: [repo, Scope id]}, {revision: {key: doc}} (a new revision, then the refresh),
//       {view: {width, height}} (the room changes size; the page's resize settles), {hold: true} / {release: true} (the structure
//       answers wait / arrive), {advance: ms, frames?: n} (the page's clock moves, then the animation frames asked for run),
//       {observe: true} (the marks' ResizeObserver fires), {hiddenView: bool}, {focusBox: [repo, Scope id]},
//       {remount: true} (leave the screen and open it again),
//       {pauseLayouts: true} / {resumeLayouts: true} (iss-00692: the page's queue of repository layouts, stepLayout,
//       waits / runs again, so that a repository waits for its layout across the steps between).
// iss-00693: a run with {worker: true} gives the page a fake module Worker that records what it is asked to route;
//       {answer: {count?, mode?}} answers the oldest `count` (default all) asked routings: mode "ok" (the routing of
//       graph/layout.js, structured-cloned), "fail" (ok: false), "error" (the worker's error event) or "shape" (a result
//       of the wrong shape). A snapshot gives {posts, waiting, workers, busyAttr}. Such a run also gets a fake
//       requestIdleCallback: {idle: true} runs the idle callbacks asked for. {reparent: [repo, parent | null]} gives
//       a repository another parent in the list and draws the screen again (the shell's new list).
// iss-00693 T-11, T-12 (D-08): a run with {clock: true} holds the page's 200ms timer of a settling size (RESIZE_SETTLE):
//       {resize: {width, height}} changes the room's size without letting it settle, {settleResize: true} fires the
//       held timer, and {view} fires it at once instead of waiting. {room: {width, height}} changes the room's size
//       with no resize event (the bar's height, say). {sleep: ms} waits that long on the real clock.
// Prints {runs: {name: [snapshot after the first render, snapshot after each step]}}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, hooks, install, json, settle } from "./fake_dom.mjs";

const [assets, requestPath] = process.argv.slice(2);
const request = JSON.parse(readFileSync(requestPath, "utf8"));
let run = null;
let held = [];
let resolveHeld = false;
const page = install({
  fetch: async (url) => {
    const m = /^\/api\/v1\/r\/([^/]+\/[^/]+\/[^/]+)\/(structure|revision|scopes\/([^/?]+))/.exec(url);
    if (!m) return json({ error: { message: "not found" } }, 404);
    const [, key, op] = m;
    const doc = run.docs[key];
    if (op === "revision") return json({ revision: doc?.revision ?? null });
    if (op === "structure") {
      if (run.hold && !resolveHeld) await new Promise((resolve) => held.push(resolve));
      return doc ? json(doc) : json({ error: { message: "not found" } }, 404);
    }
    return json({ error: { message: "not found" } }, 404);
  },
});
const intervals = [];
// iss-00692: {pauseLayouts} holds the page's stepLayout (queued by setTimeout) until {resumeLayouts}
const realSetTimeout = globalThis.setTimeout;
let pausedLayouts = null;
const realClearTimeout = globalThis.clearTimeout;
let clock = false;
let settles = new Map(); // held RESIZE_SETTLE timers: id → fn
let fakeId = 1e9;
globalThis.setTimeout = (fn, ms, ...args) => {
  if (pausedLayouts && fn?.name === "stepLayout") {
    pausedLayouts.push(fn);
    return 0;
  }
  if (clock && ms === 200) {
    const id = ++fakeId;
    settles.set(id, () => fn(...args));
    return id;
  }
  return realSetTimeout(fn, ms, ...args);
};
globalThis.clearTimeout = (id) => {
  if (settles.has(id)) settles.delete(id);
  else realClearTimeout(id);
};
function fireSettles() {
  const fns = [...settles.values()];
  settles.clear();
  for (const fn of fns) fn();
}
globalThis.setInterval = (fn) => (intervals.push(fn), intervals.length);
globalThis.clearInterval = (id) => {
  if (id) intervals[id - 1] = null;
};

let room = { width: 1440, height: 900 };
let reduced = false;
const computed = globalThis.getComputedStyle;
globalThis.getComputedStyle = (el) => ({ ...computed(el), position: el?.classList?.contains("gx") ? "absolute" : "" });
globalThis.matchMedia = (q) => ({ matches: reduced && q.includes("reduce"), addEventListener() {}, removeEventListener() {} });
hooks.sizes = (el) => (el.classList?.contains("gx-view") ? { width: room.width, height: room.height } : null);
hooks.rect = (el) =>
  ["gx-next", "gx-tools", "ax-sum"].some((c) => el.classList?.contains(c))
    ? { left: 0, top: 0, right: 100, bottom: 40, width: 100, height: 40 }
    : el.classList?.contains("gx-view")
      ? { left: 0, top: 0, right: room.width, bottom: room.height, width: room.width, height: room.height }
      : null;
const realNow = performance.now.bind(performance);
let skew = 0;
let frozen = null;
performance.now = () => (frozen ?? realNow()) + skew;
let observers = [];
globalThis.ResizeObserver = class {
  constructor(fn) {
    this.fn = fn;
    observers.push(this);
  }
  observe() {}
  disconnect() {}
};
Element.prototype.focus = function focus() {
  globalThis.document.activeElement = this;
};

const { sharedState } = await import("./shared_state.mjs");
const allgraph = (await import(pathToFileURL(`${assets}/views/allgraph.js`).href)).default;
const reset = await sharedState(assets);
const { routeLayout } = await import(pathToFileURL(`${assets}/views/graph/layout.js`).href);

// iss-00693: the fake module Worker (route_pool.js makes it with new Worker(url, {type: "module"}))
let posted = []; // routings asked and not answered: {w, data}
let postedTotal = 0;
let workers = [];
class FakeWorker {
  constructor(url, opts) {
    this.url = String(url);
    this.opts = opts;
    workers.push(this);
  }
  postMessage(data) {
    postedTotal++;
    posted.push({ w: this, data });
  }
  terminate() {
    this.dead = true;
  }
}
let idles = [];
function runIdle() {
  for (const fn of idles.splice(0)) fn?.({ didTimeout: false, timeRemaining: () => 50 });
}
function answer({ count, mode = "ok" } = {}) {
  for (const { w, data } of posted.splice(0, count ?? posted.length)) {
    if (mode === "error") w.onerror?.({});
    else if (mode === "fail") w.onmessage?.({ data: { id: data.id, ok: false, error: "fake" } });
    else if (mode === "shape") w.onmessage?.({ data: { id: data.id, ok: true, eg: {} } });
    else {
      const eg = structuredClone({ ...routeLayout(data.scopes, data.cleanup, data.options), ms: 0 });
      w.onmessage?.({ data: { id: data.id, ok: true, eg } });
    }
  }
}

const px = (style, prop) => Number(new RegExp(`(?:^|;)\\s*${prop}:\\s*(-?[\\d.]+)px`).exec(style || "")?.[1] ?? 0);
// every box's top left corner in the world (the frame's place, then the body's, then the box's)
function worldAt(world) {
  const out = {};
  for (const section of world.querySelectorAll("section.ax-repo")) {
    const key = section.dataset.repo;
    const sx = px(section.getAttribute("style"), "left");
    const sy = px(section.getAttribute("style"), "top");
    for (const body of section.querySelectorAll(".ax-body")) {
      const bx = sx + px(body.getAttribute("style"), "left");
      const by = sy + px(body.getAttribute("style"), "top");
      for (const el of body.querySelectorAll(".gx-box")) {
        const st = el.getAttribute("style");
        out[`${key}#${el.dataset.id}`] = [bx + px(st, "left"), by + px(st, "top"), px(st, "width"), px(st, "height")];
      }
    }
  }
  return out;
}

function snap(root) {
  const world = root.querySelector(".gx-world");
  const audit = globalThis.window.specdockArrangeAudit?.() ?? null;
  const sections = {};
  const boxes = {};
  const moves = {};
  const opacity = {};
  for (const section of world.querySelectorAll("section.ax-repo")) {
    const key = section.dataset.repo;
    sections[key] = section.getAttribute("style");
    if (section.style.transform) moves[key] = section.style.transform;
    for (const el of section.querySelectorAll(".gx-box, .gx-frame, .gx-clean")) {
      const id = `${key}#${el.dataset.id ?? `clean:${el.dataset.clean}`}`;
      boxes[id] = el.getAttribute("style");
      if (el.style.transform) moves[id] = el.style.transform;
      if (el.style.opacity) opacity[id] = el.style.opacity;
    }
  }
  const arrange = root.querySelector('[data-act="arrange"]');
  const focused = globalThis.document.activeElement;
  const stats = globalThis.window.specdockAllGraphStats;
  return {
    audit: audit ? JSON.parse(JSON.stringify(audit)) : null,
    sections,
    boxes,
    moves,
    opacity,
    arranging: world.classList.contains("is-arranging"),
    transform: world.style.transform,
    size: [world.style.width, world.style.height],
    tools: root.querySelector(".gx-tools").innerHTML,
    disabled: arrange ? arrange.hasAttribute("disabled") : null,
    label: root.querySelector(".gx-view").getAttribute("aria-label"),
    at: worldAt(world),
    focused: focused?.dataset?.id ? `${focused.closest?.("[data-repo]")?.dataset.repo}#${focused.dataset.id}` : null,
    layouts: stats ? stats.layouts : null,
    reuses: stats ? stats.reuses : null, // iss-00693 D-02: the routings used again
    repoStats: stats ? JSON.parse(JSON.stringify(stats.repos)) : null,
    posts: postedTotal, // iss-00693: the routings asked of the fake workers, those not answered, the workers made
    waiting: posted.length,
    workers: workers.length,
    busyAttr: arrange ? arrange.getAttribute("aria-busy") : null,
    rewrapDisabled: root.querySelector('[data-act="rewrap"]')?.hasAttribute("disabled") ?? null,
  };
}

const target = (root, sel) => {
  const el = root.querySelector(sel);
  if (!el) throw new Error(`nothing at ${sel}`);
  return el;
};
const boxOf = (root, [repo, id]) => target(root, `[data-repo="${repo}"] .gx-box[data-id="${id}"]`);

async function step(root, s, ctx) {
  if (s.act) target(root, `[data-act="${s.act}"]`).dispatch("click");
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
  } else if (s.tap) {
    const el = boxOf(root, s.tap);
    const view = target(root, ".gx-view");
    const ev = { pointerId: 1, pointerType: "mouse", button: 0, clientX: 10, clientY: 10, target: el };
    for (const fn of view.listeners.pointerdown || []) fn(ev);
    for (const fn of view.listeners.pointerup || []) fn({ ...ev, type: "pointerup" });
  } else if (s.revision) {
    Object.assign(run.docs, s.revision);
    for (const fn of intervals) fn?.();
  } else if (s.view) {
    room = { ...s.view };
    for (const fn of page.winListeners.resize || []) fn({});
    if (clock) fireSettles();
    else await new Promise((r) => setTimeout(r, 260)); // the page composes again once the size holds for 200ms
  } else if (s.resize) {
    room = { ...s.resize };
    for (const fn of page.winListeners.resize || []) fn({});
  } else if (s.settleResize) fireSettles();
  else if (s.room) room = { ...s.room };
  else if (s.sleep) await new Promise((r) => setTimeout(r, s.sleep));
  else if (s.hold) {
    resolveHeld = false;
  } else if (s.release) {
    resolveHeld = true;
    for (const resolve of held.splice(0)) resolve();
  } else if (s.advance || s.frames) {
    skew += s.advance ?? 0;
    if (s.frames) page.flushFrames(s.frames);
  } else if (s.observe) for (const o of observers) o.fn([]);
  else if (s.hiddenView !== undefined) target(root, ".gx-view").hidden = s.hiddenView;
  else if (s.focusBox) globalThis.document.activeElement = boxOf(root, s.focusBox);
  else if (s.pauseLayouts) pausedLayouts = [];
  else if (s.resumeLayouts) {
    const fns = pausedLayouts || [];
    pausedLayouts = null;
    for (const fn of fns) realSetTimeout(fn, 0);
  }
  else if (s.answer) answer(s.answer);
  else if (s.idle) runIdle();
  else if (s.reparent) {
    const [repo, parent] = s.reparent;
    ctx.repositories = ctx.repositories.map((it) => (it.repository === repo ? { ...it, parent } : it));
    allgraph.render(root, ctx);
  }
  else if (s.remount) {
    allgraph.dispose();
    root.replaceChildren();
    allgraph.render(root, ctx);
  }
  await settle();
}

const runs = {};
for (const r of request.runs || []) {
  run = structuredClone(r);
  frozen = run.frozenClock ? realNow() : null;
  room = { ...(run.view ?? { width: 1440, height: 900 }) };
  reduced = !!run.reduced;
  observers = [];
  held = [];
  resolveHeld = false;
  pausedLayouts = null;
  intervals.length = 0;
  posted = [];
  postedTotal = 0;
  workers = [];
  idles = [];
  clock = !!run.clock;
  settles = new Map();
  if (run.worker) {
    globalThis.Worker = FakeWorker;
    globalThis.requestIdleCallback = (fn) => (idles.push(fn), idles.length);
    globalThis.cancelIdleCallback = (id) => {
      if (id) idles[id - 1] = null;
    };
  } else {
    delete globalThis.Worker;
    delete globalThis.requestIdleCallback;
    delete globalThis.cancelIdleCallback;
  }
  page.store.clear();
  reset(run.repos);
  globalThis.innerWidth = room.width;
  globalThis.document.activeElement = null;
  const root = new Element("main");
  root.setAttribute("data-view", "allgraph");
  const ctx = {
    repository: null,
    route: { view: "allgraph", params: new URLSearchParams(""), path: "/graph", embed: false },
    data: null,
    repositories: run.repos,
    embed: false,
    orca: null,
    baseline: null,
    navigate: () => {},
    href: (p) => p,
  };
  ctx.current = () => ctx;
  allgraph.render(root, ctx);
  await settle();
  const shots = [snap(root)];
  for (const s of run.steps || []) {
    await step(root, s, ctx);
    shots.push(snap(root));
  }
  allgraph.dispose();
  runs[run.name] = shots;
}
process.stdout.write(JSON.stringify({ runs }));
