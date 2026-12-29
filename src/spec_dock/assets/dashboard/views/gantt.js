// The schedule of the chosen repositories (`/gantt`): one axis of the order to start, and one foldable part per
// repository below it (gantt/chart.js). The columns are an order, not dates, and each repository counts its own; no
// line crosses repositories. Every part is read and starts open; a folded one (core/folds.js) shows one bar over all its
// Issues. This shell keeps what the parts share: the tools, the axis, the width of the labels, the reader's place while
// parts change their height, and that only one part has a selection.
import { isOpen, setOpen } from "../core/folds.js";
import { range } from "../core/range.js";
import { cardOf, watchStructures } from "../core/store.js";
import { createOrcaWatch } from "./_shared/orca_marks.js";
import { esc, icon } from "./_shared/parts.js";
import { chosenRows, repositoryContext } from "./_shared/repositories.js";
import { orcaText } from "./gantt/agents.js";
import { mountChart } from "./gantt/chart.js";
import { legend } from "./gantt/legend.js";
import { scale, spanStyle } from "./gantt/rows.js";
import { hlCounts, rangesHtml, viewMenuHtml } from "./graph/draw.js";
import { bindViewMenu } from "./graph/view_menu.js";

const element = (html) => {
  const holder = document.createElement("div");
  holder.innerHTML = html;
  return holder.firstElementChild;
};

