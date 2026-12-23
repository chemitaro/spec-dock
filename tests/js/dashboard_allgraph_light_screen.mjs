// The cross-repository structure's light drawing on a touch device (iss-00696 T-03 to T-07), with the fake DOM.
//   node dashboard_allgraph_light_screen.mjs <dashboard assets dir> <request.json>
// request: {runs: [run]}
// run: {name, repos, docs: {key: structure document}, touch: true | false | "throw" | "none" (matchMedia of
//       "(hover: none) and (pointer: coarse)" matches, does not, throws, or is missing), view?: {width, height}
//       (default 390 × 664, the window as wide), orca?: {key: {Scope id: [mark widths]}}, hidden?: the graph area is
//       hidden (its size 0) from the first draw until a {show: true} step, steps}
// step: {act: name} (a bar button: zin, zout, z100, fit, arrange, rewrap), {range}, {wheel: {dx?, dy}}, {drag: {dx, dy}},
//       {tap: [repo, id]} (its box, else its frame's heading), {tapChip: repo}, {orca: {key: {id: [w]}}} (then news),
//       {view: {width, height}} (the room changes size and settles), {advance: ms, frames?: n}, {focus: [repo, id]} /
//       {focusChip: repo} (the part takes the keyboard focus), {blur: true}, {panelGoto: id} (a Scope chosen from the
//       panel's list), {edgeAudit: true} (the line check runs), {auditThrows: true} (it runs and the measuring throws),
//       {revision: {key: doc}} (a new revision, then the refresh), {show: true}, {click: selector}, {flush: n},
//       {keyFocused: key} (a key pressed on the focused element)
// iss-00696 T-11: run.worker gives the page a fake module Worker and a fake requestIdleCallback; {idle: true} runs the
//       idle callbacks asked for, {answer: true} answers every routing asked (the routing of graph/layout.js),
//       {sleep: ms} waits on the real clock. A snapshot gives {posts, waiting, made, terminated, busyAttr}.
//       (animation frames).
// Each snapshot: arrangeAudit() (with drawn), a summary of cmdAudit(), the camera, the panel, the focus and, per
// repository, its graph area's world rectangle and its drawn children in order: [{key, lite, uid, rect, cls}] (uid: the
// same element keeps its number), plus the tree and lines' SVGs. Prints {runs: {name: [snapshots]}}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, fakeOrca, hooks, install, json, settle } from "./fake_dom.mjs";

const [assets, requestPath] = process.argv.slice(2);
const request = JSON.parse(readFileSync(requestPath, "utf8"));
let run = null;
const page = install({
  fetch: async (url) => {
    const m = /^\/api\/v1\/r\/([^/]+\/[^/]+\/[^/]+)\/(structure|revision|scopes\/([^/?]+))/.exec(url);
    if (!m) return json({ error: { message: "not found" } }, 404);
    const [, key, op] = m;
    const doc = run.docs[key];
    if (op === "revision") return json({ revision: doc?.revision ?? null });
    if (op === "structure") return doc ? json(doc) : json({ error: { message: "not found" } }, 404);
    return json({ error: { message: "not found" } }, 404);
  },
});
const intervals = [];
globalThis.setInterval = (fn) => (intervals.push(fn), intervals.length);
globalThis.clearInterval = (id) => {
  if (id) intervals[id - 1] = null;
};
let room = { width: 390, height: 664 };
const computed = globalThis.getComputedStyle;
globalThis.getComputedStyle = (el) => ({ ...computed(el), position: el?.classList?.contains("gx") ? "absolute" : "" });
const realNow = performance.now.bind(performance);
let skew = 0;
performance.now = () => realNow() + skew;
globalThis.ResizeObserver = class {
  observe() {}
  disconnect() {}
};
Element.prototype.focus = function focus() {
  globalThis.document.activeElement = this;
};

