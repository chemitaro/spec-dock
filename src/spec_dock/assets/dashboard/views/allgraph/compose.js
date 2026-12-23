// The cross-repository structure's frames (iss-00614 D-03; Epic epic-00612 D-04): from the list API's repositories,
// their parents, and each one's laid-out structure graph, the rectangles of the repository frames nested as their
// main checkouts' paths contain one another, which to show in the chosen range, and the band each frame can
// take later between its heading and its contents.
// Inside a frame, below its heading, warnings and band, its own graph comes first and its children follow in the
// list's order, left to right in rows no wider than the frame's usable width (iss-00629 D-01): a child that fits sits
// right of the graph. A frame without a graph (loading, no Scope, nothing in this range) puts its children below its
// line. Sibling frames, the top level included, wrap the same way.
// Pure computation: no DOM, the same px as graph/layout.js. Each repository's graph inside keeps its own layout and
// its own margin (SIZE.margin); this module only places the frames around them.
import { BAND, wrapSizes } from "../graph/command.js";

// The frame's sizes (px). Copies of allgraph.css: change them together.
export const REPO = {
  head: 40, // the heading row (.ax-head)
  warn: 24, // one warning's row (.ax-warn li)
  line: 28, // one line of text as the contents: loading, no Scope, nothing in this range (.ax-line)
  pad: 16, // inside the frame: left, right and bottom, and between a line of text and the shelf of children
  gap: 16, // between sibling frames, across and down
  minW: 360, // the least width the contents can use
  headW: 280, // the heading's least width
  margin: 8, // around the world
  // iss-00617 D-03: the command band of a frame (.gx-band in the frame, below its heading and warnings) and the band
  // "ほかの場所" above every frame. The items (graph/command.js BAND.h 28) sit this far below their band's top, room for
  // the arcs of one item that bulge 16px up.
  band: 48, // the band's height: 16 above the items, 28 the items, 4 below (the graph's own margin follows)
  bandTop: 16,
  other: 56, // the band above every frame: 16 above the items, 28 the items, 12 below
  otherTop: 16,
};

/** The width the contents of a frame at `depth` (the top is 0) can use when the graph area is `width` wide. */
export function bodyWidth(width, depth) {
  return Math.max(REPO.minW, width - 2 * REPO.margin - 2 * REPO.pad * (depth + 1));
}

const sizeOf = (sizes, key) => (sizes instanceof Map ? sizes.get(key) : sizes?.[key]) || { status: "loading" };

// The parent of every listed repository: one in the same list, else none; one whose parents lead back to itself is at
// the top (F-03), so every repository is drawn once.
function parents(repos) {
  const listed = new Map(repos.map((r) => [r.repository, r.parent ?? null]));
  const out = new Map();
  for (const [key, parent] of listed) {
    let p = listed.has(parent) && parent !== key ? parent : null;
    const seen = new Set([key]);
    for (let q = p; q; q = listed.has(listed.get(q)) ? listed.get(q) : null) {
      if (seen.has(q)) {
        if (q === key) p = null;
        break;
      }
      seen.add(q);
    }
    out.set(key, p);
  }
  return out;
}

// What the contents are (D-03's table): the kind and its height, one for every (range, status, shown, scopes).
function bodyOf(size, range) {
  const next = range === "next";
  if (size.status === "failed") return { kind: "failed", w: 0, h: 0 };
  if (size.status === "folded") return { kind: "folded", w: 0, h: 0 }; // its heading only
  if (size.status !== "ok") return { kind: "loading", w: 0, h: REPO.line };
  if ((size.shown || 0) > 0) return { kind: "graph", w: size.w || 0, h: size.h || 0 };
  const kind = (size.scopes || 0) > 0 ? "quiet" : "empty";
  return { kind, w: 0, h: next ? 0 : REPO.line };
}

// Pack frames of the given sizes left to right in rows no wider than `limit` (a frame wider than it has a row of
// its own), or replay the saved rows if the items still match. Return the offsets and shelf size.
export function pack(items, limit, ids, rec) {
  const savedStarts = rec && rec.ids.length === ids.length && ids.every((id, i) => id === rec.ids[i])
    ? new Set(rec.starts)
    : null;
  const at = [];
  const starts = [];
  let x = 0;
  let y = 0;
  let rowH = 0;
  let w = 0;
  for (const [i, it] of items.entries()) {
    const newRow = savedStarts
      ? i > 0 && savedStarts.has(ids[i])
      : x > 0 && x + REPO.gap + it.w > limit;
    if (i === 0 || newRow) starts.push(ids[i]);
    if (newRow) {
      y += rowH + REPO.gap;
      x = 0;
      rowH = 0;
    }
    if (x > 0) x += REPO.gap;
    at.push({ x, y });
    x += it.w;
    rowH = Math.max(rowH, it.h);
    w = Math.max(w, x);
  }
  return { at, w, h: items.length ? y + rowH : 0, starts };
}