function mount(root) {
  root.innerHTML = `<div class="gx gt-tools"><button data-expand>全展開</button><button data-collapse>折り畳む</button><span class="gt-orca"></span>
      <div class="gx-tools"></div><button data-help aria-controls="gt-help" aria-label="凡例" aria-expanded="false">?</button></div>
    <div class="gx gt-explanation"></div>
    <div class="gt-stage"><div class="gx gt-scroll"><div class="gt-all">
      <div class="gt-axis"><div class="gt-label">着手の順<button data-resize aria-label="固定列の幅を変更">↔</button></div><div class="gt-track"></div></div>
    </div></div></div>`;
  const stage = root.querySelector(".gt-stage"), scroll = root.querySelector(".gt-scroll");
  const all = root.querySelector(".gt-all"), axis = root.querySelector(".gt-axis");
  const parts = new Map(); // repository -> {section, detail, info, open: its unfolded rows, chart}
  const shaded = new Map(); // repository -> the column picked in it
  const menu = bindViewMenu(root);
  const orcaWatch = createOrcaWatch(paintOrca);
  const reader = watchStructures((key) => { if (ctx) refresh(key); });
  let ctx = null, rows = [], column = null, columns = -1, help = false, press = null, drag = null;
  let placed = null, at, hold = false; // ?at=: this repository's head stays at the top until the reader moves the table

  const charts = () => [...parts.values()].map((part) => part.chart).filter(Boolean);
  const contextOf = (row) => ({ ...repositoryContext(ctx, row.repository, (key) => reader.row(key).data), error: row.error });

  function paintOrca() {
    root.querySelector(".gt-orca").textContent = orcaText(ctx?.orca);
  }
  function paintTools() {
    const focused = document.activeElement?.closest?.(".gt-tools") && document.activeElement.dataset.range;
    root.querySelector(".gx-tools").innerHTML = rangesHtml(range.value) + viewMenuHtml({ range: range.value, open: menu.isOpen(), id: "gt-menu" });
    menu.restore();
    if (focused) root.querySelector(`[data-range="${focused}"]`)?.focus({ preventScroll: true });
  }
  // The axis is as long as the longest part. A part's own "未定" column follows its last number, in its heading.
  function paintAxis() {
    const max = Math.max(0, ...charts().map((chart) => chart.columns()));
    if (max !== columns) {
      columns = max;
      const line = scale(max);
      axis.style.setProperty("--track", line.width + "px");
      axis.querySelector(".gt-track").innerHTML = Array.from({ length: max }, (_, i) =>
        `<button class="gt-tick" data-column="${i + 1}" style="${spanStyle(line.interval(i + 1, i + 1))}">${i + 1}</button>`).join("");
    }
    paintShade();
    bringAt();
  }
  function paintShade() {
    const picked = new Set(shaded.values());
    for (const tick of axis.querySelectorAll("[data-column]")) {
      if (picked.has(Number(tick.dataset.column))) tick.setAttribute("data-shaded", "true");
      else tick.removeAttribute("data-shaded");
    }
  }
  function bringAt() {
    if (!hold) return;
    const part = parts.get(at);
    if (part?.chart?.settled()) scroll.scrollTop = part.section.offsetTop - axis.offsetHeight;
  }

  function paintHead({ repository, name, data }) {
    const head = parts.get(repository).section.querySelector(".gt-repo-head");
    const unfolded = isOpen(repository);
    const n = data?.scopes ? hlCounts(data.scopes) : cardOf(repository)?.marks;
    const fold = head.querySelector("[data-fold]");
    fold.setAttribute("aria-expanded", String(unfolded));
    fold.innerHTML = `${icon(unfolded ? "chevronDown" : "chevronRight")}<span>${esc(name)}</span>`;
    head.querySelector(".gt-nums").innerHTML = n ? `<span title="作業中"><i>作業中</i> <b data-st="doing">${n.doing}</b></span><span title="着手できる"><i>着手できる</i> <b data-st="ready">${n.ready}</b></span>` : "";
    head.querySelector("[data-only]").hidden = rows.length < 2;
  }
  function addPart(key) {
    const section = element(`<section class="gt-repo" data-repo="${esc(key)}" aria-label="${esc(key)}"><header class="gt-repo-head"><div class="gt-label">
      <button data-fold title="${esc(key)}"></button><span class="gt-nums"></span><span class="gt-issues" aria-hidden="true"></span><span class="gt-state"></span><span class="gt-orca"></span><button data-only>これだけ表示</button></div>
      <div class="gt-track"></div></header><div class="gt-part"></div></section>`);
    const part = { section, detail: element('<div class="gt-detail"></div>'), info: element('<div class="gt-info" aria-live="polite"></div>'), open: new Set(), chart: null };
    stage.append(part.detail);
    root.append(part.info);
    parts.set(key, part);
    return part;
  }
  // The reader's place: the first row (or part) below the fixed headings stays where it is while parts above it change
  // their height. At the very top the table stays at the top.
  function steady() {
    if (hold) return bringAt;
    if (!(scroll.scrollTop > 0)) return () => {};
    const line = axis.getBoundingClientRect().bottom + 26; // below the axis and the part's own heading
    const section = [...all.querySelectorAll(".gt-repo")].find((el) => el.getBoundingClientRect().bottom > line);
    if (!section) return () => {};
    const row = [...section.querySelectorAll("[data-row]")].find((el) => el.getBoundingClientRect().top >= line - 1);
    const top = section.getBoundingClientRect().top, rowTop = row?.getBoundingClientRect().top;
    const { scrollLeft } = scroll;
    return () => {
      const same = row && section.querySelector(`[data-row="${CSS.escape(row.dataset.row)}"]`);
      const moved = same ? same.getBoundingClientRect().top - rowTop : section.isConnected ? section.getBoundingClientRect().top - top : 0;
      if (moved) scroll.scrollTop += moved;
      if (scroll.scrollLeft !== scrollLeft) scroll.scrollLeft = scrollLeft;
    };
  }
  function drop(key) {
    const part = parts.get(key);
    part.chart?.dispose();
    shaded.delete(key);
    for (const el of [part.section, part.detail, part.info]) el.remove();
    parts.delete(key);
  }

  // One repository: its heading, and its rows or, folded, its one bar.
  function update(row) {
    const key = row.repository, part = parts.get(key);
    paintHead(row);
    const context = contextOf(row);
    part.chart ??= mountChart(part.section, context, { scroll, detail: part.detail, info: part.info, open: part.open }, {
      claim: () => clear(key),
      axis: paintAxis,
      steady,
      shade: (col) => {
        if (col) shaded.set(key, col);
        else shaded.delete(key);
        paintShade();
      },
    });
    part.chart.update(context, !isOpen(key));
  }
  function refresh(key) {
    rows = chosenRows(ctx, reader);
    const row = rows.find((item) => item.repository === key);
    if (row && parts.has(key)) update(row);
  }
  function render(next) {
    ctx = next;
    const keys = ctx.repositories.map((item) => item.repository);
    const target = ctx.route.params?.get("at") ?? null;
    if (target !== at) {
      at = target;
      hold = keys.includes(at);
      if (hold) setOpen(at, true);
    }
    const back = steady();
    for (const key of [...parts.keys()]) if (!keys.includes(key)) drop(key);
    const order = JSON.stringify(keys);
    if (order !== placed) {
      placed = order;
      for (const key of keys) all.append((parts.get(key) ?? addPart(key)).section);
    }
    paintTools();
    orcaWatch.follow(ctx.orca);
    paintOrca();
    rows = chosenRows(ctx, reader);
    rows.forEach(update);
    paintAxis();
    back();
    reader.follow(keys);
  }

  function clear(except) {
    column = null;
    for (const [key, part] of parts) if (key !== except) part.chart?.clear();
  }
  function toggleHelp() {
    help = !help;
    const button = root.querySelector("[data-help]");
    button.setAttribute("aria-expanded", String(help));
    root.querySelector(".gt-explanation").innerHTML = help ? legend() : "";
    button.focus({ preventScroll: true });
  }
  const labelWidth = () => axis.querySelector(".gt-label").getBoundingClientRect().width;
  function setWidth(value) {
    root.style.setProperty("--preferred", Math.max(216, Math.min(value, root.clientWidth - 96)) + "px");
    for (const chart of charts()) chart.paint();
  }

  function click(event) {
    const button = event.target.closest("button"), b = button?.dataset ?? {};
    if (event.target.closest(".gt-explanation,.gt-detail,.gt-info")) return;
    if ("help" in b) toggleHelp();
    else if ("expand" in b || "collapse" in b) {
      if ("expand" in b && rows.some((row) => !isOpen(row.repository))) {
        for (const row of rows) setOpen(row.repository, true);
        render(ctx);
      }
      for (const chart of charts()) chart.expand("expand" in b);
    }
    else if (b.range) {
      if (b.range === range.value) return;
      range.set(b.range);
      column = null;
      render(ctx);
    } else if ("fold" in b) {
      const key = button.closest("[data-repo]").dataset.repo;
      setOpen(key, !isOpen(key));
      hold = false;
      render(ctx);
      const { section } = parts.get(key); // a part folded from its middle: its heading stays in view
      if (section.offsetTop < scroll.scrollTop + axis.offsetHeight) scroll.scrollTop = section.offsetTop - axis.offsetHeight;
      button.focus({ preventScroll: true });
    } else if ("only" in b) ctx.only(button.closest("[data-repo]").dataset.repo);
    else if (b.column && button.closest(".gt-axis")) {
      const col = Number(b.column) === column ? null : Number(b.column);
      clear();
      column = col;
      for (const chart of charts()) chart.column(col);
    } else if (!button && event.target.closest(".gt-scroll") && !event.target.closest(".gt-unit,.gt-axis,.gt-exceptions,.gt-repo-head")) {
      if (event.detail && press && Math.hypot(event.clientX - press.x, event.clientY - press.y) > 6) return;
      if (event.target === scroll && (event.offsetX >= scroll.clientWidth || event.offsetY >= scroll.clientHeight)) return;
      clear();
    }
  }
  function keydown(event) {
    if (event.target.hasAttribute?.("data-resize") && ["ArrowLeft", "ArrowRight"].includes(event.key)) {
      event.preventDefault();
      return setWidth(labelWidth() + (event.key === "ArrowLeft" ? -16 : 16));
    }
    if (event.key !== "Escape") return;
    if (help) return toggleHelp();
    column = null;
    for (const chart of charts()) chart.escape();
  }
  // Replacing the focused row or button leaves the document body focused.
  function bodyKey(event) {
    hold = false;
    if (event.key === "Escape" && event.target === document.body && !event.defaultPrevented && !menu.isOpen()) keydown(event);
  }
  function pointerdown(event) {
    hold = false;
    press = { x: event.clientX, y: event.clientY };
    if (!event.target.closest("[data-resize]")) return;
    event.target.setPointerCapture(event.pointerId);
    drag = labelWidth() - event.clientX;
  }
  const letGo = () => { hold = false; };
  const handles = { click, keydown, pointerdown, pointermove: (event) => { if (drag != null) setWidth(drag + event.clientX); }, lostpointercapture: () => { drag = null; } };
  for (const [name, fn] of Object.entries(handles)) root.addEventListener(name, fn);
  scroll.addEventListener("wheel", letGo, { passive: true });
  document.addEventListener("keydown", bodyKey);
  return {
    render,
    dispose() {
      ctx = null;
      reader.stop();
      orcaWatch.stop();
      menu.dispose();
      for (const key of [...parts.keys()]) drop(key);
      for (const [name, fn] of Object.entries(handles)) root.removeEventListener(name, fn);
      document.removeEventListener("keydown", bodyKey);
    },
  };
}

let screen = null;
export default {
  id: "gantt", title: "工程表", icon: "table", styles: ["/assets/views/_shared/parts.css","/assets/views/_shared/scope_tabs.css","/assets/views/_shared/panel.css","/assets/views/graph.css", "/assets/views/gantt.css"],
  render(root, ctx) {
    screen ??= mount(root);
    screen.render(ctx);
  },
  dispose() { screen?.dispose(); screen = null; },
};
