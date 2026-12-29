// The cross-repository structure (`/graph`, iss-00614; Epic epic-00612 R-04 to R-09): every shown repository's
// structure graph in one world, each inside a repository frame, the frames nested as the main checkouts' paths
// contain one another (the list API's parent; no directory name means anything, iss-00635). Every chosen repository is
// read and drawn, however many there are; what the reader looks at keeps its place while the others arrive (keepPlace).
//
// Each repository keeps the structure graph's own placement (graph/layout.js, nest), lines (graph/router.js) and parts
// (graph/draw.js); graph/../allgraph/compose.js only places the frames. The selection, the panel, the dependency lines
// and orca-web's marks stay inside one repository; the command lines of orca-web's agents run across the frames
// (iss-00617, allgraph/command.js and graph/command_view.js). This screen never records "seen".
import * as api from "../core/api.js";
import { range as shared } from "../core/range.js";
import { atPath } from "../core/route.js";
import { shortNames } from "../core/repositories.js";
import { cardOf, limited, readStructure, structureOf } from "../core/store.js";
import { graphInput, index, layout, markSpots, nodeMarkRows, routeLayout } from "./graph/layout.js";
import { audit, svg as edgeSvg, svgMerged } from "./graph/router.js";
import * as M from "./graph/marks.js";
import * as D from "./graph/draw.js";
import { compactNeeds, headsDiffer, tallNeeds } from "./graph/measure.js";
import { REPO, bodyWidth, compose } from "./allgraph/compose.js";
import { planArrange } from "./allgraph/arrange.js";
import { createRoutePool } from "./allgraph/route_pool.js";
import { ARRANGE, keepCurrent, keepsPlan, scaleOf, wrapsKey } from "./graph/arrange.js";
import { moveItems, reducedMotion } from "./graph/move.js";
import { bandShape, crossKey, crossModel, crossPlace } from "./allgraph/command.js";
import { commandPairs } from "./graph/command.js";
import * as CV from "./graph/command_view.js";
import { bindViewInput } from "./graph/view_input.js";
import { bindViewMenu } from "./graph/view_menu.js";
import { splitNotices } from "./allgraph/notices.js";
import { memoryFor } from "./_shared/agents_logic.js";
import { mem } from "./_shared/agents_tab.js";
import { createScopePanel, SHEET_GRAB } from "./_shared/panel.js";
import { createOrcaWatch, markAgentAt, markIds, paintOrcaMarks } from "./_shared/orca_marks.js";
import { slotWorktree } from "./_shared/orca_logic.js";
import { covers, levelOf, liteBoxHtml, liteChipHtml, liteFrameHtml, meets, pick, windowOf } from "./allgraph/virtual.js";
import { overviewWarnings } from "./_shared/logic.js";

const { esc, ic, stateIcon } = M;
const PHONE = 640;
const STEP_MS = 50; // the lay-outs of one step end after this long, then the world is drawn once
const ORDER_MS = 1000; // a visit's graphs appear from the top; one that is slower than this is no longer waited for
const RESIZE_SETTLE = 200; // ms the window's size must hold before the frames are composed again (as graph.js)
const ARRANGE_TRIES = 3; // iss-00693 D-08: a press goes on again at most this often; the last routes on the page (F-04)
const LIGHT_IDLE_MS = 3000; // iss-00696 D-08: a touch device's one routing worker stops after this long with no work
const REFRESH_MS = 5000; // the revisions are read this often while the page is seen (R-08)
const EMPTY = "表示しているリポジトリがありません。`spec-dock dashboard list` で確かめてください。";
const NONE = "これから進める Scope は、どのリポジトリにもありません。全体で、終わったものを見られます。";
const LINES = {
  loading: "読み込んでいます…",
  empty: "Scope はまだありません",
  quiet: "この範囲で見せる Scope はありません",
};

const A = {
  range: "now", // core/range.js keeps it
  hl: null, // the state chip pressed
  detailOpen: false,
  sel: null, // {repo, id}
  path: null, // {upDirect, downDirect, related, roots, doc} of the selection
  token: 0,
  docState: "loading",
  docRevision: null,
  cleanup: false, // the panel shows a repository's cleanup list: {repo, list}
  pn: null,
  panelRepo: null,
  legend: false,
  s: 1,
  tx: 0,
  ty: 0,
  moved: false, // the reader has panned, zoomed, fitted or picked a Scope: no automatic zoom
  jumped: false, // a graph appeared above whose repository is still read: the view no longer starts at the top
  shown: null, // the last drawing, {comp, centres: every Scope's centre in the world}, for keepPlace
  ordered: 0, // the timer of ORDER_MS; 0: the graphs appear as they come
  flow: [], // the listed repositories from the top down, a parent before its children
  list: null, // the listed repositories and their parents as drawn (listKey)
  width: 0, // the graph area's width at 100% the frames were composed for
  height: 0,
  comp: null, // the last compose() result
  plain: null, // compose() of the same moment without a band: the frames shown and their bodies (iss-00617 D-02)
  sizes: null, // the sizes the frames were composed with
  // iss-00617: the command lines and the bands
  cmdKey: null, // crossKey of the lines drawn; the same key draws nothing again
  motion: null, // the lines' stopping while the graph moves, off the area and at the back (iss-00646 D-03)
  cmdModel: null, // the last crossModel drawn, or null without a pair
  cmdSel: null, // the agent whose lines stand out
  agentPanel: null, // the band's agent whose chat the panel shows
  wtPanel: null, // iss-00668: the key of the Unscoped row's item whose worktree the panel shows
  shape: null, // the bands' shape the frames are to be composed with (bandShape), or null without a band
  shapeRedo: 0, // the frames composed again for a new shape with the same places' inputs (F-05)
  shapeInput: null, // the key of those inputs
  ctx: null,
  root: null,
  el: null,
  ro: null,
  rowsRaf: 0,
  timer: 0,
  queued: false, // a lay-out step waits for its setTimeout
  fromRows: false,
  // iss-00683 D-03: the widths "整えて収める" chose, {outer, graph, limits, breaks, ctx, moved, view: {w, h}}, or null
  plan: null,
  lastArrange: null, // the last press: {measures, composes, ms, same, kept, predicted, scale}
  resizePending: false, // a new size came while the repositories were loading or laid out: choose again after them
  anim: null, // D-06: the moving of a new arrangement, {finish, cancel}
  menu: null, // iss-00685 D-03: the bar's "表示" menu (graph/view_menu.js)
  // iss-00693 D-03, D-04: the routing workers (null without them), the press waiting for their routings and its number
  pool: null,
  pending: null, // {gen, plan, res, keep, resize, t0, ctx, view, width, content, last}
  gen: 0,
  again: null, // the press's intent to go on once the repositories are laid out ({resize, ctx, again: true}), D-08
  // iss-00693 D-08: the press "整えて収める" (or reapply's choice) until it is drawn or cancelled,
  // {kind: "fit", resize, ctx, tries, waiting}: tries counts the times it went on again (at most 3, the third routes on
  // the page); waiting: it waits for the room to be seen (F-03). againTimer: the one reserved going on (setTimeout).
  intent: null,
  againTimer: 0,
  settling: false, // the room's size changed and has not held for RESIZE_SETTLE yet
  prepared: null, // D-05: the search made ahead of a press, {key, res}
  prepTimer: null, // the idle callback (or timeout) asked for prepare(), {idle, id}
  // iss-00696 D-01, D-04, D-05: a touch device draws each graph's parts near the seen part of the world only (light);
  // win: the world's rectangle drawn (null: every part), level "detail" | "lite", full: edgeAudit draws every part,
  // moving: a new arrangement moves (the window is not made again on its way)
  light: false,
  win: null,
  level: null,
  full: false,
  moving: false,
  at: null, // the address's ?at=
  want: null, // that repository until its frame was brought into view, or the reader moved the view
};
// repository key → {item, status, structure, failure, revision, ix, desc, eg, sig, marks, rowsRedo, warnings, html,
// measures, routes, inflight, abort: ends its reads}; iss-00693 D-02: measures "contentKey|W" → the unrouted size, routes "contentKey|wraps" →
// a routed result, inflight "contentKey|wraps" → the routing asked for and not back yet
const R = new Map();
const MEASURES_MAX = 128; // unrouted sizes kept per repository (the oldest go first)
const ROUTES_MAX = 4; // routed results kept per repository (the least recently used go first)
const ROUTES_MAX_LIGHT = 2; // iss-00696 D-08: on a touch device (arrange, rewrap, arrange still reuses its routing)
const stats = { layouts: 0, loads: 0, composes: 0, measures: 0, reuses: 0, repos: {} };

const isPhone = () => (A.root?.clientWidth || innerWidth) <= PHONE;
const seenWidth = () => Math.max(1, (A.el?.view.clientWidth || innerWidth) - 16);
const seenHeight = () => Math.max(1, (A.el?.view.clientHeight || innerHeight) - 16);
const items = () => A.ctx?.repositories || [];
const listKey = () => items().map((it) => `${it.repository}>${it.parent ?? ""}`).join(",");
// The Scope one repository's graph is narrowed to: ?at=<repository>&focus=<Scope>, or null.
function focusOf(key) {
  const params = A.ctx?.route?.params;
  return params?.get("at") === key ? params.get("focus") || null : null;
}
// The laid-out graphs outlive the screen: coming back to the same structure lays out nothing again.
const LAID = new Map(); // repository -> {structure, measures, routes, marks, heads}
let left = null; // the visit before, {list, view: its camera and drawing {s, tx, ty, moved, jumped, shown}}
// A repository leaves the screen: its reads end and its layouts are kept.
function letGo(key) {
  const { abort, structure, measures, routes, marks, heads } = R.get(key);
  abort.abort(new Error("left"));
  if (structure) LAID.set(key, { structure, measures, routes, marks, heads });
  R.delete(key);
}
const count = (key, what) => {
  const c = (stats.repos[key] ||= { layouts: 0, loads: 0, reuses: 0 });
  c[what]++;
  stats[what]++;
};

// A repository's own context for the panel and its redraws (D-06): the shell's ctx with this repository and its
// structure, also when the panel draws again from current().
function repoCtx(key) {
  const shell = A.ctx;
  return {
    ...shell,
    repository: key,
    data: R.get(key)?.structure ?? null,
    current: () => {
      const c = shell.current?.();
      return c ? { ...c, repository: key, data: R.get(key)?.structure ?? null } : null;
    },
  };
}

// The drawing context of graph/draw.js for one repository (the selection's path only in the selected one).
function dc(key) {
  const r = R.get(key);
  const mine = A.sel?.repo === key;
  return { data: r.structure, ix: r.ix, desc: r.desc, cleanup: D.cleanupMap(r.structure), range: A.range, path: mine ? A.path : null, sel: mine ? A.sel.id : null };
}

// --- orca-web's marks and the rows of agents (iss-00620, per repository) ------------------------------------------

function paintOrca() {
  if (!A.el || !A.ctx) return;
  // iss-00696 R-05: a part that has come to take a mark is drawn before the marks are drawn and measured
  if (A.light && syncBodies()) paint();
  for (const [key, body] of bodies()) {
    const r = R.get(key);
    if (r?.structure) paintOrcaMarks(body, A.ctx, r.structure);
  }
  A.pn?.refreshOrca();
  checkRows();
  paintCommand();
}
function onOrcaNews() {
  for (const r of R.values()) r.rowsRedo = 0;
  paintOrca();
}
const orcaWatch = createOrcaWatch(onOrcaNews);

function measureMarks(root) {
  const view = A.el?.view;
  if (!root || !view || view.hidden || !view.clientWidth) return null;
  const px = (el) => Math.ceil((el.getBoundingClientRect().width / A.s) * 10) / 10;
  const out = {};
  for (const slot of root.querySelectorAll("[data-orca-scope]")) {
    const marks = [...slot.querySelectorAll(".orca-mark")];
    if (!marks.length) continue;
    const list = slot.querySelector(".orca-marks");
    const style = list ? getComputedStyle(list) : null;
    if (!style || style.flexWrap !== "wrap") return null;
    const items = marks.map(px);
    if (items.some((w) => !(w > 0))) return null;
    out[slot.dataset.orcaScope] = { items, gap: parseFloat(style.columnGap) || 0 };
  }
  return out;
}

// After the marks are drawn: lay out again only the repositories whose rows of agents differ from their layout, at most
// twice per news or render (F-03 of iss-00620), keeping the zoom and the position.
function checkRows() {
  if (!A.el || A.anim) return; // iss-00683 D-06: not while the frames move; the end measures once
  const redo = [];
  for (const [key, body] of bodies()) {
    const r = R.get(key);
    if (!r?.eg) continue;
    const m = measureMarks(body);
    const h = compactNeeds(body, A.s); // iss-00627: the compact frames' contents, on the same count
    if (!m && !h) continue;
    const rows = !!m && r.eg.layout.nodes.some((n) => ["box", "frame"].includes(n.type) && nodeMarkRows(n, m[n.id]) !== (n.rows ?? 1));
    const differ = rows || headsDiffer(r.eg.layout.nodes, h);
    if (m) r.marks = m;
    if (h) r.heads = tallNeeds(r.eg.layout.nodes, h);
    if (!differ || r.rowsRedo >= 2) continue;
    r.rowsRedo++;
    r.sig = null;
    if (useWorker(r)) queue();
    else redo.push(key);
  }
  if (!redo.length) return;
  A.fromRows = true;
  try {
    for (const key of redo) layoutRepo(key);
    draw();
  } finally {
    A.fromRows = false;
  }
}

function onMarksResize() {
  if (A.rowsRaf || A.anim) return;
  A.rowsRaf = requestAnimationFrame(() => {
    A.rowsRaf = 0;
    checkRows();
    paintCommand(); // the marks' widths alone can move the lines' ends
  });
}

// --- The command lines and the bands (iss-00617 D-05) -------------------------------------------------------------
// Which Orca agent directs which, across the repository frames: a band below each frame's heading for the ends in that
// repository but in no drawn Scope, and the band "ほかの場所" above every frame for the worktrees of no shown repository.
// The ends come from each repository's layout, its measured marks and the order the component drew them
// (allgraph/command.js); the DOM is never measured for them.

const bandMarks = new WeakMap(); // a band slot -> the key of the marks drawn in it
// The summary for the lines, the bands and the panels read from it: the reader's kept one while Orca is not ok for a
// while (iss-00721 R-02); a reader without commandSummary gives it only while ok (F-04).
const summaryNow = () => {
  const o = A.ctx?.orca;
  if (!o) return null;
  if (typeof o.commandSummary === "function") return o.commandSummary() ?? null;
  return o.status?.() === "ok" ? o.summary?.() ?? null : null;
};

// The recorded agent ids of a repository's mark slots, {Scope id: [id, …]} (iss-00621 markIds).
function slotIds(body) {
  const out = {};
  for (const slot of body?.querySelectorAll("[data-orca-scope]") || []) {
    const ids = markIds(slot);
    if (ids) out[slot.dataset.orcaScope] = ids;
  }
  return out;
}