const px = (style, prop) => Number(new RegExp(`(?:^|;)\\s*${prop}:\\s*(-?[\\d.]+)px`).exec(style || "")?.[1] ?? 0);
// An element's rectangle in the world: its own left, top, width and height and its ancestors' places up to the world.
function worldRect(el) {
  const st = el.getAttribute("style");
  let x = 0;
  let y = 0;
  let e = el;
  while (e && !e.classList?.contains("gx-world")) {
    const s = e.getAttribute?.("style");
    x += px(s, "left");
    y += px(s, "top");
    e = e.parent;
  }
  return e ? { x1: x, y1: y, x2: x + px(st, "width"), y2: y + px(st, "height"), world: e } : null;
}
let throwing = false;
let hidden = false;
hooks.sizes = (el) => {
  if (el.classList?.contains("gx-view")) return hidden ? { width: 0, height: 0 } : { width: room.width, height: room.height };
  if (el.getAttribute?.("data-view") === "allgraph") return { width: room.width, height: room.height };
  return null;
};
hooks.rect = (el) => {
  if (["gx-next", "gx-tools", "ax-sum"].some((c) => el.classList?.contains(c))) return { left: 0, top: 0, right: 100, bottom: 40, width: 100, height: 40 };
  if (el.classList?.contains("gx-view")) return hidden ? { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 } : { left: 0, top: 0, right: room.width, bottom: room.height, width: room.width, height: room.height };
  if (el.getAttribute?.("data-w") != null) return null;
  const r = worldRect(el);
  if (!r) return null;
  if (throwing && el.classList?.contains("ax-body")) throw new Error("the measuring failed");
  const m = /translate\((-?[\d.e+-]+)px, (-?[\d.e+-]+)px\) scale\((-?[\d.e+-]+)\)/.exec(r.world.style.transform || "");
  const [tx, ty, s] = m ? [Number(m[1]), Number(m[2]), Number(m[3])] : [0, 0, 1];
  const left = tx + s * r.x1;
  const top = ty + s * r.y1;
  return { left, top, right: tx + s * r.x2, bottom: ty + s * r.y2, width: s * (r.x2 - r.x1), height: s * (r.y2 - r.y1) };
};

const { sharedState } = await import("./shared_state.mjs");
const allgraph = (await import(pathToFileURL(`${assets}/views/allgraph.js`).href)).default;
const reset = await sharedState(assets);
const { routeLayout } = await import(pathToFileURL(`${assets}/views/graph/layout.js`).href);

let posted = [];
let posts = 0;
let made = 0;
let terminated = 0;
class FakeWorker {
  constructor() {
    made++;
  }
  postMessage(data) {
    posts++;
    posted.push({ w: this, data });
  }
  terminate() {
    terminated++;
  }
}
let idles = [];
function answer() {
  for (const { w, data } of posted.splice(0)) {
    const eg = structuredClone({ ...routeLayout(data.scopes, data.cleanup, data.options), ms: 0 });
    w.onmessage?.({ data: { id: data.id, ok: true, eg } });
  }
}

const uids = new WeakMap();
let nextUid = 0;
const uid = (el) => {
  if (!uids.has(el)) uids.set(el, ++nextUid);
  return uids.get(el);
};
const keyOf = (el) => (el.classList.contains("gx-clean") ? `c:${el.dataset.clean}` : `n:${el.dataset.id}`);
const rectOf = (el) => {
  const r = worldRect(el);
  return r ? [r.x1, r.y1, r.x2, r.y2] : null;
};