// A band's height and width: wrapped at `width` when it carries its row in numbers (iss-00704 D-03), else as given
// (an object's h and w, or a number's height: F-01). `base` is the band's height above and below its items.
function bandAt(band, width, base) {
  if (band !== null && typeof band === "object" && band.wrap) {
    const ext = wrapSizes(band.wrap, width);
    return { h: base + ext.height - BAND.h, w: ext.width + 2 * REPO.pad, wrap: width };
  }
  const obj = band !== null && typeof band === "object";
  return { h: Math.max(0, Number(obj ? band.h : band) || 0), w: obj ? Number(band.w) || 0 : 0, wrap: null };
}

/**
 * Measure a frame and locate its body and shelf relative to the top of the frame. `aboveY` is the band's top (below
 * the heading and the warnings); a band carrying its row wraps at the contents' width (iss-00704 D-03).
 * @returns {w, h, shelfY, bodyY, bandH, bandWidth: the width the band's row wraps at, or null}
 */
export function frameBox(body, aboveY, band, shelf) {
  const graph = body.kind === "graph";
  const contentsW = Math.max(REPO.headW, graph ? 0 : body.w, shelf?.w ?? 0);
  const b = bandAt(band ?? null, contentsW, REPO.band);
  const bodyY = aboveY + b.h;
  const shelfY = graph ? bodyY : bodyY + body.h + (body.h > 0 ? REPO.pad : 0);
  const contentsH = shelf ? shelfY + shelf.h : bodyY + body.h;
  return { w: Math.max(contentsW + 2 * REPO.pad, b.w), h: contentsH + REPO.pad, shelfY, bodyY, bandH: b.h, bandWidth: b.wrap };
}

/** Measure the world around the outer shelf, including the band above it. */
export function worldBox(top, other) {
  const band = other && Number(other.h) > 0 ? other : null;
  // iss-00704 D-03: a band carrying its row wraps at the outer shelf's width
  const b = band ? bandAt(band, top.w - 2 * REPO.pad, REPO.other) : null;
  const otherH = b ? b.h : 0;
  const w = b ? Math.max(b.w, top.w) : top.w;
  return {
    width: w + 2 * REPO.margin,
    height: top.h + 2 * REPO.margin + otherH,
    other: b ? { x1: REPO.margin, y1: REPO.margin, x2: REPO.margin + w, y2: REPO.margin + otherH, ...(b.wrap !== null ? { wrapWidth: b.wrap } : {}) } : null,
  };
}

/**
 * The repository frames.
 * @param repos   the list API's repositories in its order: [{repository, parent, …}]
 * @param sizes   key → {status: "loading"|"failed"|"folded"|"ok", w, h, shown, scopes, warns, alerts} (a Map or an object;
 *                a missing key is loading)
 * @param options {range, width: the graph area's width at 100%, bands: key → the band's height (px, missing is 0) or
 *                {h, w} (iss-00617: w widens the frame to it), keep: the keys shown whatever the range (a frame kept for
 *                its band, iss-00617 R-03), other: {h, w} of the band above every frame, or null,
 *                plan: {outer, limits: key → width, breaks: container → {ids, starts}} (all optional)}
 * @returns {frames: Map(key → frame), order: [the keys shown, depth first, a parent before its children], width, height,
 *          other: the band above every frame {x1, y1, x2, y2} or null,
 *          rows: container → {ids, starts} for each nonempty container (empty key for the outer shelf)}
 */