// Every listed repository for allgraph/command.js, in the list's order: its structure (null while not read), its
// layout and routes when its frame shows its graph, its measured marks and their recorded ids.
function cmdRepos() {
  const body = new Map(bodies());
  return items().map(({ repository: key }) => {
    const r = R.get(key);
    const graph = !!r?.eg && A.plain?.frames.get(key)?.body.kind === "graph";
    return {
      key,
      structure: r?.structure ?? null,
      ix: r?.ix ?? null,
      eg: r?.eg ?? null,
      layout: graph ? r.eg.layout : null,
      routes: graph ? r.eg.routes : [],
      graph,
      marks: r?.marks ?? null,
      ids: body.has(key) ? slotIds(body.get(key)) : null,
    };
  });
}

const visibleWith = (keep) => new Set(compose(items(), A.sizes || {}, { range: A.range, width: A.width, keep, plan: A.plan }).order);

// After the marks: the lines and the bands from the current summary. A new shape of the bands composes the frames again
// (at most twice for the same places' inputs, F-05); the same inputs draw nothing again.
function paintCommand() {
  if (!A.el || !A.ctx || !A.comp || !A.plain) return;
  const summary = summaryNow();
  const repos = cmdRepos();
  const visible = A.plain.order;
  const range = A.range;
  const key = crossKey({ summary, repos, comp: A.comp, visible, range });
  if (key === A.cmdKey) {
    paintBandMarks();
    return;
  }
  // iss-00668 D-06: each frame's Unscoped row comes from git and the summary, with no pair too; every range draws its
  // lines by one rule (iss-00676 D-02)
  const pairs = commandPairs(summary);
  const placed = crossPlace(pairs, { repos, summary, visible: new Set(visible), visibleWith, orderOf: CV.orderOf(A.ctx.orca?.marks?.()) });
  if (!placed.pairs.length && !placed.rows.size) {
    if (A.shape) {
      // F-01: no pair and no row: the frames as they are without a band
      A.shape = null;
      draw();
      return;
    }
    A.cmdKey = key;
    clearCommand();
    dropGone(summary);
    paintCmdSel();
    if (A.wtPanel || A.agentPanel) renderPanel();
    return;
  }
  const input = crossKey({ summary, repos, comp: null, visible, range });
  if (input !== A.shapeInput) {
    A.shapeInput = input;
    A.shapeRedo = 0;
  }
  const shape = bandShape(placed.rows, placed.keep);
  if (shape.key !== A.shape?.key && A.shapeRedo < 2) {
    A.shape = shape;
    A.shapeRedo++;
    draw();
    return;
  }
  // the shape the frames have, or F-05's limit: the rows without a band in the frames draw none of their pairs
  A.cmdKey = key;
  const model = crossModel({ comp: A.comp, repos, placed, spotsOf: (node, k) => spotsFor(repos, node, k) });
  drawCommand(model);
  dropGone(summary);
  paintCmdSel();
  paintBandMarks();
  if (A.wtPanel || A.agentPanel) renderPanel(); // the item's worktree in the panel follows its row (or closes with its item), a chat's heading its agent's name
}

function spotsFor(repos, node, k) {
  const r = repos.find((x) => x.key === k);
  const m = r?.marks?.[node.id];
  const ids = r?.ids?.[node.id];
  return m && ids ? markSpots(node, { ...m, ids }) : null;
}

// No pair (F-01): no layer, no band; the world is as it was.
function clearCommand() {
  if (A.el) CV.removeLayers(A.el.world);
  A.motion?.watch(null);
  A.cmdModel = null;
}

function drawCommand(model) {
  const w = A.el.world;
  CV.removeLayers(w);
  A.cmdModel = model;
  const html = CV.layersHtml(model);
  // the layers stack by their z-index (graph.css) over the frames and under the boxes; the DOM's order is free
  w.appendChild(CV.element(html.cmd));
  w.appendChild(CV.element(html.top));
  if (html.band) w.appendChild(CV.element(html.band));
  A.motion?.watch(w);
}

function paintBandMarks() {
  CV.paintBandMarks(A.el?.world.querySelector(".gx-band"), A.cmdModel, A.ctx?.orca?.marks?.(), bandMarks);
}

function paintCmdSel() {
  CV.paintCmdSel(A.el?.world, A.cmdModel, A.cmdSel);
}

// A chosen agent that left the summary is chosen no more; its chat closes.
function dropGone(summary) {
  if (A.cmdSel && !CV.findAgent(summary, A.cmdSel)) A.cmdSel = null;
  if (A.agentPanel && !CV.findAgent(summary, A.agentPanel)) {
    A.agentPanel = null;
    renderPanel();
  }
}

// A band agent pressed (a tap, Enter or Space): its lines and its chat in the panel; the same agent again closes them.
function pressBandAgent(id) {
  if (!id) return;
  if (A.agentPanel === id) {
    closeAgentPanel();
    return;
  }
  if (A.sel) select(null);
  A.cleanup = false;
  A.wtPanel = null;
  A.cmdSel = id;
  A.agentPanel = id;
  paintCmdSel();
  renderPanel();
}

// An Unscoped row's item pressed (its label or "+N", iss-00668 D-06): its worktree in the panel; again closes it.
function pressBandItem(key) {
  if (!key) return;
  if (A.wtPanel === key) {
    closeWtPanel();
    return;
  }
  if (A.sel) select(null);
  A.cleanup = false;
  A.agentPanel = null;
  A.cmdSel = null;
  paintCmdSel();
  A.wtPanel = key;
  renderPanel();
}

function closeWtPanel() {
  A.wtPanel = null;
  renderPanel();
}

// The panel's close, whatever it shows: its close button and the phone sheet pulled down (iss-00650 D-03).
function closePanel() {
  if (A.wtPanel) closeWtPanel();
  else if (A.agentPanel) closeAgentPanel();
  else if (A.cleanup) {
    A.cleanup = false;
    renderPanel();
  } else if (A.detailOpen) {
    const restore = A.el.panel.contains(document.activeElement);
    A.detailOpen = false;
    renderPanel();
    if (restore) refocus(A.sel);
  }
}

function closeAgentPanel() {
  A.agentPanel = null;
  A.cmdSel = null;
  paintCmdSel();
  renderPanel();
}

function renderAgentPanel(panel) {
  const ok = CV.renderAgentPanel(panel, { id: A.agentPanel, summary: summaryNow(), model: A.cmdModel, orca: A.ctx?.orca, hide: () => A.pn.hide() });
  if (!ok) {
    A.agentPanel = null;
    return false;
  }
  A.el.gx.dataset.panel = "open";
  return true;
}

// The pressed item's worktree (graph/command_view.js). false: the item left its row.
function renderWtPanel(panel) {
  const item = A.cmdModel?.band?.items.find((it) => it.key === A.wtPanel) ?? null;
  if (!item || !CV.renderWorktreePanel(panel, { item, orca: A.ctx?.orca, embed: !!A.ctx?.embed, hide: () => A.pn.hide() })) {
    A.wtPanel = null;
    return false;
  }
  A.el.gx.dataset.panel = "open";
  return true;
}

/**
 * The command lines' check on the page (iss-00617 D-05, R-07): crossModel's audit, the largest distance (px) between a
 * drawn mark and its spot (and a band button's middle and its slot's), the marks whose position is not known, the
 * world's layers, the layers' pointer-events and the headings over the lines (heads).
 */
export function cmdAudit() {
  if (!A.el || !A.comp) return null;
  const w = A.el.world;
  const model = A.cmdModel;
  let drift = 0;
  let missing = 0;
  const repos = cmdRepos();
  for (const [key, body] of bodies()) {
    const r = R.get(key);
    const f = A.comp.frames.get(key);
    if (!r?.eg || !f) continue;
    const at = new Map(r.eg.layout.nodes.map((n) => [n.id, n]));
    for (const slot of body.querySelectorAll("[data-orca-scope]")) {
      const marks = [...slot.querySelectorAll(".orca-mark:not(.orca-mark--more)")];
      if (!marks.length) continue;
      const node = at.get(slot.dataset.orcaScope);
      const host = slot.closest(".gx-box, .gx-frame");
      const spots = node ? spotsFor(repos, node, key) : null;
      if (!node || !host || !spots || spots.length !== marks.length) {
        missing += marks.length;
        continue;
      }
      marks.forEach((m, i) => {
        let x = 0;
        let y = 0;
        let e = m;
        while (e && e !== host) {
          x += e.offsetLeft;
          y += e.offsetTop;
          e = e.offsetParent;
        }
        if (e !== host) {
          missing++;
          return;
        }
        // the drawn mark and its spot, both moved by the body's origin (f.body) into the world: the origin cancels
        drift = Math.max(drift, Math.abs(node.x1 + host.clientLeft + x - spots[i].x), Math.abs(node.y1 + host.clientTop + y - spots[i].y));
      });
    }
  }
  if (model?.band) {
    const slots = new Map();
    for (const it of model.band.items) for (const a of it.agents) slots.set(`${it.key}\n${a.id}`, a);
    for (const b of w.querySelectorAll(".gx-band-agent")) {
      const a = slots.get(`${b.dataset.cmdItem}\n${b.dataset.cmdAgent}`);
      const item = b.offsetParent;
      if (!a || !item) {
        missing++;
        continue;
      }
      drift = Math.max(drift, Math.abs(item.offsetLeft + item.clientLeft + b.offsetLeft + b.offsetWidth / 2 - (a.x + a.w / 2)));
    }
  }
  return {
    ...(model?.audit || { links: 0, arcs: 0, boxOverlaps: 0, edgeOverlaps: 0, crowded: 0 }),
    spotDrift: Math.round(drift * 10) / 10,
    spotMissing: missing,
    layers: Array.from(w.children).map((c) => c.getAttribute("class")),
    pointer: [...w.querySelectorAll(".gx-cmd, .gx-cmd-top")].map((s) => getComputedStyle(s).pointerEvents),
    motion: A.motion?.state() ?? null, // iss-00646 D-04: the watched pictures and ripples, the off ones, the still mark
    heads: CV.headsAudit(w),
  };
}

// --- Shell DOM ------------------------------------------------------------------------------------------------

function mount(root) {
  A.range = shared.value;
  A.ordered = setTimeout(() => {
    A.ordered = 0;
    if (items().some(({ repository }) => R.get(repository)?.held)) draw();
  }, ORDER_MS);
  root.innerHTML =
    `<section class="gx" data-screen="allgraph" aria-label="構造">` +
    `<div class="gx-view" tabindex="0" aria-label="構造。ドラッグ・2本指・矢印キーで移動、ホイール・ピンチ・+ と - で拡大・縮小、0 で配置を変えずに全体"><div class="gx-world"></div><p class="gx-none" hidden></p></div>` +
    `<div class="gx-bar"><div class="gx-left"><div class="gx-next" role="group" aria-label="状態で目立たせる"></div><ul class="ax-sum" aria-label="リポジトリの知らせ" hidden></ul></div><div class="gx-tools"></div></div>` +
    `<div class="legend"></div>` +
    `<aside class="panel" aria-hidden="true" aria-label="Scope の欄"></aside>` +
    `<p class="gx-empty" hidden></p>` +
    `</section>`;
  const q = (sel) => root.querySelector(sel);
  A.root = root;
  A.light = touchLight(); // iss-00696 D-01: once per mount
  A.win = null;
  A.level = null;
  A.el = {
    gx: q(".gx"),
    view: q(".gx-view"),
    world: q(".gx-world"),
    bar: q(".gx-bar"),
    next: q(".gx-next"),
    sum: q(".ax-sum"),
    tools: q(".gx-tools"),
    legend: q(".legend"),
    panel: q(".panel"),
    empty: q(".gx-empty"),
    none: q(".gx-none"),
  };
  A.pn = createScopePanel(A.el.panel, {
    onSelect: (id) => {
      if (!A.sel) return;
      const repo = A.sel.repo;
      select(repo, id, true);
      centerOn(repo, id);
    },
    onClose: closePanel, // the close button and the phone sheet pulled down (iss-00650 D-03)
    extraActions: (s) => (A.sel && frameOf(A.sel.repo, s) ? `<button type="button" class="ds-btn" data-act="focus" data-focus="${esc(s.id)}" aria-label="この範囲に絞る" title="この範囲に絞る">${ic("target")}この範囲に絞る</button>` : ""),
  });
  A.motion?.stop();
  A.motion = CV.createMotion(A.el.view);
  A.pool?.terminate();
  A.pool = A.light ? createRoutePool({ size: 1, idleMs: LIGHT_IDLE_MS }) : createRoutePool(); // iss-00696 D-08
  bindView();
  A.menu?.dispose();
  A.menu = bindViewMenu(A.el.tools);
  A.el.gx.addEventListener("click", onClick);
  document.addEventListener("keydown", onKey);
  document.addEventListener("visibilitychange", onVisible);
  for (const type of ["gesturestart", "gesturechange", "gestureend"]) document.addEventListener(type, stopGesture, { passive: false });
  window.addEventListener("resize", onResize);
}

function dispose() {
  if (A.el && A.shown) left = { list: A.list, view: { s: A.s, tx: A.tx, ty: A.ty, moved: A.moved, jumped: A.jumped, shown: A.shown } };
  for (const key of [...R.keys()]) letGo(key);
  cancelIntent({ bar: false }); // D-04 step 6, D-08: before the page is let go
  clearTimeout(resizeTimer);
  A.settling = false;
  cancelPrepare();
  A.prepared = null;
  A.pool?.terminate();
  A.pool = null;
  A.input?.dispose();
  A.input = null;
  A.menu?.dispose();
  A.menu = null;
  document.removeEventListener("keydown", onKey);
  document.removeEventListener("visibilitychange", onVisible);
  for (const type of ["gesturestart", "gesturechange", "gestureend"]) document.removeEventListener(type, stopGesture, { passive: false });
  window.removeEventListener("resize", onResize);
  clearInterval(A.timer);
  A.timer = 0;
  clearTimeout(A.ordered);
  A.ordered = 0;
  A.ro?.disconnect();
  A.ro = null;
  if (A.rowsRaf) cancelAnimationFrame(A.rowsRaf);
  A.rowsRaf = 0;
  if (window.specdockEdgeAudit === edgeAudit) delete window.specdockEdgeAudit;
  if (window.specdockCmdAudit === cmdAudit) delete window.specdockCmdAudit;
  if (window.specdockArrangeAudit === arrangeAudit) delete window.specdockArrangeAudit;
  A.anim?.cancel();
  A.anim = null;
  A.moving = false;
  A.light = false;
  A.win = null;
  A.level = null;
  A.full = false;
  A.plan = null;
  A.lastArrange = null;
  A.resizePending = false;
  A.motion?.stop();
  A.motion = null;
  A.token++;
  A.root = null;
  A.el = null;
  A.ctx = null;
  A.moved = false;
  A.jumped = false;
  A.shown = null;
  A.list = null;
  A.sel = null;
  A.detailOpen = false;
  A.path = null;
  A.hl = null;
  A.cleanup = false;
  A.docState = "loading";
  A.docRevision = null;
  A.comp = null;
  A.plain = null;
  A.sizes = null;
  A.cmdKey = null;
  A.cmdModel = null;
  A.cmdSel = null;
  A.agentPanel = null;
  A.wtPanel = null;
  A.shape = null;
  A.shapeRedo = 0;
  A.shapeInput = null;
  A.at = null;
  A.want = null;
  depths.clear();
  Object.assign(stats, { layouts: 0, loads: 0, composes: 0, measures: 0, reuses: 0, repos: {} }); // the counts are of one visit of the screen
  if (window.specdockAllGraphStats === stats) delete window.specdockAllGraphStats;
  orcaWatch.stop();
  A.pn?.destroy();
  A.pn = null;
  A.panelRepo = null;
}

