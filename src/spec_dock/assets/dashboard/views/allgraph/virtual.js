import { pos } from "../graph/draw.js";
import { esc } from "../graph/marks.js";

export const LITE = { enter: 0.3, leave: 0.34 };

export function levelOf(prev, s) {
  if (s < LITE.enter) return "lite";
  if (s >= LITE.leave) return "detail";
  return prev ?? "detail";
}

export function windowOf({ x1, y1, x2, y2 }) {
  const dx = (x2 - x1) / 2;
  const dy = (y2 - y1) / 2;
  return { x1: x1 - dx, y1: y1 - dy, x2: x2 + dx, y2: y2 + dy };
}

export function covers(win, view) {
  return win.x1 <= view.x1 && win.y1 <= view.y1 && win.x2 >= view.x2 && win.y2 >= view.y2;
}

export function nodeRect({ x, y }, { x1, y1, x2, y2 }) {
  return { x1: x + x1, y1: y + y1, x2: x + x2, y2: y + y2 };
}

export function meets(a, b) {
  return Math.max(a.x1, b.x1) < Math.min(a.x2, b.x2) && Math.max(a.y1, b.y1) < Math.min(a.y2, b.y2);
}

export function pick(layout, base, { win, level, pinned }) {
  const frames = [], boxes = [], chips = [];
  const lite = level === "lite";
  const add = (items, kind, key, n) => {
    const keep = pinned.has(key);
    if (keep || lite || meets(nodeRect(base, n), win)) {
      items.push({ kind, key, n, lite: lite && !keep });
    }
  };
  for (const n of layout.nodes) {
    if (n.type === "frame") add(frames, "frame", `n:${n.id}`, n);
    else add(boxes, "box", `n:${n.id}`, n);
  }
  for (const g of layout.groups) add(chips, "chip", `c:${g.key}`, g);
  return frames.concat(boxes, chips);
}

export function liteBoxHtml(s, n) {
  const frame = n.type === "tframe" ? " is-frame" : "";
  return (
    `<div class="gx-box is-lite${frame}" data-id="${esc(s.id)}" data-st="${esc(s.state)}" role="button" tabindex="0" ` +
    `aria-label="${esc(`${s.id} ${s.title}`)}" style="${pos(n)}"></div>`
  );
}

export function liteFrameHtml(s, n) {
  const kind = s.kind === "initiative" ? "gx-ini" : "gx-epic";
  const id = esc(s.id);
  return (
    `<section class="gx-frame ${kind} is-lite" data-id="${id}" data-st="${esc(s.state)}" style="${pos(n)}">` +
    `<div class="gx-fh" data-id="${id}" role="button" tabindex="0" aria-label="${esc(`${s.id} ${s.title}`)}"></div>` +
    "</section>"
  );
}

export function liteChipHtml(g) {
  return (
    `<button type="button" class="gx-clean is-lite" data-clean="${esc(g.key)}" data-ids="${esc(g.ids.join(" "))}" ` +
    `style="${pos(g)}" aria-label="片付けの候補 ${g.ids.length}件（押すと一覧）"></button>`
  );
}
