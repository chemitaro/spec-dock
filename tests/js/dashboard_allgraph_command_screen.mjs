// The cross-repository structure's command lines and bands on the page (iss-00617 T-05), with the fake DOM and the
// fake orca in its summary mode.
//   node dashboard_allgraph_command_screen.mjs <dashboard assets dir> <request.json>
// request: {runs: [{name, repos: [list API repository], docs: {key: structure document}, range?,
//           orca: false | {summary, order}, steps: [step]}]}
// step: {summary, order?} (orca-web's news with this summary), {news: true} (news with the same summary),
//       {orcaStatus: "unreachable" | "ok" | …} (the reader's status, then news), {expire: true} (the kept summary expires,
//       then news; iss-00721: run.orca.command gives the fake reader commandSummary),
//       {flip: {summary?, worktree, paths: [a, b]}} (the summary given, then from now on each read of it moves that
//       worktree to the other path: the same summary object whose places differ each time, F-05), {tap: selector}, {click: selector},
//       {key: "Escape" | "Enter" | " ", on: selector?}, {wheel: {dx, dy}} (the reader pans: A.moved), {range: name},
//       {advance: ms} (the motion's clock, iss-00646), {hidden: bool}, {tell: {sel, hit}} (IntersectionObserver's answer),
//       {longTask: ms} (iss-00724: a long task of the page, with run.longTasks)
// iss-00655: wheel also takes {mode (deltaMode), wy (wheelDeltaY), shift, ctrl, x, y}; key takes shift, and on: "main"
// (the screen's container) or "input" (an input in the graph area); {viewHidden: bool} hides the graph area.
// run.io: the page has an IntersectionObserver (the fake one of fake_motion.mjs); without it, none (F-01).
// run.styled: the screen's CSS is in effect (.gx is position: absolute), as in a browser: the first view is placed at the
// first draw, not by the page's wait for its CSS, whose limit is the real clock's (iss-00664).
// Prints {runs: {name: [snapshot after the first render, after each step]}}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, fakeOrca, giveAgentNames, hooks, install, json, settle } from "./fake_dom.mjs";
import { installMotion } from "./fake_motion.mjs";

const [assets, requestPath] = process.argv.slice(2);
const request = JSON.parse(readFileSync(requestPath, "utf8"));
let run = null;
const page = install({
  fetch: async (url) => {
    const m = /^\/api\/v1\/r\/([^/]+\/[^/]+\/[^/]+)\/(structure|revision|scopes\/([^/?]+))/.exec(url);
    if (!m) return json({ error: { message: "not found" } }, 404);
    const [, key, op] = m;
    const doc = run.docs[key];
    if (run.scope && m[3] === run.scope.id) return json({scope:run.scope, details:{}});
    if (op === "revision") return json({ revision: doc?.revision ?? null });
    if (op === "structure") return doc ? json(doc) : json({ error: { message: "not found" } }, 404);
    return json({ error: { message: "not found" } }, 404);
  },
});
const motion = installMotion(page);
const plainStyle = globalThis.getComputedStyle;
const styledStyle = (el) => ({ ...plainStyle(el), position: el?.classList?.contains("gx") ? "absolute" : "" });
// the page's clock moves with the motion's clock too: wheels an advance apart are not one stroke (iss-00655 D-02)
const realNow = performance.now.bind(performance);
let skew = 0;
performance.now = () => realNow() + skew;
// the bar above the graph is 40px tall; the graph area is the fake's 1200 × 800
// the panel is as tall as its --pn-h (the phone sheet, iss-00650)
const sheetRect = (el) => {
  const h = parseFloat(el.style.getPropertyValue("--pn-h"));
  return Number.isFinite(h) ? { left: 0, top: innerHeight - h, right: innerWidth, bottom: innerHeight, width: innerWidth, height: h } : null;
};
hooks.rect = (el) =>
  el.classList?.contains("panel")
    ? sheetRect(el)
    : ["gx-next", "gx-tools", "ax-sum"].some((c) => el.classList?.contains(c))
      ? { left: 0, top: 0, right: 100, bottom: 40, width: 100, height: 40 }
      : null;
globalThis.setInterval = () => 0;
globalThis.clearInterval = () => {};
const { sharedState } = await import("./shared_state.mjs");
const allgraph = (await import(pathToFileURL(`${assets}/views/allgraph.js`).href)).default;
const reset = await sharedState(assets);