function stopGesture(event) {
  if (event.cancelable) event.preventDefault();
}

// --- Loading and refreshing (R-08) ------------------------------------------------------------------------------

function stateOf(key) {
  let r = R.get(key);
  if (!r) {
    r = { status: "loading", structure: null, failure: null, revision: null, ix: null, desc: null, eg: null, sig: null, marks: {}, heads: {}, rowsRedo: 0, warnings: [], html: null, measures: new Map(), routes: new Map(), inflight: new Map(), abort: new AbortController() };
    R.set(key, r);
  }
  return r;
}

// Read one repository's structure and queue its lay-out. The status (D-04): an HTTP failure, or an answer with no
// Scope and no readable snapshot, is failed; anything else is ok (its reasons on the warning rows).
async function load(key) {
  const r = stateOf(key);
  count(key, "loads");
  let fresh = false;
  try {
    const read = await readStructure(key, r.abort.signal);
    if (!A.el || R.get(key) !== r) return;
    const scopes = Array.isArray(read?.scopes) ? read.scopes : [];
    const laid = LAID.get(key);
    const structure = laid?.structure.source === read ? laid.structure : { ...read, scopes, source: read };
    if (r.structure === structure && !r.failure) return; // the kept drawing is still the latest
    take(r, structure);
    if (laid?.structure === structure) Object.assign(r, { measures: laid.measures, routes: laid.routes, marks: laid.marks, heads: laid.heads });
    if (r.eg) preview(key); // a graph on the screen is never taken away: the new one is drawn before its lines are ready
    dropPending(); // D-04 step 6: a press waiting for routings of the old structure draws nothing
    fresh = true;
  } catch (error) {
    if (!A.el || R.get(key) !== r) return;
    r.failure = error.message;
    r.warnings = overviewWarnings(null, error.message);
    r.status = r.structure ? "ok" : "failed"; // a later failure keeps what was read
  }
  r.sig = null;
  if (fresh) againLater(); // D-08: the press goes on with the new data once it is laid out
  if (A.sel?.repo === key) {
    if (!r.ix?.byId.get(A.sel.id)) select(null);
    else if (A.docRevision !== r.revision) loadSelected(key, A.sel.id, { keep: true });
  }
  queue();
}

function take(r, structure) {
  r.structure = structure;
  r.failure = null;
  r.revision = structure.revision ?? null;
  r.ix = index(structure.scopes);
  r.desc = D.descendants(r.ix);
  r.warnings = overviewWarnings(structure, null);
  r.status = !structure.scopes.length && structure.snapshot?.status !== "ok" ? "failed" : "ok";
  forget(r); // D-02: a new structure uses none of the old sizes and routings
}

// A repository drawn before in this page is drawn at once as it was; load() then asks whether it changed.
function recall(key) {
  const { structure, ...laid } = LAID.get(key) ?? {};
  if (!structure || structure.source !== structureOf(key)) return;
  const r = stateOf(key);
  take(r, structure);
  Object.assign(r, laid);
  if (r.status !== "ok" || !structure.scopes.length) return;
  if (r.routes.has(routeKey(key))) layoutRepo(key);
  else preview(key);
}

// The graph with its boxes in their places and no lines yet.
function preview(key) {
  const r = R.get(key);
  if (r.status !== "ok" || !r.structure.scopes.length) {
    r.eg = r.html = null;
    return;
  }
  const L = layout(r.structure.scopes, r.structure.cleanup, routeOptions(key, r, graphWidthOf(key)), {});
  r.eg = { layout: L, G: graphInput(L), routes: [], widen: [], iters: 0, unmapped: 0, ms: 0 };
  r.html = null;
}

// Yield to the browser between batches of layouts (R-08).
function queue() {
  if (A.queued) return;
  A.queued = true;
  setTimeout(stepLayout, 0);
}
function stepLayout() {
  A.queued = false;
  if (!A.el) return;
  const missing = items().map((it) => it.repository).filter(needsLayout);
  // Measure wrapped titles and agent rows before spending a routing pass on
  // geometry that checkRows would immediately discard. Keep the preview busy.
  // Batch short layouts to avoid rewriting the entire world once per repository.
  const t0 = performance.now();
  const late = () => performance.now() - t0 > STEP_MS;
  let previews = 0;
  for (const key of missing) {
    const r = R.get(key);
    const opts = r.eg?.layout.opts;
    if (!useWorker(r) || (opts?.range === A.range && opts.focus === focusOf(key))) continue;
    // A finished routing (the screen came back) is drawn at once.
    if (r.routes.size && r.routes.has(routeKey(key))) continue;
    preview(key);
    previews++;
    if (late()) break;
  }
  if (previews) {
    draw();
    queue();
    return;
  }
  const ready = missing.filter((k) => !waitingForRoute(k));
  if (missing.length && !ready.length) return; // all outstanding jobs wake the queue on completion
  for (const key of ready) {
    layoutRepo(key);
    if (late()) break;
  }
  draw();
  if (items().some((it) => needsLayout(it.repository))) {
    queue();
    return;
  }
  schedulePrepare(); // iss-00693 D-05: every repository laid out
  if (A.resizePending) {
    // D-03: the size settled while the repositories were laid out; choose again now that none waits
    A.resizePending = false;
    const again = A.again;
    A.again = null;
    if (again) arrange(again); // iss-00693 D-08: the press goes on now that none waits (counted as going on again)
    else if (A.plan) reapply();
  }
}

function liveIds(r) {
  const now = Date.now();
  return r.structure.scopes.filter((s) => s.state === "doing" && M.isLive(M.movedAt(s, r.ix.byId), now)).map((s) => s.id);
}
// iss-00693 D-02: a graph's contents, its width left out: what its layout and routing depend on besides the width
// (no height: layout() does not place by it).
function contentKey(key) {
  const r = R.get(key);
  return `${r.revision}|${A.range}|${focusOf(key) ?? ""}|${liveIds(r).join(",")}|${JSON.stringify(r.marks)}|${JSON.stringify(r.heads)}`;
}
function sigOf(key, W = graphWidthOf(key)) {
  const r = R.get(key);
  return `${r.revision}|${A.range}|${focusOf(key) ?? ""}|${W}|${liveIds(r).join(",")}|${JSON.stringify(r.marks)}|${JSON.stringify(r.heads)}`;
}
function forget(r) {
  r.measures = new Map();
  r.routes = new Map();
  r.inflight = new Map();
  r.waiting = r.failedRoute = null;
}
const routeOptions = (key, r, W) => ({ range: A.range, focus: focusOf(key), width: W, height: A.height, marks: r.marks, heads: r.heads });

// The unrouted size of a graph at the fold width W, {width, height, key}: kept per contents and width (D-02). counted:
// whether a layout run here counts as the search's measure.
function measureOf(key, W, { counted = false, content = contentKey(key) } = {}) {
  const r = R.get(key);
  const k = `${content}|${W}`;
  const kept = r.measures.get(k);
  if (kept) return { ...kept };
  if (counted) stats.measures++;
  const L = layout(r.structure.scopes, r.structure.cleanup, routeOptions(key, r, W), {});
  const m = { width: L.width, height: L.height, key: wrapsKey(L.wraps) };
  r.measures.set(k, m);
  if (r.measures.size > MEASURES_MAX) r.measures.delete(r.measures.keys().next().value);
  return { ...m };
}
// A routed result by its contents and wraps, made the most recent; undefined when none is kept.
function routeOf(r, k) {
  const eg = r.routes.get(k);
  if (eg) {
    r.routes.delete(k);
    r.routes.set(k, eg);
  }
  return eg;
}
function keepRoute(r, k, eg) {
  r.routes.delete(k);
  r.routes.set(k, eg);
  while (r.routes.size > (A.light ? ROUTES_MAX_LIGHT : ROUTES_MAX)) r.routes.delete(r.routes.keys().next().value);
}
// Initial loads, range changes and refreshes share the arrange pool and its wrap cache.
// A failed job gets one synchronous fallback, as on a browser without workers.
// Keep small graphs inline to avoid a worker round trip and an extra draw.
const useWorker = (r) => livePool() && r.structure.scopes.length >= 32;
const routeKey = (key, W = graphWidthOf(key)) => `${contentKey(key)}|${measureOf(key, W).key}`;
function waitingForRoute(key) {
  const r = R.get(key);
  if (!useWorker(r)) return false;
  const W = graphWidthOf(key);
  const k = routeKey(key, W);
  if (r.routes.has(k) || r.failedRoute === k) return false;
  const job = routeOnWorker(key, k, W);
  if (r.waiting !== job) {
    r.waiting = job;
    const routes = r.routes;
    job.then(() => {
      if (R.get(key) !== r || r.routes !== routes || r.waiting !== job) return;
      r.waiting = null;
      r.failedRoute = routes.has(k) ? null : k;
      queue();
    });
  }
  return true;
}

function needsLayout(key) {
  const r = R.get(key);
  return !!r && r.status === "ok" && r.structure.scopes.length > 0 && r.sig !== sigOf(key);
}

// The width a repository's graph folds at: the one "整えて収める" chose, else the one its depth leaves (D-03).
const graphWidthOf = (key) => A.plan?.graph?.[key] ?? bodyWidth(A.width, depthOf(key));

// One repository's layout: the structure graph's nest placement in the width its depth leaves (or the chosen one).
function layoutRepo(key) {
  const r = R.get(key);
  if (!r || r.status !== "ok" || !r.structure.scopes.length) {
    if (r) r.eg = null;
    return;
  }
  const sig = sigOf(key);
  if (sig === r.sig && r.eg) return;
  // D-02: the same contents folding the same way at this width routes as before, whatever the width
  const W = graphWidthOf(key);
  const k = `${contentKey(key)}|${measureOf(key, W).key}`;
  const kept = routeOf(r, k);
  if (kept) {
    r.eg = kept;
    r.sig = sig;
    r.html = null;
    count(key, "reuses");
    return;
  }
  const t0 = performance.now();
  const res = routeLayout(r.structure.scopes, r.structure.cleanup, routeOptions(key, r, W));
  r.eg = { ...res, ms: Math.round(performance.now() - t0) };
  r.sig = sig;
  r.html = null;
  keepRoute(r, k, r.eg);
  count(key, "layouts");
}

let depths = new Map();
const depthOf = (key) => depths.get(key) ?? 0;
function updateDepths() {
  const { frames, order } = compose(items(), {}, { range: "all", width: A.width });
  depths = new Map([...frames].map(([k, f]) => [k, f.depth]));
  const byKey = new Map(items().map((it) => [it.repository, it]));
  A.flow = order.map((key) => byKey.get(key));
}

async function tick() {
  if (!A.el || document.hidden) return;
  await Promise.all(
    items().map(async ({ repository: key }) => {
      const r = R.get(key);
      if (!r || r.status === "loading" || r.checking) return;
      r.checking = true;
      const { signal } = r.abort;
      try {
        const { revision } = await limited(() => api.revision(key, signal), signal);
        if (!A.el || R.get(key) !== r) return;
        if (revision !== r.revision) await load(key);
      } catch {
        // keep the last answer; the next tick tries again
      } finally {
        r.checking = false;
      }
    }),
  );
  // a mark in progress past its 30 minutes: that repository is laid out again, still
  if (items().some((it) => needsLayout(it.repository))) queue();
}
function onVisible() {
  if (!document.hidden) tick();
}

// --- Render ---------------------------------------------------------------------------------------------------

function render(root, ctx) {
  A.anim?.finish(); // iss-00683 F-01: a new drawing starts from the end of the moving
  if (A.root !== root || !root.querySelector(".gx")) mount(root);
  A.ctx = ctx;
  // iss-00683 R-06: the chosen widths belong to their range and repositories; another drops them
  if (A.plan && A.plan.ctx !== planCtx()) {
    A.plan = null;
    A.resizePending = false;
  }
  // iss-00693 D-04 step 6: another range or list of repositories drops a waiting press, with a plan or without
  if (A.pending && A.pending.ctx !== planCtx()) dropPending({ bar: false });
  if (A.again && A.again.ctx !== planCtx()) A.again = null;
  if (A.intent && A.intent.ctx !== planCtx()) cancelIntent({ bar: false }); // D-08: the press belongs to its range
  if (!A.fromRows) for (const r of R.values()) r.rowsRedo = 0;
  orcaWatch.follow(ctx.orca);
  window.specdockEdgeAudit = edgeAudit;
  window.specdockCmdAudit = cmdAudit;
  window.specdockAllGraphStats = stats;
  window.specdockArrangeAudit = arrangeAudit;
  if (A.sel && !items().some((it) => it.repository === A.sel.repo)) select(null);
  if (!items().length) {
    showEmpty(EMPTY);
    return;
  }
  A.el.empty.hidden = true;
  A.el.view.hidden = false;
  A.el.bar.hidden = false;
  const list = listKey();
  const relisted = list !== A.list;
  if (relisted) {
    const keys = new Set(items().map((it) => it.repository));
    for (const key of [...R.keys()]) if (!keys.has(key)) letGo(key);
    if (A.cleanup && !keys.has(A.cleanup.repo)) A.cleanup = false;
    if (A.list !== null && keys.size === 1) A.moved = A.jumped = false; // "only this one" starts at its first view
    A.list = list;
  }
  const width = seenWidth();
  if (width !== A.width || relisted) {
    A.width = width;
    updateDepths();
  }
  A.height = seenHeight();
  const at = ctx.route?.params.get("at") ?? null;
  if (at !== A.at) A.at = A.want = at;
  for (const { repository: key } of items()) {
    if (R.has(key)) continue;
    recall(key);
    load(key);
  }
  if (left) {
    // the tab comes back to where the reader was
    if ((left.list === list || items().length > 1) && [...R.values()].some((r) => r.eg)) Object.assign(A, left.view);
    left = null;
  }
  if (!A.timer) A.timer = setInterval(tick, REFRESH_MS);
  for (const it of items()) if (needsLayout(it.repository)) queue();
  draw();
  // D-08, F-03: a press that waited for the room to be seen goes on once it is
  if (A.intent?.waiting && !A.pending && roomSeen()) againLater();
}

function showEmpty(text) {
  cancelIntent({ bar: false }); // D-08: no data, no press
  A.el.empty.textContent = text;
  A.el.empty.hidden = false;
  A.el.view.hidden = true;
  A.el.bar.hidden = true;
  A.el.panel.classList.remove("is-open");
}

// The warnings split for the page (iss-00632 D-02, D-03): the kinds with a fixed text in one summary row per kind,
// the rest (and every warning of a repository the screen cannot draw) in their frame.
function notices() {
  return splitNotices(
    items().map((it) => {
      const r = R.get(it.repository);
      return { ...it, failed: r?.status === "failed", warnings: !r || r.status === "loading" ? null : r.warnings };
    }),
  );
}