function snap(root) {
  const world = root.querySelector(".gx-world");
  const audit = globalThis.window.specdockArrangeAudit?.() ?? null;
  const cmd = globalThis.window.specdockCmdAudit?.() ?? null;
  const repos = {};
  for (const section of world.querySelectorAll("section.ax-repo")) {
    const body = section.elements.find((el) => el.classList.contains("ax-body"));
    if (!body || section.dataset.kind !== "graph") continue;
    const kids = body.elements.map((el) => {
      if (el.classList.contains("gx-tree")) return { tree: true };
      if (el.classList.contains("gx-edges")) return { edges: el.querySelectorAll("*").length, classes: [...new Set(el.querySelectorAll(".e").map((e) => e.className))].sort() };
      return {
        key: keyOf(el),
        lite: el.classList.contains("is-lite"),
        uid: uid(el),
        rect: rectOf(el),
        cls: el.classes().filter((c) => c.startsWith("is-") && c !== "is-lite").sort(),
        marks: el.querySelectorAll(".orca-mark").length,
        html: el.classList.contains("is-lite") ? el.innerHTML : null,
      };
    });
    repos[section.dataset.repo] = { body: rectOf(body), kids };
  }
  const focused = globalThis.document.activeElement;
  const fpart = focused?.closest?.(".gx-box, .gx-fh, .gx-clean");
  return {
    audit: audit ? JSON.parse(JSON.stringify(audit)) : null,
    cmd: cmd ? { links: cmd.links, arcs: cmd.arcs, spotDrift: cmd.spotDrift, spotMissing: cmd.spotMissing, layers: cmd.layers } : null,
    transform: world.style.transform,
    repos,
    panel: root.querySelector(".panel").classList.contains("is-open"),
    posts,
    waiting: posted.length,
    made,
    terminated,
    busyAttr: root.querySelector('[data-act="arrange"]')?.getAttribute("aria-busy") ?? null,
    focused: fpart && world.contains(fpart) ? `${fpart.closest("[data-repo]")?.dataset.repo}#${keyOf(fpart.classList.contains("gx-fh") ? fpart.parent : fpart)}` : null,
    edge: null,
  };
}

const target = (root, sel) => {
  const el = root.querySelector(sel);
  if (!el) throw new Error(`nothing at ${sel}`);
  return el;
};
const partOf = (root, [repo, id]) =>
  root.querySelector(`[data-repo="${repo}"] .ax-body > .gx-box[data-id="${id}"]`) ?? target(root, `[data-repo="${repo}"] .gx-fh[data-id="${id}"]`);