const ids = new WeakMap();
let next = 0;
const idOf = (el) => {
  if (!el) return null;
  if (!ids.has(el)) ids.set(el, ++next);
  return ids.get(el);
};
const px = (style, name) => {
  const m = new RegExp(`(?:^|;)${name}:(-?[\\d.]+)px`).exec(style || "");
  return m ? Number(m[1]) : null;
};

function snap(root) {
  const q = (sel) => root.querySelector(sel);
  const world = q(".gx-world");
  const panel = q(".panel");
  const iframe = panel.querySelector("iframe");
  const kids = world.children.filter((c) => c instanceof Element);
  const sections = kids.filter((c) => c.classList.contains("ax-repo")).map((s) => {
    const body = s.elements.find((el) => el.classList.contains("ax-body")) ?? null;
    const st = s.getAttribute("style");
    const bs = body?.getAttribute("style") ?? null;
    return {
      key: s.dataset.repo,
      kind: s.dataset.kind,
      id: idOf(s),
      x: px(st, "left"), y: px(st, "top"), w: px(st, "width"), h: px(st, "height"),
      body: body ? { x: px(st, "left") + px(bs, "left"), y: px(st, "top") + px(bs, "top") } : null,
      boxes: body ? Object.fromEntries(body.querySelectorAll(".gx-box").map((b) => {
        const bst = b.getAttribute("style");
        return [b.dataset.id, { x1: px(bst, "left"), y1: px(bst, "top"), x2: px(bst, "left") + px(bst, "width"), y2: px(bst, "top") + px(bst, "height") }];
      })) : {},
    };
  });
  const classes = (sel, key) => Object.fromEntries(world.querySelectorAll(sel).map((el) => [el.dataset[key], el.classes().filter((c) => c.startsWith("is-")).join(" ")]));
  const audit = globalThis.window.specdockCmdAudit?.() ?? null;
  const stats = globalThis.window.specdockAllGraphStats ?? null;
  const m = /translate\((-?[\d.]+)px, (-?[\d.]+)px\) scale\(([\d.]+)\)/.exec(world.style.transform || "");
  return {
    layers: kids.filter((c) => !c.classList.contains("ax-repo")).map((c) => c.getAttribute("class")),
    html: world.innerHTML,
    sections,
    cmd: idOf(q(".gx-cmd")),
    top: idOf(q(".gx-cmd-top")),
    band: idOf(q(".gx-band")),
    layerTags: world.querySelectorAll(".gx-cmd, .gx-cmd-top, .gx-band-cr").map((el) => el.tag),
    svgSizes: world.querySelectorAll(".gx-cmd svg, .gx-cmd-top svg").map((sv) => [sv.getAttribute("width"), sv.getAttribute("height")]),
    phases: world.querySelectorAll(".cl-ph").length,
    still: q(".gx-view").classList.contains("is-still"),
    busy: q(".gx-view").classList.contains("is-busy"), // iss-00724
    label: q(".gx-view").getAttribute("aria-label"),
    keyPrevented,
    off: world.querySelectorAll(".is-off").length,
    observed: motion.observed(world),
    size: [world.style.width, world.style.height],
    t: m ? { tx: Number(m[1]), ty: Number(m[2]), s: Number(m[3]) } : null,
    lines: classes(".gx-cmd .cl", "id"),
    paths: Object.fromEntries(world.querySelectorAll(".gx-cmd .cl").map((g) => [g.dataset.id, g.querySelector(".cl-glow, .cl-line").getAttribute("d")])),
    // iss-00648: the tip of each line's arrowhead, what its ends picture holds and the band children's rings
    arrows: Object.fromEntries(world.querySelectorAll(".gx-cmd-top .cl").filter((g) => g.querySelector(".cl-arrow")).map((g) => {
      const n = g.querySelector(".cl-arrow").getAttribute("d").match(/-?[\d.]+/g).map(Number);
      return [g.dataset.id, [n[2], n[3]]];
    })),
    endParts: Object.fromEntries(world.querySelectorAll(".gx-cmd-top .cl").map((g) => [g.dataset.id, g.children.filter((c) => c instanceof Element).map((c) => c.getAttribute("class"))])),
    bandMarks: classes(".gx-band-cr .cl", "id"),
    dots: world.querySelectorAll(".cl-dot").length,
    leads: world.querySelectorAll(".gx-band-lead").map((el) => ({ text: el.textContent, style: el.getAttribute("style") })),
    bandItems: world.querySelectorAll(".gx-band-item").map((it) => {
      const st = it.getAttribute("style");
      return {
        label: it.querySelector(".gx-band-lab").textContent, x: px(st, "left"), y: px(st, "top"), w: px(st, "width"), h: px(st, "height"),
        // iss-00668: the Unscoped row's badge and count
        badge: it.querySelector(".gx-band-badge")?.dataset.badge ?? null,
        count: it.querySelector(".gx-band-count")?.textContent ?? null,
        countTitle: it.querySelector(".gx-band-count")?.getAttribute("title") ?? null,
        idle: it.classList.contains("is-idle"),
      };
    }),
    pressed: Object.fromEntries(world.querySelectorAll("[data-cmd-agent]").map((b) => [b.dataset.cmdAgent, b.getAttribute("aria-pressed")])),
    selected: world.querySelectorAll(".is-sel").map((el) => el.dataset.id),
    panel: {
      open: panel.classList.contains("is-open"),
      detailHref: panel.querySelector("a.is-primary")?.getAttribute("href") ?? null,
      agent: panel.dataset.cmdAgent ?? null,
      iframe: iframe ? { id: idOf(iframe), src: iframe.getAttribute("src") } : null,
      tab: panel.querySelector('[aria-selected="true"]')?.dataset?.pnTab ?? null,
      bodyTab: panel.querySelector(".pn-body")?.getAttribute("data-tab") ?? null,
      snap: panel.dataset.snap ?? null,
      pnH: panel.style.getPropertyValue("--pn-h") || null,
      grab: panel.querySelector(".pn-grab")?.tag ?? null,
      clean: panel.querySelector(".pn-clean") ? true : false,
      // iss-00668: the worktree of a pressed item of an Unscoped row
      wt: panel.dataset.cmdWt ?? null,
      head: panel.querySelector(".pn-head b")?.textContent ?? null,
      dd: panel.querySelectorAll(".pn-wt dd").map((d) => d.textContent),
      openBtn: panel.querySelector(".pn-wt-open script")?.dataset.worktree ?? null,
      list: panel.querySelectorAll(".pn-wt-list li").map((li) => li.textContent),
      agentTexts: panel.querySelectorAll("[data-wt-agent]").map((b) => b.textContent), // iss-00676: the kinds by name
    },
    rowKeys: world.querySelectorAll(".gx-band-lab").map((b) => b.dataset.cmdWt ?? b.dataset.cmdFold ?? null),
    leadTexts: world.querySelectorAll(".gx-band-lead").map((el) => [el.textContent, el.getAttribute("title")]),
    legend: q(".legend").innerHTML.includes("指揮（親 → 子）"),
    stats: stats ? { layouts: stats.layouts, composes: stats.composes ?? null } : null,
    audit: audit && Object.fromEntries(Object.entries(audit).map(([k, v]) => [k, typeof v === "number" ? v : Array.isArray(v) ? v : typeof v])),
    motion: audit?.motion ?? null,
  };
}