function sizes(own) {
  const out = {};
  let waiting = false; // an earlier repository has nothing to draw yet
  for (const it of A.flow) {
    const r = R.get(it.repository);
    // a repository waiting for its first layout is still loading
    if (!r || r.status === "loading" || (r.status === "ok" && r.structure.scopes.length && !r.eg)) {
      waiting = true;
      continue;
    }
    // Before the reader moves the view the first graphs appear in the list's order, so none pushes another away.
    r.held = r.held !== false && waiting && !!A.ordered && !A.moved;
    if (r.held) continue;
    if (waiting) A.jumped = true;
    const kept = own.get(it.repository) || [];
    const warns = kept.length;
    const alerts = kept.filter((w) => w.level !== "info").length;
    if (r.status === "failed") {
      out[it.repository] = { status: "failed", warns, alerts };
      continue;
    }
    const L = r.eg?.layout;
    const shown = L ? L.nodes.length + L.groups.length : 0;
    out[it.repository] = { status: "ok", w: L ? L.width : 0, h: L ? L.height : 0, shown, scopes: r.structure.scopes.length, warns, alerts };
  }
  return out;
}

function headHtml(it) {
  const key = esc(it.repository);
  const name = esc(shortNames(items()).get(it.repository));
  const r = R.get(it.repository);
  const lanes = r?.structure ? D.hlCounts(r.structure.scopes, Object.fromEntries(D.HL.map(([k]) => [k, 0]))) : cardOf(it.repository)?.marks;
  const count = (st, label, n) => `<span data-st="${st}" title="${label}">${stateIcon(st, false)}${n}</span>`;
  const focus = focusOf(it.repository);
  return (
    `<header class="ax-head"><span class="ax-name" title="${key}">${name}</span>` +
    (lanes ? `<span class="ax-counts">${count("doing", "作業中", lanes.doing)}${count("ready", "着手できる", lanes.ready)}</span>` : "") +
    (focus ? `<button type="button" class="ax-only" data-unfocus="${key}">${esc(focus)} だけ表示中・戻す</button>`
      : items().length > 1 ? `<button type="button" class="ax-only" data-only="${key}" aria-label="${name}だけ表示">これだけ表示</button>` : "") +
    `</header>`
  );
}
// ?at=<repository>: once its frame has its contents, its top left corner comes to the top left of the view.
function bringAt() {
  const key = A.want;
  const frame = key && A.comp.frames.get(key);
  if (!frame || frame.body.kind === "loading") return;
  A.want = null;
  if (items().length < 2) return;
  const v = A.el.view;
  markMoved();
  const s = isPhone() ? 0.74 : Math.min(1, (v.clientWidth - 16) / Math.max(1, frame.x2 - frame.x1));
  setCamera({ s, tx: 8 - frame.x1 * s, ty: barBottom() + 8 - frame.y1 * s });
}

function warnHtml(warnings) {
  if (!warnings.length) return "";
  return (
    `<ul class="ax-warn">` +
    warnings
      .map((w) => {
        const next = w.next?.length ? `次の1手：${w.next.join("、")}` : "";
        const full = next ? `${w.text} ${next}` : w.text;
        return `<li data-level="${w.level}" title="${esc(full)}">${ic(w.level === "info" ? "info" : "zap")}<span class="ax-text">${esc(w.text)}${next ? `<span class="ax-next">次の1手：${w.next.map((s) => `<code>${esc(s)}</code>`).join("、")}</span>` : ""}</span></li>`;
      })
      .join("") +
    `</ul>`
  );
}

// One repository's graph, the structure graph's parts in its layout's coordinates.
function graphHtml(key) {
  const r = R.get(key);
  if (r.html) return r.html;
  const L = r.eg.layout;
  const ctx = dc(key);
  const frames = L.nodes.filter((n) => n.type === "frame").map((n) => D.frameHtml(ctx, r.ix.byId.get(n.id), n));
  const boxes = L.nodes.filter((n) => n.type !== "frame").map((n) => D.boxHtml(ctx, r.ix.byId.get(n.id), n));
  const chips = L.groups.map((g) => D.chipHtml(ctx, g));
  r.html = frames.join("") + boxes.join("") + chips.join("") + edgesHtml(L);
  return r.html;
}
const edgesHtml = (L) => `<svg class="gx-edges" width="${L.width}" height="${L.height}" aria-hidden="true"></svg>`;

// --- iss-00696: the light drawing of a touch device (D-01, D-04 to D-06) -----------------------------------------

function touchLight() {
  try {
    return globalThis.matchMedia?.("(hover: none) and (pointer: coarse)")?.matches === true;
  } catch {
    return false; // F-01
  }
}

const NOWHERE = { x1: 0, y1: 0, x2: 0, y2: 0 }; // meets nothing: pick() gives the kept parts only
const PART = ".gx-box, .gx-frame, .gx-clean";
const isPart = (el) => !!el?.matches?.(PART);
// A drawn part's key: its folded group's (c:) or its Scope's (n:), as pick() gives it
const keyOf = (el) => (el.classList.contains("gx-clean") ? `c:${el.dataset.clean}` : `n:${el.dataset.id}`);
const partsOf = (body) => [...body.children].filter(isPart);

// The key of the part that has the keyboard focus in this repository's graph area, or null.
function focusKey(key) {
  const el = globalThis.document?.activeElement;
  const part = el && A.el?.world.contains(el) ? el.closest?.(".gx-box, .gx-fh, .gx-clean") : null;
  if (!part || part.closest("[data-repo]")?.dataset.repo !== key) return null;
  return part.classList.contains("gx-clean") ? `c:${part.dataset.clean}` : `n:${part.dataset.id}`;
}

// The parts always drawn as now (R-05): the compact frames, every part that can take orca-web's mark, the selection
// and the part with the focus.
function pinnedOf(key) {
  const r = R.get(key);
  const out = new Set();
  for (const n of r.eg.layout.nodes) {
    let slot = false;
    try {
      slot = !!slotWorktree(A.ctx?.orca, r.structure, n.id);
    } catch {
      slot = false; // paintOrcaMarks draws no mark for it either
    }
    if (n.compact || slot) out.add(`n:${n.id}`);
  }
  if (A.sel?.repo === key) out.add(`n:${A.sel.id}`);
  const f = focusKey(key);
  if (f) out.add(f);
  return out;
}

// The parts of a repository's graph to draw now, in the HTML's order, and how its lines are drawn.
function bodyItems(key) {
  const r = R.get(key);
  const L = r.eg.layout;
  const b = A.comp?.frames.get(key)?.body;
  if (!A.light || A.full || !A.win || !b) {
    const all = [
      ...L.nodes.filter((n) => n.type === "frame").map((n) => ({ kind: "frame", key: `n:${n.id}`, n, lite: false })),
      ...L.nodes.filter((n) => n.type !== "frame").map((n) => ({ kind: "box", key: `n:${n.id}`, n, lite: false })),
      ...L.groups.map((g) => ({ kind: "chip", key: `c:${g.key}`, n: g, lite: false })),
    ];
    return { items: all, edges: "full" };
  }
  const base = { x: b.x, y: b.y };
  const pinned = pinnedOf(key);
  if (meets({ x1: b.x, y1: b.y, x2: b.x + b.w, y2: b.y + b.h }, A.win)) {
    return { items: pick(L, base, { win: A.win, level: A.level, pinned }), edges: A.level === "lite" ? "merged" : "full" };
  }
  return { items: pick(L, base, { win: NOWHERE, level: "detail", pinned }), edges: "none" };
}
const drawnKey = (items, edges) => `${edges}|${items.map((it) => (it.lite ? `${it.key}~` : it.key)).join(",")}`;

function partHtml(r, ctx, it) {
  const s = it.kind === "chip" ? null : r.ix.byId.get(it.n.id);
  if (it.kind === "frame") return it.lite ? liteFrameHtml(s, it.n) : D.frameHtml(ctx, s, it.n);
  if (it.kind === "box") return it.lite ? liteBoxHtml(s, it.n) : D.boxHtml(ctx, s, it.n);
  return it.lite ? liteChipHtml(it.n) : D.chipHtml(ctx, it.n);
}

// One repository's graph area: the graph's HTML on a PC, else its parts to draw now (D-04).
function bodyHtml(key) {
  if (!A.light) return graphHtml(key);
  const r = R.get(key);
  const L = r.eg.layout;
  const { items, edges } = bodyItems(key);
  r.drawn = { key: drawnKey(items, edges), edges };
  r.drawnFor = r.eg;
  const ctx = dc(key);
  return items.map((it) => partHtml(r, ctx, it)).join("") + edgesHtml(L);
}

const elementOf = (html) => {
  const holder = document.createElement("div");
  holder.innerHTML = html;
  return holder.firstElementChild;
};

// Match a graph area's parts with the ones to draw now, by key (D-04): the parts kept stay the same elements, new
// ones go in at their place in the HTML's order, the others go. true when anything changed.
function syncBody(key, body) {
  const r = R.get(key);
  if (!r?.eg || !body) return false;
  if (r.drawnFor !== r.eg) {
    // F-02: the layout changed under the drawn parts: the graph area is written again as it is to be drawn now
    body.innerHTML = bodyHtml(key);
    afterAdd(key, body, [...body.querySelectorAll(".sd-orca")]);
    return true;
  }
  const { items, edges } = bodyItems(key);
  const dk = drawnKey(items, edges);
  if (r.drawn?.key === dk) return false;
  const kids = [...body.children];
  const svg = kids.find((el) => el.classList?.contains("gx-edges")) ?? null;
  const focused = globalThis.document?.activeElement ?? null;
  const want = new Map(items.map((it) => [it.key, it]));
  const kept = new Map();
  let refocusKey = null; // a focused part written again in its other shape takes the focus back
  for (const el of kids.filter(isPart)) {
    const it = want.get(keyOf(el));
    if (it && !kept.has(it.key) && el.classList.contains("is-lite") === it.lite) kept.set(it.key, el);
    else {
      if (it && focused && el.contains(focused)) refocusKey = it.key;
      el.remove();
    }
  }
  const ctx = dc(key);
  const slots = [];
  let prev = null;
  let refocused = null;
  for (const it of items) {
    let el = kept.get(it.key);
    if (!el) {
      el = elementOf(partHtml(r, ctx, it));
      slots.push(...el.querySelectorAll(".sd-orca"));
      if (it.key === refocusKey) refocused = el;
    }
    const at = prev ? prev.nextElementSibling : body.firstElementChild;
    if (at !== el) body.insertBefore(el, at);
    prev = el;
  }
  if (svg && body.lastElementChild !== svg) body.appendChild(svg);
  (refocused?.matches(".gx-frame") ? refocused.querySelector(".gx-fh") : refocused)?.focus({ preventScroll: true });
  r.drawn = { key: dk, edges };
  afterAdd(key, body, slots);
  return true;
}

// The marks of the parts put in, and their slots watched for a new width (as draw() does for the world).
function afterAdd(key, body, slots) {
  const r = R.get(key);
  if (!slots.length || !A.ctx || !r?.structure) return;
  paintOrcaMarks(body, A.ctx, r.structure);
  if (A.ro) for (const slot of slots) A.ro.observe(slot);
}

function syncBodies() {
  let changed = false;
  for (const [key, body] of bodies()) changed = syncBody(key, body) || changed;
  return changed;
}
function syncRepo(key) {
  const body = bodies().find(([k]) => k === key)?.[1];
  return body ? syncBody(key, body) : false;
}

// The drawn window follows the camera (D-05): made again once the seen part leaves it or the level changes; also: a
// camera whose seen part is drawn too (the end of a moving). sync false only sets the window (draw() writes the world).
function refreshWindow({ force = false, also = null, sync = true } = {}) {
  if (!A.light || !A.el || A.full) return false;
  const v = A.el.view;
  if (v.hidden || !(v.clientWidth > 0) || !(v.clientHeight > 0)) return false; // F-01: the window stays
  let view = viewRect();
  if (also) {
    const o = viewRectOf(also);
    view = { x1: Math.min(view.x1, o.x1), y1: Math.min(view.y1, o.y1), x2: Math.max(view.x2, o.x2), y2: Math.max(view.y2, o.y2) };
  }
  const level = levelOf(A.level, also ? also.s : A.s);
  if (!force && level === A.level && A.win && covers(A.win, view)) return false;
  A.win = windowOf(view);
  A.level = level;
  if (!sync) return true;
  const changed = syncBodies();
  if (changed) paint();
  return changed;
}

// The drawn parts (R-07): the light drawing's state, the parts in the graph areas, the kept ones, per repository.
function drawnAudit() {
  let nodes = 0;
  let total = 0;
  let pinned = 0;
  const repos = {};
  for (const [key, body] of bodies()) {
    const r = R.get(key);
    if (!r?.eg) continue;
    const L = r.eg.layout;
    const parts = partsOf(body);
    const svg = [...body.children].find((el) => el.classList?.contains("gx-edges"));
    const ids = new Set([...L.nodes.map((n) => `n:${n.id}`), ...L.groups.map((g) => `c:${g.key}`)]);
    total += ids.size;
    pinned += [...pinnedOf(key)].filter((k) => ids.has(k)).length;
    nodes += parts.length;
    repos[key] = { nodes: parts.length, lite: parts.filter((el) => el.classList.contains("is-lite")).length, edges: svg ? svg.querySelectorAll("*").length : 0 };
  }
  return { light: A.light, level: A.light ? (A.level ?? "detail") : "detail", window: A.light && A.win ? { ...A.win } : null, nodes, total, pinned, repos };
}

function frameHtml(it, f, own) {
  const key = it.repository;
  const r = R.get(key);
  const b = f.body;
  const rel = (x, y, w, h) => `left:${x - f.x1}px;top:${y - f.y1}px;width:${w}px;height:${h}px`;
  let body = "";
  if (b.kind === "graph") body = `<div class="ax-body" style="${rel(b.x, b.y, b.w, b.h)}">${bodyHtml(key)}</div>`;
  else if (b.h > 0 && LINES[b.kind]) body = `<div class="ax-body" style="${rel(b.x, b.y, f.x2 - f.x1 - 2 * REPO.pad, b.h)}"><p class="ax-line">${LINES[b.kind]}</p></div>`;
  return (
    `<section class="ax-repo" data-repo="${esc(key)}" data-depth="${f.depth}" data-kind="${b.kind}" style="${D.pos(f)}"${b.kind === "loading" ? ' aria-busy="true"' : ""}>` +
    headHtml(it) +
    warnHtml(own.get(key) || []) +
    body +
    `</section>`
  );
}

// Every shown repository's graph area: [key, .ax-body element] of the frames with a graph.
function bodies() {
  if (!A.el) return [];
  const out = [];
  for (const section of A.el.world.querySelectorAll("section.ax-repo")) {
    if (section.dataset.kind !== "graph") continue;
    const body = section.querySelector(".ax-body");
    if (body) out.push([section.dataset.repo, body]);
  }
  return out;
}