async function step(root, s, orca, shot) {
  if (s.act) target(root, `[data-act="${s.act}"]`).dispatch("click");
  else if (s.range) target(root, `[data-act="range"][data-range="${s.range}"]`).dispatch("click");
  else if (s.wheel) {
    const view = target(root, ".gx-view");
    const ev = { deltaX: s.wheel.dx ?? 0, deltaY: s.wheel.dy ?? 0, deltaMode: 0, shiftKey: false, ctrlKey: false, metaKey: false, clientX: 100, clientY: 300, preventDefault() {} };
    for (const fn of view.listeners.wheel || []) fn(ev);
  } else if (s.drag) {
    const view = target(root, ".gx-view");
    const ev = { pointerId: 2, pointerType: "touch", button: 0, target: view };
    for (const fn of view.listeners.pointerdown || []) fn({ ...ev, clientX: 200, clientY: 300 });
    for (const k of [0.25, 0.5, 1]) for (const fn of view.listeners.pointermove || []) fn({ ...ev, clientX: 200 + s.drag.dx * k, clientY: 300 + s.drag.dy * k });
    for (const fn of view.listeners.pointerup || []) fn({ ...ev, type: "pointerup", clientX: 200 + s.drag.dx, clientY: 300 + s.drag.dy });
  } else if (s.tap || s.tapChip) {
    const el = s.tap ? partOf(root, s.tap) : target(root, `[data-repo="${s.tapChip}"] .gx-clean`);
    const view = target(root, ".gx-view");
    const ev = { pointerId: 1, pointerType: "touch", button: 0, clientX: 10, clientY: 10, target: el };
    for (const fn of view.listeners.pointerdown || []) fn(ev);
    for (const fn of view.listeners.pointerup || []) fn({ ...ev, type: "pointerup" });
  } else if (s.orca) {
    orca.set(s.orca);
    orca.news();
  } else if (s.view) {
    room = { ...s.view };
    globalThis.innerWidth = room.width;
    for (const fn of page.winListeners.resize || []) fn({});
    await new Promise((r) => setTimeout(r, 260));
  } else if (s.advance || s.frames) {
    skew += s.advance ?? 0;
    if (s.frames) page.flushFrames(s.frames);
  } else if (s.focus) partOf(root, s.focus).focus();
  else if (s.focusChip) target(root, `[data-repo="${s.focusChip}"] .gx-clean`).focus();
  else if (s.blur) globalThis.document.activeElement = null;
  else if (s.keyFocused) {
    const ev = { key: s.keyFocused, target: globalThis.document.activeElement, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    for (const fn of page.docListeners.keydown || []) fn(ev);
  }
  else if (s.panelGoto) {
    const panel = target(root, ".panel");
    const el = new Element("button", [["data-pn-goto", s.panelGoto]]);
    panel.appendChild(el);
    el.dispatch("click");
    el.remove();
  } else if (s.edgeAudit || s.auditThrows) {
    throwing = !!s.auditThrows;
    try {
      const a = globalThis.window.specdockEdgeAudit();
      shot.edge = { total: a.total, repos: Object.fromEntries(Object.entries(a.repos).map(([k, v]) => [k, { missing: v.missing, drift: v.drift, edges: v.edges }])) };
    } catch (error) {
      shot.edge = { threw: String(error.message) };
    } finally {
      throwing = false;
    }
  } else if (s.revision) {
    Object.assign(run.docs, s.revision);
    for (const fn of intervals) fn?.();
  } else if (s.idle) for (const fn of idles.splice(0)) fn?.({ didTimeout: false, timeRemaining: () => 50 });
  else if (s.answer) answer();
  else if (s.sleep) await new Promise((r) => setTimeout(r, s.sleep));
  else if (s.show) hidden = false;
  else if (s.click) target(root, s.click).dispatch("click");
  else if (s.flush) page.flushFrames(s.flush);
  await settle();
}

const runs = {};
for (const r of request.runs || []) {
  run = structuredClone(r);
  room = { ...(run.view ?? { width: 390, height: 664 }) };
  globalThis.innerWidth = room.width;
  intervals.length = 0;
  skew = 0;
  page.store.clear();
  reset(run.repos);
  globalThis.document.activeElement = null;
  const touch = run.touch;
  if (touch === "none") delete globalThis.matchMedia;
  else
    globalThis.matchMedia = (q) => {
      if (q === "(hover: none) and (pointer: coarse)") {
        if (touch === "throw") throw new Error("no media queries");
        return { matches: touch === true, addEventListener() {}, removeEventListener() {} };
      }
      return { matches: false, addEventListener() {}, removeEventListener() {} };
    };
  const root = new Element("main");
  root.setAttribute("data-view", "allgraph");
  const orca = run.orca ? fakeOrca(run.orca) : null;
  const ctx = {
    repository: null,
    route: { view: "allgraph", params: new URLSearchParams(""), path: "/graph", embed: false },
    data: null,
    repositories: run.repos,
    embed: false,
    orca,
    baseline: null,
    navigate: () => {},
    href: (p) => p,
  };
  ctx.current = () => ctx;
  hidden = !!run.hidden;
  posted = [];
  posts = 0;
  made = 0;
  terminated = 0;
  idles = [];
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
  allgraph.render(root, ctx);
  await settle();
  page.flushFrames();
  await settle();
  const shots = [snap(root)];
  for (const s of run.steps || []) {
    const shot = {};
    await step(root, s, orca, shot);
    if (s.again) await step(root, s, orca, shot);
    shots.push({ ...snap(root), edge: shot.edge ?? null });
  }
  allgraph.dispose();
  runs[run.name] = shots;
}
process.stdout.write(JSON.stringify({ runs }));
