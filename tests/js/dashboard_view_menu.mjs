// The bar's "表示" menu of the structure graph and the cross-repository structure (iss-00685 T-02 to T-04), with the
// fake DOM.
//   node dashboard_view_menu.mjs <dashboard assets dir> <request.json>
// request: {screen: "graph" | "allgraph", doc (graph), repos and docs (allgraph), runs: [{name, saved?, steps}]}
// step: {click: selector} (a click on the element), {key: "ArrowDown" | "Escape" | …} (a keydown on the focused element),
//       {pointerdown: selector} (a pointer pressed on the element), {tap: Scope id} (a pointer tap on a graph box),
//       {focus: selector} (focus moves to the element), {render: true} (new data: the bar is drawn again),
//       {hideView: bool} (the "表示" button is not drawn, as under the PC width's CSS), {dispose: true} (leave the screen).
// Prints {runs: {name: [snapshot after the first render, snapshot after each step]}}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, install, json, settle } from "./fake_dom.mjs";

const [assets, requestPath] = process.argv.slice(2);
const request = JSON.parse(readFileSync(requestPath, "utf8"));
const screen = request.screen;
let run = null;
const page = install({
  fetch: async (url) => {
    const m = /^\/api\/v1\/r\/([^/]+\/[^/]+\/[^/]+)\/(structure|revision|scopes\/([^/?]+))/.exec(url);
    if (!m || !run?.docs) return json({ error: { message: "not found" } }, 404);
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
globalThis.ResizeObserver = class {
  observe() {}
  disconnect() {}
};

// The document's listeners as a browser calls them: the capture ones first; stopPropagation ends the call.
const capture = new WeakSet();
const add = globalThis.document.addEventListener;
globalThis.document.addEventListener = (type, fn, opts) => {
  if (opts === true || opts?.capture) capture.add(fn);
  add(type, fn, opts);
};
function toDocument(type, ev) {
  const fns = page.docListeners[type] || [];
  let stopped = false;
  ev.stopPropagation = () => (stopped = true);
  for (const fn of [...fns.filter((f) => capture.has(f)), ...fns.filter((f) => !capture.has(f))]) {
    if (stopped) break;
    fn(ev);
  }
  return ev;
}

// focus() moves the page's focus (and tells the document, focusin); an element the bar's drawing replaced is no longer
// connected; a hidden "表示" button has no box (getClientRects), as under the PC width's CSS
let viewHidden = false;
let current = null; // the run's root
Element.prototype.focus = function focus() {
  globalThis.document.activeElement = this;
  toDocument("focusin", { target: this });
};
Object.defineProperty(Element.prototype, "isConnected", {
  get() {
    return inRoot(current, this);
  },
});
Element.prototype.getClientRects = function getClientRects() {
  return viewHidden && this.getAttribute("data-act") === "view" ? [] : [this.getBoundingClientRect()];
};

const mod = (await import(pathToFileURL(`${assets}/views/${screen}.js`).href)).default;
const reset = await (await import("./shared_state.mjs")).sharedState(assets);

const inRoot = (root, el) => {
  for (let x = el; x; x = x.parent) if (x === root) return true;
  return false;
};
function describe(root, el) {
  if (!el) return null;
  if (!inRoot(root, el)) return "detached";
  const act = el.getAttribute?.("data-act");
  if (!act) return el.dataset?.id ? `box:${el.dataset.id}` : el.tag;
  const v = el.getAttribute("data-mode") ?? el.getAttribute("data-range");
  return `${el.getAttribute("role") === "menuitemradio" ? "item" : "tool"}:${act}${v ? `:${v}` : ""}`;
}

function snap(root) {
  const tools = root.querySelector(".gx-tools");
  const view = tools.querySelector('[data-act="view"]');
  const menu = tools.querySelector(".view-menu");
  const world = root.querySelector(".gx-world");
  return {
    tools: tools.innerHTML,
    expanded: view?.getAttribute("aria-expanded") ?? null,
    menuHidden: menu ? menu.hidden : null,
    active: describe(root, globalThis.document.activeElement),
    selected: world.querySelectorAll(".is-sel").map((el) => el.dataset.id),
    mode: world.dataset.mode ?? null,
    range: world.dataset.range ?? null,
    saved: Object.fromEntries(page.store),
    listeners: Object.fromEntries(["keydown", "pointerdown"].map((t) => [t, (page.docListeners[t] || []).length])),
  };
}

const target = (root, sel) => {
  const el = root.querySelector(sel);
  if (!el) throw new Error(`nothing at ${sel}`);
  return el;
};

async function step(root, s, ctx) {
  if (s.click) target(root, s.click).dispatch("click");
  else if (s.key) {
    const ev = { key: s.key, shiftKey: false, target: globalThis.document.activeElement ?? root, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    toDocument("keydown", ev);
    // a key a menu leaves to the browser: Enter and Space press the focused button
    if (!ev.defaultPrevented && (s.key === "Enter" || s.key === " ") && globalThis.document.activeElement?.tag === "button") globalThis.document.activeElement.dispatch("click");
  } else if (s.pointerdown) toDocument("pointerdown", { target: target(root, s.pointerdown) });
  else if (s.tap) {
    const el = target(root, `.gx-box[data-id="${s.tap}"]`);
    const view = target(root, ".gx-view");
    const ev = { pointerId: 1, pointerType: "mouse", button: 0, clientX: 10, clientY: 10, target: el };
    for (const fn of view.listeners.pointerdown || []) fn(ev);
    for (const fn of view.listeners.pointerup || []) fn({ ...ev, type: "pointerup" });
  } else if (s.focus) target(root, s.focus).focus();
  else if (s.render) {
    if (screen === "graph") {
      ctx.data = { ...ctx.data, revision: `r${Math.random()}` };
      mod.render(root, ctx);
    } else {
      for (const k of Object.keys(run.docs)) run.docs[k] = { ...run.docs[k], revision: `r${Math.random()}` };
      for (const fn of intervals) fn?.();
    }
  } else if (s.hideView !== undefined) viewHidden = s.hideView;
  else if (s.dispose) mod.dispose();
  await settle();
}

const runs = {};
for (const r of request.runs || []) {
  run = structuredClone({ ...r, docs: r.docs ?? request.docs });
  viewHidden = false;
  intervals.length = 0;
  page.store.clear();
  if (screen === "allgraph") reset(request.repos);
  globalThis.document.activeElement = null;
  const root = new Element("main");
  current = root;
  let ctx;
  if (screen === "graph") {
    if (run.saved) page.store.set("specdock.graph.v3", JSON.stringify(run.saved));
    ctx = { data: request.doc, route: { params: new URLSearchParams(""), path: "/r/github.com/o/r/" }, orca: null, repository: "github.com/o/r", baseline: null, navigate: () => {}, href: (p) => p };
  } else {
    if (run.saved) page.store.set("specdock.allgraph.v1", JSON.stringify(run.saved));
    root.setAttribute("data-view", "allgraph");
    ctx = { repository: null, route: { view: "allgraph", params: new URLSearchParams(""), path: "/graph", embed: false }, data: null, repositories: request.repos, embed: false, orca: null, baseline: null, navigate: () => {}, href: (p) => p };
  }
  ctx.current = () => ctx;
  mod.render(root, ctx);
  await settle();
  const shots = [snap(root)];
  let gone = false;
  for (const s of run.steps || []) {
    await step(root, s, ctx);
    if (s.dispose) gone = true;
    shots.push(gone ? { listeners: snap(root).listeners } : snap(root));
  }
  if (!gone) mod.dispose();
  runs[run.name] = shots;
}
process.stdout.write(JSON.stringify({ runs }));