function draw() {
  A.anim?.finish();
  if (!A.el || !items().length) return;
  const byKey = new Map(items().map((it) => [it.repository, it]));
  const N = notices();
  const sz = sizes(N.own);
  A.sizes = sz;
  A.plain = compose(items(), sz, { range: A.range, width: A.width, plan: A.plan });
  const S = A.shape;
  A.comp = S ? compose(items(), sz, { range: A.range, width: A.width, bands: S.bands, keep: S.keep, other: S.other, plan: A.plan }) : A.plain;
  stats.composes++;
  const centres = scopeCentres(A.comp, (key) => R.get(key)?.eg?.layout);
  const anchored = A.shown && (A.moved || (A.jumped && A.shown.centres.size > 0));
  if (anchored) keepPlace(A.shown, { comp: A.comp, centres });
  A.shown = { comp: A.comp, centres };
  A.cmdKey = null; // the world's HTML is new: the layers are drawn again
  const C = A.comp;
  const w = A.el.world;
  w.style.width = `${C.width}px`;
  w.style.height = `${C.height}px`;
  w.dataset.mode = "nest";
  w.dataset.range = A.range;
  const none = A.range === "next" && !C.order.length;
  A.el.none.hidden = !none;
  A.el.none.textContent = none ? NONE : "";
  refreshWindow({ force: true, sync: false }); // iss-00696 D-04: the window of this camera; the world is written anew
  w.innerHTML = C.order.map((key) => frameHtml(byKey.get(key), C.frames.get(key), N.own)).join("");
  if (!A.ro && typeof ResizeObserver === "function") A.ro = new ResizeObserver(onMarksResize);
  if (A.ro) {
    A.ro.disconnect();
    for (const slot of w.querySelectorAll(".sd-orca")) A.ro.observe(slot);
  }
  renderBar();
  renderSum(N.summary);
  renderLegend();
  if (C.order.length && (A.want || (!A.moved && !anchored))) {
    whenStyled(() => {
      if (!A.el) return;
      if (!A.moved && A.comp === C) {
        initialView();
        applyT();
      }
      bringAt();
    });
  }
  applyT();
  paint();
  renderPanel();
  paintOrca();
}

function whenStyled(done, started = performance.now()) {
  if (!A.el) return;
  const ready = getComputedStyle(A.el.gx).position === "absolute" && A.el.view.clientHeight > 0;
  if (ready || performance.now() - started > 3000) done();
  else requestAnimationFrame(() => whenStyled(done, started));
}

// --- Highlights ---------------------------------------------------------------------------------------------

function inHl(s) {
  if (!A.hl) return true;
  if (A.hl === "ok") return s.merge === "mergeable";
  if (A.hl === "fix") return s.merge === "needs_fix";
  return s.lane === A.hl;
}

const edgeDrawn = new WeakMap(); // a graph area's lines' SVG -> the lines written in it (the light drawing)

// The graph's paint rules, per repository: the selected repository by its path, the others faded (D-06).
function paint() {
  if (!A.el) return;
  const selected = !!A.sel;
  A.el.world.classList.toggle("has-path", selected);
  for (const [key, body] of bodies()) {
    const r = R.get(key);
    if (!r?.eg) continue;
    const mine = A.sel?.repo === key;
    const P = mine ? A.path : null;
    const { G, routes } = r.eg;
    const svg = body.querySelector(".gx-edges");
    if (svg) {
      svg.classList.toggle("is-hl", !!A.hl && !selected);
      const ctx = dc(key);
      const classes = routes.map((rt) => D.edgeClass(ctx, G.edges[rt.ei]));
      if (!A.light) svg.innerHTML = edgeSvg(G, routes, classes);
      else {
        // iss-00696 D-06: the lines as the graph area is drawn; the same lines are not written again
        const kind = r.drawn?.edges ?? "full";
        const html = kind === "none" ? "" : kind === "merged" ? svgMerged(G, routes, classes) : edgeSvg(G, routes, classes);
        if (edgeDrawn.get(svg) !== html) {
          svg.innerHTML = html;
          edgeDrawn.set(svg, html);
        }
      }
    }
    const sel = mine ? r.ix.byId.get(A.sel.id) : null;
    const ancestors = sel ? new Set(r.ix.ancestors(sel.id)) : new Set();
    const inside = sel ? new Set(r.desc(sel.id).map((d) => d.id)) : new Set();
    for (const el of body.querySelectorAll(".gx-box, .gx-frame")) {
      const id = el.dataset.id;
      const s = r.ix.byId.get(id);
      const issue = el.classList.contains("gx-box") && !el.classList.contains("is-frame");
      el.classList.toggle("is-sel", mine && id === A.sel.id);
      el.classList.toggle("is-hl", !selected && !!A.hl && issue && inHl(s));
      el.classList.toggle("is-dim", !selected && !!A.hl && !(issue && inHl(s)));
      const related = mine && (!P || P.related.has(id) || ancestors.has(id) || inside.has(id) || id === A.sel.id);
      el.classList.toggle("is-poff", selected && !related);
      el.classList.toggle("is-root", !!P && P.roots.has(id));
    }
    for (const el of body.querySelectorAll(".gx-clean")) {
      const ids = el.dataset.ids.split(" ");
      el.classList.toggle("is-poff", selected && (!mine || (!!P && !ids.some((id) => P.related.has(id) || inside.has(id)))));
      el.classList.toggle("is-dim", !selected && !!A.hl);
    }
  }
  for (const b of A.el.next.querySelectorAll("[data-hl]")) b.setAttribute("aria-pressed", String(!selected && A.hl === b.dataset.hl));
}

async function select(repo, id, open = false) {
  if (repo && id) markMoved(); // a late graph must not move the Scope just picked
  if (id && A.sel?.repo === repo && A.sel.id === id) {
    if (!A.detailOpen) {
      A.detailOpen = true;
      renderPanel();
      if (isPhone()) keepAbovePanel(repo, id);
    }
    return;
  }
  A.detailOpen = open;
  A.anim?.finish();
  A.token++;
  A.sel = repo && id ? { repo, id } : null;
  A.cmdSel = null; // a mark pressed in the box sets it again after this (onTap)
  A.agentPanel = null;
  A.wtPanel = null;
  paintCmdSel();
  A.path = null;
  A.docState = "loading";
  A.cleanup = false;
  if (A.sel) A.hl = null; // the later action wins: a selection replaces the state chip
  if (A.light && A.sel) syncRepo(repo); // iss-00696 D-05: the selection is drawn before it is painted or brought into view
  paint();
  renderPanel();
  if (open && isPhone()) keepAbovePanel(repo, id);
  if (!A.sel || !A.ctx) return;
  await loadSelected(repo, id, { keep: false });
}

async function loadSelected(repo, id, { keep }) {
  const token = keep ? ++A.token : A.token;
  const r = R.get(repo);
  A.docRevision = r?.revision ?? null;
  let doc = null;
  try {
    doc = await api.scope(repo, id, null);
  } catch {
    doc = null;
  }
  if (token !== A.token || A.sel?.repo !== repo || A.sel?.id !== id || !R.get(repo)?.ix) return;
  if (!doc) {
    if (keep && A.path) return;
    A.docState = "failed";
    renderPanel();
    return;
  }
  const ix = R.get(repo).ix;
  const done = ix.byId.get(id)?.state === "done";
  const down = (done ? doc.downstream_all : doc.downstream) || { direct: [], indirect: [] };
  const up = doc.upstream || { direct: [], indirect: [] };
  A.path = {
    upDirect: new Set(up.direct),
    downDirect: new Set(down.direct),
    related: new Set([id, ...ix.ancestors(id), ...up.direct, ...up.indirect, ...down.direct, ...down.indirect]),
    roots: new Set(doc.root_waits?.scope_ids || []),
    doc,
  };
  A.docState = "ok";
  paint();
  renderPanel();
}

// --- The bar, the legend and the panel ----------------------------------------------------------------------------

function renderBar() {
  const n = Object.fromEntries(D.HL.map(([key]) => [key, 0]));
  for (const key of A.comp?.order || []) {
    const r = R.get(key);
    if (r?.structure) D.hlCounts(r.structure.scopes, n);
  }
  A.el.next.innerHTML = D.chipsHtml(n, (key) => !A.sel && A.hl === key);
  // iss-00683 D-07: arranging and fitting, and fitting as it is composed (the 0 key), as the structure graph's;
  // iss-00685 D-04: the range as icons on a PC, in the "表示" menu on a phone (no shape here)
  A.el.tools.innerHTML =
    D.zoomHtml(A.s) +
    D.arrangeHtml({ disabled: busy() || !!A.pending }) + // iss-00693 D-04 step 4: both wait with a pressed arrange
    D.rangesHtml(A.range) +
    D.viewMenuHtml({ mode: null, range: A.range, open: A.menu.isOpen(), id: "ax-view-menu" });
  A.menu.restore();
  if (A.pending) A.el.tools.querySelector('[data-act="arrange"]')?.setAttribute("aria-busy", "true");
}

// The page's summary of the notices (iss-00632 D-03): one row per kind under the state chips, the repositories it
// applies to by name, its next step once; the whole text in the title, as a frame's warning row.
function renderSum(summary) {
  const el = A.el.sum;
  el.hidden = !summary.length;
  el.innerHTML = summary
    .map((row) => {
      const names = row.repos.map((r) => (r.detail ? `${r.label}（${r.detail}）` : r.label)).join("、");
      const next = row.next.length ? `次の1手：${row.next.join("、")}` : "";
      const full = `${row.text}：${names}${next ? ` ${next}` : ""}`;
      return (
        `<li data-level="${row.level}" data-kind="${esc(row.kind)}" title="${esc(full)}">${ic(row.level === "info" ? "info" : "zap")}` +
        `<span class="ax-text"><b>${esc(row.text)}</b>：${esc(names)}${next ? `<span class="ax-next">次の1手：${row.next.map((s) => `<code>${esc(s)}</code>`).join("、")}</span>` : ""}</span></li>`
      );
    })
    .join("");
}

function renderLegend() {
  const orca = A.ctx?.orca;
  D.renderLegend(A.el.legend, A.legend, { cmd: !!orca && orca.status?.() !== "off" });
}

function frameOf(repo, s) {
  const r = R.get(repo);
  return s.kind !== "issue" || (r?.ix?.kids.get(s.id) || []).length > 0;
}

function renderPanel() {
  const panel = A.el?.panel;
  if (!panel) return;
  if (A.agentPanel && renderAgentPanel(panel)) return;
  if (A.wtPanel && renderWtPanel(panel)) return;
  CV.clearAgentPanel(panel); // the band agent's chat closes with its panel
  if (A.cleanup) {
    A.pn.hide();
    const { repo, list } = A.cleanup;
    const ix = R.get(repo)?.ix;
    panel.dataset.st = "unknown";
    panel.innerHTML =
      `${SHEET_GRAB}<div class="pn-head"><b>${ic("box")} 片付けの候補 ${list.length}件</b><button type="button" class="iconbtn" data-act="close" aria-label="閉じる">${ic("x")}</button></div>` +
      `<div class="pn-body"><ul class="pn-clean">${list
        .map((c) => {
          const s = ix?.byId.get(c.id);
          return `<li><button type="button" data-goto="${esc(c.id)}" data-goto-repo="${esc(repo)}">${stateIcon(s?.state || "unknown", false)}<span class="ds-docid">${esc(c.id)}</span><span class="pn-clean__t">${esc(s?.title ?? "")}</span></button><small>${esc(c.text)}</small></li>`;
        })
        .join("")}</ul></div>`;
    panel.classList.add("is-open");
    panel.setAttribute("aria-hidden", "false");
    A.el.gx.dataset.panel = "open";
    return;
  }
  const r = A.sel ? R.get(A.sel.repo) : null;
  const s = r?.ix?.byId.get(A.sel.id);
  if (!s || !A.detailOpen) {
    A.pn.hide();
    delete A.el.gx.dataset.panel;
    return;
  }
  // Agent memory is keyed by Scope ID within one repository, even after hide().
  if (A.panelRepo !== A.sel.repo) {
    A.pn.hide(); // Direct mark switches skip the closed state that clears panel parameters.
    memoryFor(mem, null);
    A.panelRepo = A.sel.repo;
  }
  A.pn.show({ ctx: repoCtx(A.sel.repo), scope: s, doc: A.path?.doc ?? null, docState: A.docState, byId: r.ix.byId });
  A.el.gx.dataset.panel = "open";
}

// --- Events -----------------------------------------------------------------------------------------------------

const hitOf = (target) => {
  const hit = target.closest?.(".gx-box, .gx-fh");
  const frame = target.closest?.("[data-repo]");
  return hit && frame ? { repo: frame.dataset.repo, id: hit.dataset.id } : null;
};

function onClick(event) {
  const t = event.target;
  const inPanel = t.closest("[data-wt-agent]");
  if (inPanel && A.el.panel.contains(inPanel)) {
    pressBandAgent(inPanel.dataset.wtAgent); // iss-00668 D-07: an agent of the worktree's panel opens its chat
    return;
  }
  const only = t.closest("[data-only]");
  if (only) return A.ctx.only(only.dataset.only);
  const wide = t.closest("[data-unfocus]");
  if (wide) return A.ctx.navigate(atPath(wide.dataset.unfocus));
  const act = t.closest("[data-act]");
  if (act) {
    const a = act.dataset.act;
    if (a === "zin") zoomCenter(1.25);
    else if (a === "zout") zoomCenter(0.8);
    else if (a === "z100") zoomCenter(1 / A.s);
    else if (a === "fit") fit();
    else if (a === "arrange") arrange();
    else if (a === "rewrap") rewrap();
    else if (a === "legend") {
      A.legend = !A.legend;
      renderLegend();
    } else if (a === "close") {
      closePanel();
    } else if (a === "focus") {
      if (A.sel) A.ctx.navigate(atPath(A.sel.repo, act.dataset.focus));
    } else if (a === "range") {
      shared.set(act.dataset.range);
      A.range = shared.value;
      A.jumped = false;
      render(A.root, A.ctx);
    }
    return;
  }
  const hl = t.closest("[data-hl]");
  if (hl) {
    A.hl = !A.sel && A.hl === hl.dataset.hl ? null : hl.dataset.hl;
    if (A.sel) {
      A.token++;
      A.sel = null;
      A.detailOpen = false;
      A.path = null;
      A.docState = "loading";
      renderPanel();
    }
    paint();
    return;
  }
  const go = t.closest("[data-goto]");
  if (go) {
    select(go.dataset.gotoRepo, go.dataset.goto, true);
    centerOn(go.dataset.gotoRepo, go.dataset.goto);
  }
}