export function compose(repos, sizes = {}, options = {}) {
  const range = options.range || "next";
  const width = options.width || 1240;
  const bands = options.bands || {};
  const keep = new Set(options.keep || []);
  const plan = options.plan;
  const rows = {};
  const packContainer = (key, items, limit) => {
    const ids = items.map((item) => item.key);
    const flow = pack(items, limit, ids, plan?.breaks?.[key]);
    if (ids.length) rows[key] = { ids, starts: flow.starts };
    return flow;
  };
  const parentOf = parents(repos);
  const kids = new Map([[null, []]]);
  for (const r of repos) kids.set(r.repository, []);
  for (const r of repos) kids.get(parentOf.get(r.repository)).push(r.repository);

  // Sizes, children first: whether each is shown, its frame's width and height, and its parts relative to it.
  const box = new Map();
  const measure = (key, depth) => {
    const size = sizeOf(sizes, key);
    const shown = kids.get(key).map((k) => measure(k, depth + 1)).filter(Boolean);
    const alerts = size.status === "ok" ? size.alerts || 0 : 0;
    const visible =
      range !== "next" || size.status !== "ok" || (size.shown || 0) > 0 || alerts > 0 || shown.length > 0 || keep.has(key);
    if (!visible) return null;
    const body = { key: "@", ...bodyOf(size, range) };
    const warnH = (size.warns || 0) * REPO.warn;
    const band = bands[key];
    const limit = plan?.limits?.[key] ?? bodyWidth(width, depth);
    // The graph and the children share a shelf. The graph, if present, is its first item.
    const graph = body.kind === "graph";
    const shelf = packContainer(key, graph ? [body, ...shown] : shown, limit);
    // the shelf does not depend on the band; the band (wrapped at the contents' width, iss-00704) sets the body's top
    const { w, h, shelfY, bodyY, bandH, bandWidth } = frameBox(body, REPO.head + warnH, band, graph || shown.length ? shelf : null);
    const at = (graph ? shelf.at.slice(1) : shelf.at).map((o) => ({ x: o.x, y: shelfY + o.y }));
    const b = { key, depth, w, h, warnH, bandH, bodyY, bandWidth, body, shown, at };
    box.set(key, b);
    return b;
  };
  const tops = kids.get(null).map((k) => measure(k, 0)).filter(Boolean);
  const top = packContainer("", tops, plan?.outer ?? width - 2 * REPO.margin);

  const frames = new Map();
  const order = [];
  const place = (b, x1, y1) => {
    const x2 = x1 + b.w;
    const y2 = y1 + b.h;
    const head = { x1, y1, x2, y2: y1 + REPO.head };
    const warn = { x1, y1: head.y2, x2, y2: head.y2 + b.warnH };
    const band = { x1, y1: warn.y2, x2, y2: warn.y2 + b.bandH };
    const body = { kind: b.body.kind, x: x1 + REPO.pad, y: y1 + b.bodyY, w: b.body.kind === "graph" ? b.body.w : 0, h: b.body.h };
    frames.set(b.key, { key: b.key, depth: b.depth, x1, y1, x2, y2, head, warn, band, bandWidth: b.bandWidth, body });
    order.push(b.key);
    b.shown.forEach((k, i) => place(k, x1 + REPO.pad + b.at[i].x, y1 + b.at[i].y));
  };
  const { width: worldW, height, other } = worldBox(top, options.other);
  const otherH = other ? other.y2 - other.y1 : 0;
  tops.forEach((b, i) => place(b, REPO.margin + top.at[i].x, REPO.margin + otherH + top.at[i].y));
  if (!other) return { frames, order, width: worldW, height, other: null, rows };
  return { frames, order, width: worldW, height, rows, other };
}

/**
 * The move that keeps the reader's place when the frames are composed again with another band (iss-00617 D-03, R-05):
 * of prev's frames with a graph whose body meets `view` (the world's rectangle on the screen), the one whose visible top
 * max(body.y, view.y1) is the least (prev's order on a tie); the difference of its body's origin in next.
 * The page moves the world back by it: tx -= dx·s, ty -= dy·s.
 * @returns {dx, dy}, {0, 0} without such a frame or when next has not got it
 */
export function anchorShift(prev, next, view) {
  const none = { dx: 0, dy: 0 };
  if (!prev?.frames || !next?.frames || !view) return none;
  let best = null;
  for (const key of prev.order || []) {
    const f = prev.frames.get(key);
    const b = f?.body;
    if (!b || b.kind !== "graph") continue;
    const meets = b.x < view.x2 && b.x + b.w > view.x1 && b.y < view.y2 && b.y + b.h > view.y1;
    if (!meets) continue;
    const top = Math.max(b.y, view.y1);
    if (!best || top < best.top) best = { key, top, b };
  }
  const n = best && next.frames.get(best.key)?.body;
  if (!n) return none;
  return { dx: n.x - best.b.x, dy: n.y - best.b.y };
}