let keyPrevented = null; // whether the last key step was prevented (iss-00655)
const target = (root, sel) => {
  const el = root.querySelector(sel);
  if (!el) throw new Error(`nothing at ${sel}`);
  return el;
};

async function step(root, s, orca) {
  keyPrevented = null;
  if (s.summary !== undefined) {
    orca.summary = orca.plainSummary;
    orca.set({ summary: s.summary, order: s.order });
    orca.news();
  } else if (s.news) orca.news();
  else if (s.orcaStatus) {
    orca.setStatus(s.orcaStatus);
    orca.news();
  } else if (s.expire) {
    orca.expire();
    orca.news();
  } else if (s.flip) {
    orca.summary = orca.plainSummary;
    if (s.flip.summary) orca.set({ summary: s.flip.summary });
    const doc = orca.plainSummary();
    const wt = doc.worktrees.find((w) => w.id === s.flip.worktree);
    let i = 0;
    orca.summary = () => {
      wt.path = s.flip.paths[i++ % 2];
      return doc;
    };
    orca.news();
  } else if (s.tap) {
    const el = target(root, s.tap);
    const view = target(root, ".gx-view");
    const ev = { pointerId: 1, pointerType: "mouse", button: 0, clientX: 10, clientY: 10, target: el };
    for (const fn of view.listeners.pointerdown || []) fn(ev);
    for (const fn of view.listeners.pointerup || []) fn({ ...ev, type: "pointerup" });
  } else if (s.click) target(root, s.click).dispatch("click");
  else if (s.sheet) {
    // a finger on the panel: down, three moves, up (iss-00650 D-03)
    const panel = target(root, ".panel");
    const el = root.querySelector(s.sheet.on);
    if (!el) return; // nothing to hold: the shot shows the panel as it is
    const ev = { pointerId: 3, pointerType: "touch", button: 0, target: el };
    const y0 = 700;
    for (const fn of panel.listeners.pointerdown || []) fn({ ...ev, clientY: y0 });
    for (const k of [1, 2, 3]) for (const fn of panel.listeners.pointermove || []) fn({ ...ev, clientY: y0 - (s.sheet.dy * k) / 3 });
    for (const fn of panel.listeners.pointerup || []) fn({ ...ev, type: "pointerup", clientY: y0 - s.sheet.dy });
    await new Promise((r) => setTimeout(r, 0)); // the click that ends a drag is not a tap
  } else if (s.grab) root.querySelector(".panel .pn-grab")?.dispatch("click");
  else if (s.key) {
    let el;
    if (s.on === "main") el = root;
    else if (s.on === "input") el = root.querySelector(".gx-view > input") ?? target(root, ".gx-view").appendChild(new Element("input"));
    else el = s.on ? target(root, s.on) : target(root, ".gx-view");
    const ev = { key: s.key, shiftKey: !!s.shift, target: el, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    for (const fn of page.docListeners.keydown || []) fn(ev);
    keyPrevented = ev.defaultPrevented;
  } else if (s.wheel) {
    const view = target(root, ".gx-view");
    const w = s.wheel;
    const ev = { deltaX: w.dx, deltaY: w.dy, shiftKey: !!w.shift, ctrlKey: !!w.ctrl, metaKey: false, clientX: w.x ?? 0, clientY: w.y ?? 0, preventDefault() {} };
    if (w.mode !== undefined) ev.deltaMode = w.mode;
    if (w.wy !== undefined) ev.wheelDeltaY = w.wy;
    for (const fn of view.listeners.wheel || []) fn(ev);
  } else if (s.range) target(root, `[data-act="range"][data-range="${s.range}"]`).dispatch("click");
  else if (s.viewHidden !== undefined) target(root, ".gx-view").hidden = s.viewHidden;
  else if (s.advance) {
    skew += s.advance;
    motion.advance(s.advance);
  }
  else if (s.longTask) motion.longTask(s.longTask); // iss-00724: the page's long task of this many ms
  else if (s.hidden !== undefined) motion.setHidden(s.hidden);
  else if (s.tell) motion.tell(s.tell.sel, s.tell.hit);
  await settle();
  page.flushFrames();
  await settle();
}

const out = {};
for (const r of request.runs) {
  run = structuredClone(r);
  globalThis.innerWidth = run.width ?? 1440;
  globalThis.innerHeight = run.height ?? 900;
  page.store.clear();
  motion.reset();
  motion.useObserver(!!run.io);
  motion.useLongTasks(!!run.longTasks); // iss-00724
  globalThis.getComputedStyle = run.styled ? styledStyle : plainStyle;
  reset(run.repos, { value: run.range ?? "next" });
  const root = new Element("main");
  root.setAttribute("data-view", "allgraph");
  let orca = null;
  if (run.orca !== false) {
    orca = fakeOrca({}, { command: !!run.orca?.command });
    orca.plainSummary = orca.summary;
    if (run.orca?.summary) orca.set({ summary: run.orca.summary, order: run.orca.order });
    if (run.orca?.names) giveAgentNames(orca); // iss-00674
  }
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
  allgraph.render(root, ctx);
  await settle();
  page.flushFrames();
  await settle();
  const shots = [snap(root)];
  for (const s of run.steps || []) {
    await step(root, s, orca);
    shots.push(snap(root));
  }
  const view = root.querySelector(".gx-view");
  allgraph.dispose();
  const left = { observed: motion.observed(null).live, timers: motion.pending(), listeners: (page.docListeners.visibilitychange || []).length, still: view.classList.contains("is-still"), busy: view.classList.contains("is-busy"), longWatching: motion.longWatching() };
  out[r.name] = { shots, audit: globalThis.window.specdockCmdAudit ? "left" : "gone", left };
}
process.stdout.write(JSON.stringify({ runs: out }));