function onKey(event) {
  if (!A.el) return;
  if (event.key === "Escape") {
    if (event.target?.closest?.(".sd-search")) return; // The search handles its own Escape.
    if (A.menu?.isOpen()) return; // the menu's own Esc (graph/view_menu.js) closes it
    if (A.legend) {
      A.legend = false;
      renderLegend();
      return;
    }
    if (A.wtPanel) {
      closeWtPanel();
      return;
    }
    if (A.agentPanel) {
      closeAgentPanel();
      return;
    }
    if (A.cmdSel) {
      A.cmdSel = null;
      paintCmdSel();
    }
    if (A.cleanup) {
      A.cleanup = false;
      renderPanel();
    } else if (A.detailOpen) closePanel();
    else if (A.sel) select(null);
    else if (A.hl) {
      A.hl = null;
      paint();
    }
    return;
  }
  const band = event.target.closest?.("[data-cmd-agent]");
  if (band && A.el.view.contains(band) && (event.key === "Enter" || event.key === " ")) {
    event.preventDefault();
    pressBandAgent(band.dataset.cmdAgent);
    return;
  }
  const item = event.target.closest?.("[data-cmd-wt], [data-cmd-fold]");
  if (item && A.el.view.contains(item) && (event.key === "Enter" || event.key === " ")) {
    event.preventDefault();
    pressBandItem(item.dataset.cmdWt ?? item.dataset.cmdFold);
    return;
  }
  const target = event.target.closest?.(".gx-box, .gx-fh");
  if (target && A.el.view.contains(target) && (event.key === "Enter" || event.key === " ")) {
    event.preventDefault();
    const hit = hitOf(target);
    if (!hit) return;
    if (!event.repeat) select(hit.repo, hit.id);
  }
}

let resizeTimer = 0;
function onResize() {
  if (!A.el || A.el.view.hidden) return;
  A.anim?.finish();
  applyT();
  // iss-00693 D-08: until the size holds, a waiting press's results are of another size; the press goes on after it
  A.settling = true;
  if (A.pending) A.pending.stale = true;
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    A.settling = false;
    relayout();
    schedulePrepare(); // iss-00693 D-05: the size settled
  }, RESIZE_SETTLE);
}

// Without a plan, only a new width composes the frames again (each repository's width depends on it); the zoom and
// position stay. With a plan (iss-00683 R-06), a new width or height chooses the widths again.
const seenSize = () => ({ w: seenWidth(), h: seenHeight() });
function relayout() {
  if (!A.el || A.el.view.hidden || !A.ctx) return;
  if (A.intent) {
    // iss-00693 D-04 step 6, D-08: a press not drawn yet goes on for the new size (round-2 P3: the room's size is taken
    // first, whatever resize the press had)
    const { resize } = A.intent;
    dropPending();
    const width = seenWidth();
    if (width !== A.width) {
      A.width = width;
      updateDepths();
    }
    A.height = seenHeight();
    arrange({ resize, again: true });
    return;
  }
  if (A.plan) {
    const z = seenSize();
    // iss-00690 R-02: the same width and a height within a quarter of the chosen one (a phone's address bar) keep the
    // plan and only fit the camera again; while the repositories load or a new choice waits, the size waits as before
    if (!busy() && !A.resizePending && keepsPlan(A.plan.view, z)) return refit();
    if (z.w === A.plan.view.w && z.h === A.plan.view.h) return;
    reapply();
    return;
  }
  if (seenWidth() === A.width) return;
  if (!A.moved) A.jumped = false; // the first view again, for the new room
  render(A.root, A.ctx);
}

// A new size of the room chooses the plan again as its kind was chosen (iss-00692 D-05): a width plan at the zoom of
// now, a fit plan by the search.
function reapply() {
  if (A.plan?.kind === "width") rewrap({ resize: true });
  else arrange({ resize: true });
}

// The plan, its widths and every repository's drawing stay (their signatures hold no height); the room's height takes
// the new one and the camera fits the new room unless the reader moved it (iss-00690 D-04). A.plan.view stays the size
// the plan was chosen for: slight heights in a row compare with it.
function refit() {
  A.height = seenHeight();
  setCamera(cameraAfter(A.plan.moved, null));
}

function onTap(target) {
  const band = target.closest("[data-cmd-agent]");
  if (band) {
    pressBandAgent(band.dataset.cmdAgent);
    return;
  }
  const item = target.closest("[data-cmd-wt], [data-cmd-fold]");
  if (item) {
    pressBandItem(item.dataset.cmdWt ?? item.dataset.cmdFold);
    return;
  }
  const clean = target.closest(".gx-clean");
  const frame = target.closest("[data-repo]");
  if (clean && frame) {
    const repo = frame.dataset.repo;
    const all = D.cleanupMap(R.get(repo).structure);
    A.token++;
    A.sel = null;
    A.detailOpen = false;
    A.path = null;
    A.cmdSel = null;
    A.agentPanel = null;
    A.wtPanel = null;
    paintCmdSel();
    A.cleanup = { repo, list: clean.dataset.ids.split(" ").map((id) => all.get(id) || { id, text: "" }) };
    paint();
    renderPanel();
    return;
  }
  const hit = hitOf(target);
  if (!hit) {
    if (A.sel) select(null);
    else if (A.wtPanel) closeWtPanel();
    else if (A.agentPanel) closeAgentPanel();
    else if (A.cmdSel) {
      A.cmdSel = null;
      paintCmdSel();
    }
    return;
  }
  const slot = target.closest(".sd-orca"); // iss-00621 D-03: the agents' tab opens on the pressed agent
  if (slot) {
    select(hit.repo, hit.id, true);
    A.pn?.openAgent(markAgentAt(slot, target));
    A.cmdSel = markAgentAt(slot, target); // its lines stand out (iss-00616 R-06)
    paintCmdSel();
    return;
  }
  if (A.cmdSel) {
    A.cmdSel = null;
    paintCmdSel();
  }
  select(hit.repo, hit.id);
}

// --- Zoom and pan (the structure graph's formulas on the composed world) -----------------------------------------

function applyT() {
  if (!A.el) return;
  A.el.world.style.transform = `translate(${A.tx}px, ${A.ty}px) scale(${A.s})`;
  const z = A.el.tools.querySelector(".zoomval");
  if (z) z.textContent = `${Math.round(A.s * 100)}%`;
  A.motion?.moved(); // iss-00646 D-04: every move of the graph stills the lines for a moment
  if (A.light && !A.moving) refreshWindow(); // iss-00696 D-05: not on the way of a moving (its start drew both ends)
}

function barBottom() {
  const view = A.el.view.getBoundingClientRect();
  let bottom = view.top;
  for (const el of [A.el.next, A.el.sum, isPhone() ? null : A.el.tools]) {
    if (!el || el.hidden || !el.offsetParent) continue;
    bottom = Math.max(bottom, el.getBoundingClientRect().bottom);
  }
  return bottom - view.top;
}

const worldSize = () => ({ width: Math.max(1, A.comp?.width || 1), height: Math.max(1, A.comp?.height || 1) });

// The world's rectangle seen in the graph area below the bar (iss-00617 D-03, keepPlace).
function viewRect() {
  return viewRectOf(A);
}
function viewRectOf({ s, tx, ty }) {
  const v = A.el.view;
  return { x1: -tx / s, y1: (barBottom() - ty) / s, x2: (v.clientWidth - tx) / s, y2: (v.clientHeight - ty) / s };
}

// The first view (iss-00629 D-03): on a PC the world fits the graph area's width from its left (no part past it), read
// down by panning; on a phone the structure graph's 74% from the left. Recompute the width as graphs arrive, until
// the reader takes control. When an earlier graph is late, keepPlace also compensates for the change in height.
const initialScale = () => isPhone() ? 0.74 : Math.min(1, seenWidth() / worldSize().width);
function initialView() {
  A.s = initialScale();
  A.tx = isPhone() ? 4 : 8;
  A.ty = barBottom() + 8;
}

const fitScale = (max = 1) => {
  const v = A.el.view;
  const L = worldSize();
  const top = barBottom() + 8;
  return Math.min(max, (v.clientWidth - 16) / L.width, (v.clientHeight - top - 16) / L.height);
};
// The structure graph's least zoom (0.12, or what shows the whole graph) with a lower floor: every repository's
// graph in one world can need less than graph.js's 0.02 to fit (R-07; e.g. 12812 × 38520 px at 1000 or 390 px).
const minScale = () => Math.max(0.002, Math.min(0.12, fitScale()));

// The camera that shows the whole world at most at `max` (iss-00683 D-04): "fit" at 100%, "整えて収める" at 200%.
function fitCamera(max) {
  const v = A.el.view;
  const L = worldSize();
  const top = barBottom() + 8;
  const s = Math.max(minScale(), fitScale(max));
  return { s, tx: (v.clientWidth - L.width * s) / 2, ty: top + Math.max(0, (v.clientHeight - top - 8 - L.height * s) / 2) };
}
function setCamera(c) {
  A.s = c.s;
  A.tx = c.tx;
  A.ty = c.ty;
  applyT();
}
// The reader moved the graph; after "整えて収める" a new size of the room keeps the zoom then (R-06).
function markMoved() {
  A.anim?.finish(); // F-01: a pan starts from the end of the moving
  A.moved = true;
  if (A.plan) A.plan.moved = true;
  A.want = null;
}

// "配置を変えずに収める" (the 0 key): the frames as they are, at most at 100%.
function fit() {
  A.anim?.finish();
  markMoved();
  setCamera(fitCamera(1));
}

function zoomAt(f, cx, cy) {
  A.anim?.finish();
  const ns = Math.min(2, Math.max(minScale(), A.s * f));
  markMoved();
  A.tx = cx - (cx - A.tx) * (ns / A.s);
  A.ty = cy - (cy - A.ty) * (ns / A.s);
  A.s = ns;
  applyT();
}

function zoomCenter(f) {
  const v = A.el.view;
  zoomAt(f, v.clientWidth / 2, v.clientHeight / 2);
}

const boxEl = (repo, id) => A.el.world.querySelector(`[data-repo="${CSS.escape(repo)}"] [data-id="${CSS.escape(id)}"]`);

function keepAbovePanel(repo, id) {
  const el = boxEl(repo, id);
  if (!el) return;
  const vb = A.el.view.getBoundingClientRect();
  const b = el.getBoundingClientRect();
  const top = vb.top + barBottom() + 8;
  const bottom = vb.bottom - A.el.panel.offsetHeight - 12;
  if (b.top >= top && b.bottom <= bottom) return;
  markMoved();
  A.ty += top + Math.max(0, (bottom - top - b.height) / 2) - b.top;
  applyT();
}

function centerOn(repo, id) {
  A.anim?.finish();
  const el = boxEl(repo, id);
  if (!el) return;
  const vb = A.el.view.getBoundingClientRect();
  const b = el.getBoundingClientRect();
  const off = isPhone() ? 0 : A.el.panel.classList.contains("is-open") ? (A.el.panel.offsetWidth + 10) / 2 : 0;
  markMoved();
  A.tx += vb.left + vb.width / 2 - off - (b.left + b.width / 2);
  A.ty += vb.top + (isPhone() ? vb.height * 0.3 : vb.height / 2) - (b.top + b.height / 2);
  applyT();
}

function bindView() {
  const v = A.el.view;
  const pts = new Map();
  let tap = null;
  let pinch = null;
  const two = () => {
    const [a, b] = [...pts.values()];
    const r = v.getBoundingClientRect();
    return { d: Math.hypot(a.x - b.x, a.y - b.y), cx: (a.x + b.x) / 2 - r.left, cy: (a.y + b.y) / 2 - r.top };
  };
  v.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 1) tap = { x: e.clientX, y: e.clientY, t: performance.now(), target: e.target, moved: false };
    if (pts.size === 2) {
      if (tap) tap.moved = true;
      pinch = two();
    }
  });
  v.addEventListener("pointermove", (e) => {
    const p = pts.get(e.pointerId);
    if (!p) return;
    const dx = e.clientX - p.x;
    const dy = e.clientY - p.y;
    p.x = e.clientX;
    p.y = e.clientY;
    if (pts.size === 1 && tap) {
      if (!tap.moved && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) > 6) {
        tap.moved = true;
        v.classList.add("is-drag");
        try {
          v.setPointerCapture(e.pointerId);
        } catch {
          // a synthetic or finished pointer
        }
      }
      if (tap.moved) {
        markMoved();
        A.tx += dx;
        A.ty += dy;
        applyT();
      }
    } else if (pts.size === 2 && pinch) {
      const n = two();
      markMoved();
      A.tx += n.cx - pinch.cx;
      A.ty += n.cy - pinch.cy;
      if (pinch.d > 0) zoomAt(n.d / pinch.d, n.cx, n.cy);
      else applyT();
      pinch = n;
    }
  });
  const end = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId);
    if (pts.size < 2) pinch = null;
    if (pts.size === 0) {
      const t = tap;
      tap = null;
      v.classList.remove("is-drag");
      if (t && !t.moved && e.type === "pointerup" && performance.now() - t.t < 600) onTap(t.target);
    }
  };
  v.addEventListener("pointerup", end);
  v.addEventListener("pointercancel", end);
  // the wheel and the keys (iss-00655): a mouse wheel zooms at the cursor, a trackpad as before, arrows and + - 0
  A.input?.dispose();
  A.input = bindViewInput(v, {
    active: () => !!A.el && !A.el.view.hidden,
    pan: (dx, dy) => {
      markMoved();
      A.tx += dx;
      A.ty += dy;
      applyT();
    },
    zoomAt,
    zoomCenter,
    fit,
  });
}

// --- "整えて収める" (iss-00683 D-03 to D-05, D-07) ---------------------------------------------------------------

// The context a plan belongs to: the range, and the listed repositories with their parents.
const planCtx = () => `${A.range}|${A.ctx?.route?.params.get("focus") ?? ""}|${listKey()}`;

// A listed repository is not read yet, is loading, or waits for its layout: "整えて収める" waits (R-07).
function busy() {
  return items().some(({ repository: key }) => !R.has(key) || R.get(key).status === "loading" || needsLayout(key));
}

// The room the whole world is fitted in, as fitCamera measures it.
function arrangeView() {
  const v = A.el.view;
  return { width: v.clientWidth - 16, height: v.clientHeight - (barBottom() + 8) - 16 };
}

// The routing's problems of every repository's graph.
const problemsNow = () => [...R.values()].reduce((n, r) => n + (r.eg?.problems ?? 0), 0);

// The world's centre of every Scope's box and frame, by its repository and id, in the composed order (D-05).
function scopeCentres(comp, layoutOf) {
  const out = new Map();
  for (const key of comp?.order || []) {
    const f = comp.frames.get(key);
    const L = layoutOf(key);
    if (!L || f?.body.kind !== "graph") continue;
    for (const n of L.nodes) out.set(`${key}\n${n.id}`, { repo: key, id: n.id, x: f.body.x + (n.x1 + n.x2) / 2, y: f.body.y + (n.y1 + n.y2) / 2 });
  }
  return out;
}

// The Scope the eye follows across a new arrangement (D-05): the selected one when both show it, else the one of the
// old arrangement nearest the middle of the graph area that the new one shows too. {repo, id, old, now} in world px.
function anchorOf(oldC, newC) {
  const k = A.sel ? `${A.sel.repo}\n${A.sel.id}` : null;
  if (k && oldC.has(k) && newC.has(k)) return pairOf(oldC.get(k), newC.get(k));
  const v = A.el.view;
  const mid = { x: v.clientWidth / 2, y: v.clientHeight / 2 };
  let best = null;
  let bestD = Infinity;
  for (const [key, c] of oldC) {
    if (!newC.has(key)) continue;
    const d = Math.hypot(A.tx + A.s * c.x - mid.x, A.ty + A.s * c.y - mid.y);
    if (d < bestD) {
      bestD = d;
      best = pairOf(c, newC.get(key));
    }
  }
  return best;
}
const pairOf = (o, n) => ({ repo: o.repo, id: o.id, old: { x: o.x, y: o.y }, now: { x: n.x, y: n.y } });

// Where the camera goes after an arrangement (D-04 step 7): after a new size that followed the reader's own zooming or
// panning, the zoom stays and the anchor keeps its place on the screen; otherwise the whole world at 200%.
function cameraAfter(keep, anchor) {
  if (!keep) return fitCamera(ARRANGE.maxScale);
  if (!anchor) return { s: A.s, tx: A.tx, ty: A.ty };
  const p = { x: A.tx + A.s * anchor.old.x, y: A.ty + A.s * anchor.old.y };
  return { s: A.s, tx: p.x - A.s * anchor.now.x, ty: p.y - A.s * anchor.now.y };
}

// iss-00692 R-07 (D-07): after rewrap the zoom stays, the world fits the room's width (centred as fitCamera when it
// fits, else its left edge at the left margin) and the anchor keeps its height on the screen.
function widthCamera(anchor) {
  const v = A.el.view;
  const w = worldSize().width * A.s;
  const tx = w <= v.clientWidth - 16 ? (v.clientWidth - w) / 2 : 8;
  const ty = anchor ? A.ty + A.s * anchor.old.y - A.s * anchor.now.y : A.ty;
  return { s: A.s, tx, ty };
}

// A drawing changes the frames (a repository arrived, was read again, was added or taken away): what the reader looks at
// stays at the same height, and after a pan or zoom at the same x and zoom too. Use the visible selection or the Scope near the
// middle; without a common Scope in view, the top-most frame in view.
function keepPlace(prev, next) {
  const view = viewRect();
  const at = (c) => c.x >= view.x1 && c.x <= view.x2 && c.y >= view.y1 && c.y <= view.y2;
  const seen = new Map([...prev.centres].filter(([, c]) => at(c)));
  const meetsView = (f, v) => f.x1 < v.x2 && f.x2 > v.x1 && f.y1 < v.y2 && f.y2 > v.y1;
  const shift = (x, y, nx, ny) => {
    const s = A.moved ? A.s : initialScale();
    A.tx = A.moved || isPhone() ? A.tx + (x - nx) * s : 8;
    A.ty += y * A.s - ny * s;
    A.s = s;
  };
  const scope = anchorOf(seen, next.centres);
  if (scope) {
    shift(scope.old.x, scope.old.y, scope.now.x, scope.now.y);
    return;
  }
  let top = null; // the top-most frame in view (the innermost of a nest) that is still shown
  for (const [key, f] of prev.comp.frames) {
    if (!next.comp.frames.has(key) || !meetsView(f, view)) continue;
    if (!top || Math.max(f.y1, view.y1) <= Math.max(top.old.y1, view.y1)) top = { old: f, now: next.comp.frames.get(key) };
  }
  if (top) {
    shift(top.old.x1, top.old.y1, top.now.x1, top.now.y1);
    if (!meetsView(top.now, viewRect())) A.ty = barBottom() + 8 - top.now.y1 * A.s; // it became shorter than the place read
  } else if (!A.moved || ![...next.comp.frames.values()].some((f) => meetsView(f, view))) {
    if (!A.moved) initialView();
    else {
      A.tx = 8;
      A.ty = barBottom() + 8;
    }
  }
}

// The box that had the keyboard focus, and giving it back to the box drawn again for the same Scope (D-04 step 5).
function focusedBox() {
  const el = globalThis.document?.activeElement;
  if (!el || !A.el.world.contains(el) || !el.closest?.(".gx-box, .gx-fh")) return null;
  const repo = el.closest("[data-repo]")?.dataset.repo;
  return repo && el.dataset.id ? { repo, id: el.dataset.id } : null;
}
function refocus(f) {
  if (f) A.el.world.querySelector(`[data-repo="${CSS.escape(f.repo)}"] [data-id="${CSS.escape(f.id)}"]:is(.gx-box, .gx-fh)`)?.focus({ preventScroll: true });
}

// Choose each graph's fold width, each frame's and the top's wrapping widths, route the chosen graphs once each and
// fit the whole world at most at 200% (D-04). resize: a new size of the room, after which the reader's own camera is
// kept (R-06). again: the press goes on after a new size dropped its wait (iss-00693 D-04 step 6).
// iss-00693 D-04: the graphs whose routing is not kept are routed by the workers while the page stays live, then drawn
// at once; without workers (or with nothing to route) everything runs in this call as before (F-01 of iss-00683).
function arrange({ resize = false, again = false } = {}) {
  A.anim?.finish();
  if (!A.el || !A.ctx) return;
  if (again && !A.intent) return; // D-08: the press was drawn or cancelled
  dropPending();
  A.again = null;
  clearTimeout(A.againTimer);
  A.againTimer = 0;
  // D-08: a press (or reapply's choice) is a new intent; going on again counts its tries (at most 3, round-4 P3)
  if (again) A.intent = { ...A.intent, tries: Math.min(ARRANGE_TRIES, A.intent.tries + 1), waiting: false };
  else A.intent = { kind: "fit", resize, ctx: planCtx(), tries: 0, waiting: false };
  const intent = A.intent;
  if (resize) {
    const width = seenWidth();
    if (width !== A.width) {
      A.width = width;
      updateDepths();
    }
    A.height = seenHeight();
  }
  if (!items().length) {
    cancelIntent();
    return;
  }
  if (A.el.view.hidden) {
    intent.waiting = true; // F-03: the press goes on once the room is seen (render, relayout)
    return;
  }
  if (busy()) {
    // D-08: the press goes on once the repositories are laid out (stepLayout)
    againLater();
    // R-06: the size settled while the repositories wait; compose with the plan now and choose once they are done
    if (resize || again) render(A.root, A.ctx);
    return;
  }
  const view = arrangeView();
  if (!(view.width > 0 && view.height > 0)) {
    intent.waiting = true; // F-02, F-03
    return;
  }
  const final = intent.tries >= ARRANGE_TRIES; // F-04: the third going on routes on the page and draws
  const t0 = performance.now();
  const keep = resize && !!A.plan?.moved;
  const graphs = searchGraphs();
  const m0 = stats.measures;
  // D-05: the search made ahead for these very inputs is the press's (D-04 step 2)
  const ahead = A.prepared && A.prepared.key === prepareKey(view) ? A.prepared.res : null;
  const res = ahead ?? search(graphs, view);
  const same = Object.keys(graphs).every((key) => res.wraps[key] === wrapsKey(R.get(key).eg.layout.wraps)) && JSON.stringify(res.breaks) === JSON.stringify(A.comp?.rows ?? null);
  const last = { kind: "fit", measures: stats.measures - m0, composes: res.counts.composes, ms: 0, same, kept: false, predicted: res.predicted.scale, scale: null, reused: 0, worker: 0, sync: 0, waited: 0, prepared: !!ahead, tries: intent.tries, final };
  A.lastArrange = last;
  const nextPlan = { kind: "fit", outer: res.outer, graph: res.graph, limits: res.limits, breaks: res.breaks, ctx: planCtx(), moved: keep, view: seenSize() };
  if (same) {
    A.intent = null; // D-08: drawn (nothing to change)
    A.plan = nextPlan;
    for (const key of Object.keys(graphs)) R.get(key).sig = sigOf(key);
    A.moved = true;
    setCamera(cameraAfter(keep, null));
    last.scale = A.s;
    last.ms = Math.round(performance.now() - t0);
    return;
  }
  const keys = Object.keys(graphs);
  const need = livePool() && !final ? routingsMissing(keys, res).map((m) => ({ ...m, job: routeOnWorker(m.key, m.k, m.W) })) : [];
  if (!need.length) {
    drawArranged({ plan: nextPlan, keys, view, keep, resize, t0, last });
    return;
  }
  // D-04 step 4: wait for the workers; the bar shows the press waiting and the graph moves as before
  const gen = A.gen;
  const content = Object.fromEntries(keys.map((key) => [key, contentKey(key)]));
  A.pending = { gen, plan: nextPlan, res, keep, resize, t0, ctx: planCtx(), view, width: A.width, content, last };
  last.worker = need.length;
  renderBar();
  Promise.allSettled(need.map((n) => n.job)).then(() => {
    if (gen !== A.gen || !A.el) return; // dropped: whoever dropped it put the bar back
    const p = A.pending;
    A.pending = null;
    renderBar();
    const now = arrangeView();
    const fits =
      !p.stale && // D-08: the room changed size during the wait
      !A.el.view.hidden &&
      planCtx() === p.ctx &&
      now.width === p.view.width &&
      now.height === p.view.height &&
      A.width === p.width &&
      keys.every((key) => R.has(key) && R.get(key).status === "ok" && contentKey(key) === p.content[key]);
    if (!fits) {
      againLater(); // F-02: the results belong to another moment; D-08: the press goes on with the inputs of now
      return;
    }
    p.last.waited = Math.round(performance.now() - p.t0);
    // F-01: a graph whose worker failed is routed here by layoutRepo (no routing kept for it)
    drawArranged({ plan: p.plan, keys, view: p.view, keep: p.keep, resize: p.resize, t0: p.t0, last: p.last });
  });
}

// The graphs "整えて収める" searches: each shown graph's width now and its unrouted sizes (D-02: kept ones first; only
// the layouts run are counted).
function searchGraphs() {
  const graphs = {};
  for (const { repository: key } of items()) {
    const r = R.get(key);
    const z = A.sizes?.[key];
    if (!r?.eg || z?.status !== "ok" || !(z.shown > 0)) continue;
    const content = contentKey(key);
    graphs[key] = { current: graphWidthOf(key), measure: (W) => measureOf(key, W, { counted: true, content }) };
  }
  return graphs;
}
function search(graphs, view) {
  const S = A.shape;
  return planArrange({
    repos: items(),
    sizes: A.sizes || {},
    options: { range: A.range, width: A.width, bands: S?.bands, keep: S?.keep, other: S?.other },
    graphs,
    view,
    prev: A.plan,
  });
}

// The graphs of a chosen arrangement whose routing is neither the drawn one nor kept (D-04 step 3): {key, k, W}.
function routingsMissing(keys, res) {
  const out = [];
  for (const key of keys) {
    const r = R.get(key);
    const W = res.graph[key];
    if (r.eg && r.sig === sigOf(key, W)) continue;
    const k = `${contentKey(key)}|${res.wraps[key]}`;
    if (!r.routes.has(k)) out.push({ key, k, W });
  }
  return out;
}

// --- iss-00693 D-05: the press made ahead -------------------------------------------------------------------------
// While the graph is seen and settled, the search a press would make now is made in an idle moment and its graphs are
// routed on the workers; nothing on the screen changes. A press with the same inputs uses both at once.

// Everything the search reads: the range and the repositories, the room, the widths, the sizes, the bands, the plan
// (its widths are the search's start) and each graph's contents and width.
function prepareKey(view) {
  const S = A.shape;
  const p = A.plan;
  const graphs = items().map(({ repository: key }) => {
    const r = R.get(key);
    return r?.status === "ok" && r.structure?.scopes.length ? `${key}=${contentKey(key)}@${graphWidthOf(key)}` : `${key}:${r?.status ?? "none"}`;
  });
  return JSON.stringify([planCtx(), view.width, view.height, A.width, A.sizes, S ? [S.bands, S.keep, S.other] : null, p ? [p.outer, p.graph, p.limits] : null, graphs]);
}

function schedulePrepare() {
  if (A.light || !livePool() || A.prepTimer) return; // iss-00696 D-08: a touch device prepares nothing ahead
  if (typeof globalThis.requestIdleCallback === "function") A.prepTimer = { idle: true, id: requestIdleCallback(runPrepare, { timeout: 1000 }) };
  else A.prepTimer = { idle: false, id: setTimeout(runPrepare, 300) };
}
function cancelPrepare() {
  const t = A.prepTimer;
  A.prepTimer = null;
  if (!t) return;
  if (t.idle) globalThis.cancelIdleCallback?.(t.id);
  else clearTimeout(t.id);
}
function runPrepare() {
  A.prepTimer = null;
  prepare();
}

function prepare() {
  if (A.light) return; // iss-00696 D-08
  if (!A.el || !A.ctx || !livePool() || A.el.view.hidden || globalThis.document?.hidden || !items().length) return; // F-03
  if (busy() || A.pending || A.anim) return;
  const view = arrangeView();
  if (!(view.width > 0 && view.height > 0)) return; // F-03
  const key = prepareKey(view);
  if (A.prepared?.key !== key) A.prepared = { key, res: search(searchGraphs(), view) };
  const { res } = A.prepared;
  // F-02: a routing kept only for the contents it was asked for (routeOnWorker)
  for (const m of routingsMissing(Object.keys(res.graph).filter((k) => R.get(k)?.eg), res)) routeOnWorker(m.key, m.k, m.W);
}

// One graph's routing on a worker, kept by its contents and wraps when it comes back for the same structure (D-02);
// a failure or a result of the wrong shape keeps nothing (F-01).
function routeOnWorker(key, k, W) {
  const r = R.get(key);
  const flights = r.inflight;
  if (flights.has(k)) return flights.get(k);
  const routes = r.routes;
  const content = contentKey(key);
  const job = A.pool
    .route(r.structure.scopes, r.structure.cleanup, routeOptions(key, r, W))
    .then((eg) => {
      const ok = eg && eg.layout && Array.isArray(eg.layout.nodes) && Array.isArray(eg.routes) && eg.G;
      if (ok && R.get(key) === r && r.routes === routes && contentKey(key) === content) keepRoute(r, k, eg);
    })
    .catch(() => {})
    .finally(() => flights.delete(k));
  flights.set(k, job);
  return job;
}

// Drop a press waiting for its routings (D-04 step 6): its results draw nothing; the bar comes back.
function dropPending({ bar = true } = {}) {
  A.gen++;
  if (!A.pending) return;
  A.pending = null;
  if (bar && A.el) renderBar();
}

// iss-00693 D-08: the press is cancelled (another range or list, another arrangement, leaving, no data): nothing of it
// is drawn later.
function cancelIntent({ bar = true } = {}) {
  A.intent = null;
  clearTimeout(A.againTimer);
  A.againTimer = 0;
  A.again = null;
  dropPending({ bar });
}

// D-08: the press goes on with the inputs of now, once: after the size holds (relayout does it), after the
// repositories are laid out (stepLayout runs A.again), else in a moment. One going on is reserved at a time.
function againLater() {
  const intent = A.intent;
  if (!intent || A.againTimer || A.again || A.settling) return;
  if (busy()) {
    A.resizePending = true;
    A.again = { resize: intent.resize, ctx: intent.ctx, again: true };
    return;
  }
  A.againTimer = setTimeout(() => {
    A.againTimer = 0;
    arrange({ resize: intent.resize, again: true });
  }, 0);
}

const roomSeen = () => !!A.el && !A.el.view.hidden && (({ width, height }) => width > 0 && height > 0)(arrangeView());
// D-09: a pool broken by failures in a row routes nothing (the page routes, F-01)
const livePool = () => (A.pool && !A.pool.broken ? A.pool : null);

// Draw a chosen arrangement (D-04 step 5): every chosen graph laid out (its routing kept, else routed here), the world
// written once, the old one back when the new one is no better (R-09 of iss-00683), the Scope the eye follows, the
// camera and the moving. The camera and the old picture are those of this moment.
function drawArranged({ plan, keys, view, keep, resize, t0, last }) {
  A.intent = null; // D-08: the press is drawn (also when the old arrangement is kept)
  const before = { scale: scaleOf(worldSize(), view, ARRANGE.maxScale), problems: problemsNow() };
  const prev = A.plan;
  const saved = new Map([...R].map(([key, r]) => [key, { eg: r.eg, sig: r.sig, html: r.html }]));
  const oldComp = A.comp;
  const oldCentres = scopeCentres(oldComp, (key) => saved.get(key)?.eg?.layout);
  const focused = focusedBox();
  const from = { s: A.s, tx: A.tx, ty: A.ty };
  const l0 = stats.layouts;
  const u0 = stats.reuses;
  A.plan = plan;
  for (const key of keys) layoutRepo(key);
  last.sync = stats.layouts - l0;
  last.reused = stats.reuses - u0;
  A.moved = true;
  draw(); // R-07: the world is written once, after every repository's routing
  Object.assign(A, from); // the camera is chosen below from the old one
  refocus(focused);
  const done = (camera) => {
    setCamera(camera);
    last.scale = A.s;
    last.ms = Math.round(performance.now() - t0);
  };
  const after = { scale: scaleOf(worldSize(), view, ARRANGE.maxScale), problems: problemsNow() };
  if (keepCurrent(before, after)) {
    // R-09: the new arrangement is no better once routed; the old one, routed before, is drawn again as it was
    // (iss-00692 D-02: its plan keeps its kind, and a width plan uses the reader's zoom: moved stays true)
    A.plan = prev ? { ...prev, moved: prev.kind === "width" || keep, view: seenSize() } : null;
    for (const [key, v] of saved) {
      const r = R.get(key);
      if (!r) continue;
      Object.assign(r, v);
      if (r.eg) r.sig = sigOf(key);
    }
    draw();
    Object.assign(A, from);
    refocus(focused);
    last.kept = true;
    done(cameraAfter(keep, anchorOf(oldCentres, scopeCentres(A.comp, (key) => R.get(key)?.eg?.layout))));
    schedulePrepare();
    return;
  }
  const anchor = anchorOf(oldCentres, scopeCentres(A.comp, (key) => R.get(key)?.eg?.layout));
  const to = cameraAfter(keep, anchor);
  if (resize || reducedMotion() || !oldComp) {
    done(to);
    schedulePrepare(); // D-05: after the drawing (a moving asks again at its end)
    return;
  }
  last.scale = to.s;
  last.ms = Math.round(performance.now() - t0);
  animate(oldComp, saved, anchor, from, to);
}

// "今の幅と倍率に合わせて並べ直す" (iss-00692 D-04): the graph area's width is the one seen over the zoom of now,
// W = seenWidth ÷ s, and the world is composed as without a plan at that width: the top wraps at W − 2·margin, a frame
// of depth d and its graph at bodyWidth(W, d), siblings side by side as far as they fit. The zoom stays, the world fits
// the room's width and the Scope the eye follows keeps its height on the screen (widthCamera, R-07); the height is not
// fitted. A graph whose width stays is not laid out again. resize: a new size of the room (D-05).
function rewrap({ resize = false } = {}) {
  A.anim?.finish();
  if (!A.el || !A.ctx) return;
  cancelIntent(); // iss-00693 D-04 step 6, D-08: another arrangement cancels a press not drawn yet
  if (resize) {
    const width = seenWidth();
    if (width !== A.width) {
      A.width = width;
      updateDepths();
    }
    A.height = seenHeight();
  }
  if (A.el.view.hidden || !items().length) return; // F-02
  if (busy()) {
    if (resize) {
      // R-04: the size settled while the repositories wait; choose again once they are done (stepLayout)
      A.resizePending = true;
      render(A.root, A.ctx);
    }
    return;
  }
  const view = arrangeView();
  if (!(view.width > 0 && view.height > 0)) return; // F-01, as arrange()'s F-02
  if (!(Number.isFinite(A.s) && A.s > 0)) return; // F-01
  const t0 = performance.now();
  const W = Math.max(1, Math.round(seenWidth() / A.s));
  // every frame wraps at the width its depth leaves; a graph shown in this range folds at it too (as arrange()'s
  // graphs: one not shown keeps its width, so that it is not laid out for nothing, nor left waiting after a later plan)
  const graph = {};
  const limits = {};
  for (const { repository: key } of items()) {
    limits[key] = bodyWidth(W, depthOf(key));
    const z = A.sizes?.[key];
    if (R.get(key)?.eg && z?.status === "ok" && z.shown > 0) graph[key] = limits[key];
  }
  const nextPlan = { kind: "width", width: W, outer: W - 2 * REPO.margin, graph, limits, breaks: null, ctx: planCtx(), moved: true, view: seenSize() };
  const saved = new Map([...R].map(([key, r]) => [key, { eg: r.eg, sig: r.sig, html: r.html }]));
  const oldComp = A.comp;
  const oldCentres = scopeCentres(oldComp, (key) => saved.get(key)?.eg?.layout);
  const focused = focusedBox();
  const from = { s: A.s, tx: A.tx, ty: A.ty };
  const l0 = stats.layouts;
  const u0 = stats.reuses;
  A.plan = nextPlan;
  for (const { repository: key } of items()) layoutRepo(key);
  A.moved = true;
  draw();
  Object.assign(A, from); // the camera is chosen below from the old one
  refocus(focused);
  const layouts = stats.layouts - l0;
  const rect = (f) => [f.x1, f.y1, f.x2, f.y2].join(",");
  const same =
    layouts === 0 &&
    stats.reuses === u0 && // iss-00693 D-02: a routing used again is a new drawing too
    !!oldComp &&
    oldComp.frames.size === A.comp.frames.size &&
    [...A.comp.frames].every(([key, f]) => oldComp.frames.has(key) && rect(oldComp.frames.get(key)) === rect(f));
  A.lastArrange = { kind: "width", width: W, layouts, same, scale: A.s, ms: 0 };
  if (same) setCamera(widthCamera(null)); // R-07: the height stays
  else {
    const anchor = anchorOf(oldCentres, scopeCentres(A.comp, (key) => R.get(key)?.eg?.layout));
    const to = widthCamera(anchor); // R-07: the zoom stays, the width fits, the anchor keeps its height
    if (resize || reducedMotion() || !oldComp) setCamera(to);
    else animate(oldComp, saved, anchor, from, to);
  }
  A.lastArrange.ms = Math.round(performance.now() - t0);
}

// The moving of a new arrangement (D-06): every frame from its old place, every box, frame and folded group inside it
// from its old place in the world (less its frame's move, which carries it); the new ones fade in.
function animate(oldComp, saved, anchor, from, to) {
  // iss-00696 D-05: the parts seen at the start and at the end are drawn before the moving items are read
  if (A.light) {
    refreshWindow({ force: true, also: to });
    A.moving = true;
  }
  const comp = A.comp;
  const items = [];
  for (const section of A.el.world.querySelectorAll("section.ax-repo")) {
    const key = section.dataset.repo;
    const o = oldComp.frames.get(key);
    const n = comp.frames.get(key);
    if (!o || !n) {
      items.push({ el: section, fade: true });
      continue;
    }
    const fd = { x: o.x1 - n.x1, y: o.y1 - n.y1 };
    items.push({ el: section, dx: fd.x, dy: fd.y });
    const oldAt = cornersOf(o, saved.get(key)?.eg?.layout);
    const newAt = cornersOf(n, R.get(key)?.eg?.layout);
    for (const el of section.querySelectorAll(".gx-box, .gx-frame, .gx-clean")) {
      const k = el.dataset.clean != null ? `c:${el.dataset.clean}` : `n:${el.dataset.id}`;
      const a = oldAt.get(k);
      const b = newAt.get(k);
      items.push(a && b ? { el, dx: a.x - b.x - fd.x, dy: a.y - b.y - fd.y } : { el, fade: true });
    }
  }
  A.anim = moveItems({
    world: A.el.world,
    items,
    from,
    to,
    anchor,
    apply: setCamera,
    onEnd: () => {
      A.anim = null;
      A.moving = false;
      refreshWindow({ force: true }); // iss-00696 D-05: the window of the end's camera
      checkRows(); // the measuring held back while the frames moved
      paintCommand();
      schedulePrepare();
    },
  });
}

// The world's top left corner of every box, frame and folded group of a repository's graph, by its element's key.
function cornersOf(frame, L) {
  const out = new Map();
  if (!L || frame.body.kind !== "graph") return out;
  for (const n of L.nodes) out.set(`n:${n.id}`, { x: frame.body.x + n.x1, y: frame.body.y + n.y1 });
  for (const g of L.groups) out.set(`c:${g.key}`, { x: frame.body.x + g.x1, y: frame.body.y + g.y1 });
  return out;
}

// The number of rows, the top's included, where two frames or more stand side by side.
function sideRows(rows) {
  let n = 0;
  for (const { ids, starts } of Object.values(rows || {})) {
    const first = new Set(starts);
    let frames = 0;
    ids.forEach((id, i) => {
      if (i > 0 && first.has(id)) {
        if (frames >= 2) n++;
        frames = 0;
      }
      if (id !== "@") frames++;
    });
    if (frames >= 2) n++;
  }
  return n;
}

function preparedNow(view) {
  if (!A.prepared || busy() || !(view.width > 0 && view.height > 0) || A.prepared.key !== prepareKey(view)) return false;
  const { res } = A.prepared;
  return routingsMissing(Object.keys(res.graph).filter((k) => R.get(k)?.eg), res).length === 0;
}

/** What "整えて収める" chose and what it cost, for the page's tests and the browser check (iss-00683 D-07). */
export function arrangeAudit() {
  if (!A.el) return null;
  const view = arrangeView();
  const frames = {};
  for (const [key, f] of A.comp?.frames || []) frames[key] = [f.x1, f.y1, f.x2, f.y2];
  const wraps = {};
  for (const [key, r] of R) if (r.eg) wraps[key] = wrapsKey(r.eg.layout.wraps);
  const p = A.plan;
  return {
    plan: p ? { kind: p.kind, ...(p.kind === "width" ? { width: p.width } : {}), outer: p.outer, graph: p.graph, limits: p.limits, moved: p.moved } : null,
    busy: busy(),
    routes: stats.layouts,
    measures: stats.measures,
    composes: stats.composes,
    last: A.lastArrange,
    animating: !!A.anim,
    s: A.s,
    fitScale: A.comp ? scaleOf(worldSize(), view, ARRANGE.maxScale) : null,
    world: worldSize(),
    view,
    rows: A.comp?.rows ?? null,
    frames,
    wraps,
    side: sideRows(A.comp?.rows),
    // iss-00693 D-06: a press waiting for its routings, the press made ahead for now with every routing it needs kept,
    // the routing workers and the routings used again
    pending: !!A.pending,
    prepared: preparedNow(view),
    workers: livePool()?.size ?? 0,
    workersAlive: livePool()?.alive ?? 0, // iss-00696 D-08: the workers there now
    intent: A.intent ? { kind: A.intent.kind, tries: A.intent.tries } : null, // D-08
    reuses: stats.reuses,
    drawn: drawnAudit(), // iss-00696 R-07
  };
}

// --- The line check on the page, per repository (D-07) -------------------------------------------------------------

const TOTALS = ["boxHits", "ownHits", "overlaps", "diagonal", "portShare", "trunkOverlaps", "frameExits", "failed", "missing", "markOverflow", "edges"];

/** The structure graph's edgeAudit for every repository frame, measured from its graph area, and the totals. */
export function edgeAudit(options = {}) {
  if (!A.el) return null;
  if (!A.light) return measureEdges(options);
  // iss-00696 D-06: every part drawn as now while it measures, then the light drawing again (F-03)
  A.full = true;
  try {
    if (syncBodies()) paint();
    return measureEdges(options);
  } finally {
    A.full = false;
    refreshWindow({ force: true });
  }
}

function measureEdges(options) {
  const repos = {};
  for (const [key, body] of bodies()) {
    const r = R.get(key);
    if (!r?.eg) continue;
    const { G, routes } = r.eg;
    const wb = body.getBoundingClientRect();
    const rect = (el) => {
      const b = el.getBoundingClientRect();
      return { x1: (b.left - wb.left) / A.s, y1: (b.top - wb.top) / A.s, x2: (b.right - wb.left) / A.s, y2: (b.bottom - wb.top) / A.s };
    };
    const obs = G.obs.map((o) => {
      if (o.lane) return o;
      const [kind, id] = [o.key.slice(0, 1), o.key.slice(2)];
      const el = kind === "c" ? body.querySelector(`.gx-clean[data-clean="${CSS.escape(id)}"]`) : body.querySelector(`[data-id="${CSS.escape(id)}"]:is(.gx-box, .gx-frame)`);
      if (!el) return { ...o, missing: true };
      const rr = rect(el);
      if (el.classList.contains("gx-frame") && !el.classList.contains("is-compact")) {
        const fm = el.querySelector(".gx-fm");
        return { ...rr, y2: Math.max(rect(fm).y2 + 3, o.y2), key: o.key };
      }
      return { ...rr, key: o.key };
    });
    const res = audit(
      routes.map((rt) => ({ pts: rt.pts, failed: rt.failed, ka: G.obs[G.edges[rt.ei].a].key, kz: G.obs[G.edges[rt.ei].z].key })),
      obs,
      options,
    );
    const drift = Math.max(0, ...G.obs.map((o, i) => (o.lane ? 0 : Math.max(Math.abs(o.x1 - obs[i].x1), Math.abs(o.y1 - obs[i].y1), Math.abs(o.x2 - obs[i].x2)))));
    let markOverflow = 0;
    for (const el of body.querySelectorAll(".gx-box, .gx-frame")) {
      const marks = el.querySelectorAll(".orca-mark");
      if (!marks.length) continue;
      const rr = rect(el);
      const cs = getComputedStyle(el);
      const right = rr.x2 - (parseFloat(cs.borderRightWidth) || 0) - (parseFloat(cs.paddingRight) || 0);
      if ([...marks].some((m) => rect(m).x2 > right + 0.5 || rect(m).y2 > rr.y2 + 0.5)) markOverflow++;
    }
    repos[key] = {
      ...res,
      edges: routes.length,
      iters: r.eg.iters,
      ms: r.eg.ms,
      unmapped: r.eg.unmapped,
      widenLeft: r.eg.widen.length,
      missing: obs.filter((o) => o.missing).length,
      drift: Math.round(drift * 10) / 10,
      markOverflow,
    };
  }
  const total = Object.fromEntries(TOTALS.map((name) => [name, 0]));
  for (const res of Object.values(repos)) for (const name of TOTALS) total[name] += Number(res[name]) || 0;
  return { repos, total };
}

export default {
  id: "allgraph",
  title: "構造",
  icon: "layers",
  styles: ["/assets/views/_shared/parts.css", "/assets/views/_shared/scope_tabs.css", "/assets/views/_shared/panel.css", "/assets/views/graph.css", "/assets/views/allgraph.css"],
  render,
  dispose,
};
