import { createMotion } from "./graph/command_view.js";
import { paintCommands } from "./gantt/commands.js";
import { createOrcaWatch } from "./_shared/orca_marks.js";
import { paintAgents } from "./gantt/agents.js";
import { indexEdges, paintSelection } from "./gantt/selection.js";
import { prepare, visible, table } from "./gantt/rows.js";
import { gantt } from "../core/api.js";
import { esc } from "../core/ui.js";
import { RANGES } from "./graph/draw.js";
import { accept, available } from "./gantt/data.js";

let screen;
function mount(root, ctx) {
  const open = new Set();
  const motion = createMotion(root);
  let layout, selected, frame;
  let dirty = true, placements;
  const watch = createOrcaWatch(() => { dirty = true; paint(); });
  function paint() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = null;
      if (!token || !chart || !current()) return;
      // Keep dependency selection usable even when the optional marks component fails.
      try {
        if (dirty) {
          dirty = false;
          placements = paintAgents(root, ctx, layout, open);
        }
        paintCommands(root, ctx, layout, placements, motion);
      } catch {
        const label = root.querySelector(".gt-orca");
        if (label) label.textContent = "Orca の印・指揮を表示できません";
        root.querySelector(".gx-world")?.replaceChildren();
        motion.watch(null);
      }
      paintSelection(root, chart, layout, selected);
    });
  }
  const resize = typeof ResizeObserver === "function" ? new ResizeObserver(paint) : null;
  function select(row) {
    const n = chart.byNumber.get(Number(row.dataset.number));
    selected = selected === n ? null : n;
    row.focus({preventScroll:true});
    paint();
  }
  function keydown(event) {
    if (!chart || !current()) return;
    if (event.key === "Escape") { selected = null; paint(); }
    else if (event.target.hasAttribute("data-number") && ["Enter"," "].includes(event.key)) {
      event.preventDefault();
      select(event.target);
    }
  }
  const repository = ctx.repository;
  let range = "now", revision, token, chart, message;
  const current = () => {
    const live = ctx.current();
    return live?.route.view === "gantt" && live.repository === repository && available(live)
      && live.data.revision === revision;
  };
  function draw() {
    const focus = document.activeElement;
    const focusRange = focus && root.contains(focus) && focus.dataset?.range;
    const tabs = RANGES.map(([key, label, , hint]) =>
      `<button data-range="${key}" title="${hint}" aria-pressed="${key === range}">${label}</button>`).join("");
    const age = chart && (chart.snapshot.stale || chart.notices.some(n => n.code === "SNAPSHOT_STALE"));
    const scroll = root.querySelector(".gt-scroll");
    dirty = true;
    layout = chart && visible(chart, open);
    const tools = chart?.nodes.length ? '<button data-expand>全展開</button><button data-collapse>折り畳む</button>' : "";
    root.innerHTML = `<div class="gt-tools">${tabs}${tools}${chart ? esc(chart.snapshot.fetched_at) + (age ? " 古い観測" : "") : ""}</div>`
      + (chart ? (chart.nodes.length ? '<div class="gt-legend"><span class="gt-orca"></span><strong class="gt-history"></strong> 直接枠 ━　間接枠 ┄　前提帯 ▰　依存 →　指揮 黄</div><div class="gt-info" aria-live="polite"></div>' + table(chart, open, layout) : "対象なし")
        : message ? `<p role="alert">${esc(message)} <button data-retry>再試行</button></p>` : "読込中…");
    resize?.disconnect();
    if (chart) {
      if (selected) {
        const n = layout.owners.get(selected.number)?.n;
        selected = n?.id === selected.id ? n : null;
      }
      for (const row of root.querySelectorAll(".gt-row")) resize?.observe(row);
      paint();
    }
    if (focusRange) root.querySelector(`[data-range="${focusRange}"]`)?.focus({preventScroll:true});
    const next = root.querySelector(".gt-scroll");
    if (scroll && next) {
      next.scrollLeft = scroll.scrollLeft;
      next.scrollTop = scroll.scrollTop;
    }
  }
  async function request() {
    const task = token = {};
    if (selected) selected = { id:selected.id, number:selected.number };
    placements = null;
    motion.watch(null);
    message = chart = null;
    draw();
    try {
      const doc = await gantt(repository, range);
      if (task !== token) return;
      if (!current()) { token = null; return; }
      const accepted = accept(doc, ctx.data, range);
      prepare(accepted, open, ctx.stageWidth);
      indexEdges(accepted);
      chart = accepted;
    } catch (error) {
      if (task !== token) return;
      if (!current()) { token = null; return; }
      message = `工程表を取得できません（${error.status || ""} ${error.message}）`;
    }
    draw();
  }
  function click(event) {
    if (!current()) return;
    const button = event.target.closest("button");
    const row = event.target.closest("[data-number]");
    if (chart && row && !button && !event.target.closest("details")) select(row);
    else if (button?.hasAttribute("data-retry")) request();
    else if (button?.dataset.range && range !== button.dataset.range) {
      range = button.dataset.range;
      request();
    } else if (chart && button) {
      const b = button.dataset;
      if (b.agents) {
        const id = chart.byNumber.get(Number(b.agents)).id;
        if (!open.delete(id)) open.add(id);
        dirty = true;
        paint();
        return;
      }
      if ("expand" in b) {
        open.clear();
        for (const n of chart.nodes) if (n.id) {
          open.add(n.id);
          open.add(n.id + ":cleanup");
        }
        open.add("root:main:cleanup");
        open.add("root:loose:cleanup");
      } else if ("collapse" in b) open.clear();
      else {
        const key = b.group || chart.byNumber.get(Number(b.toggle))?.id;
        if (!key) return;
        if (!open.delete(key)) open.add(key);
      }
      draw();
      const attr = b.group ? "group" : b.toggle ? "toggle" : "expand" in b ? "expand" : "collapse";
      root.querySelector(`[data-${attr}="${b[attr]}"]`)?.focus({preventScroll:true});
    }
  }
  root.addEventListener("keydown", keydown);
  root.addEventListener("click", click);
  return {
    repository,
    update(next) {
      ctx = next;
      watch.follow(ctx.orca);
      if (!available(ctx)) {
        token = chart = placements = layout = null;
        resize?.disconnect();
        motion.watch(null);
        root.textContent = "構造を取得できません。ページを再読込してください。";
      } else if (!token || revision !== ctx.data.revision) {
        revision = ctx.data.revision;
        request();
      } else draw();
    },
    dispose() {
      watch.stop();
      motion.stop();
      token = null;
      resize?.disconnect();
      if (frame) cancelAnimationFrame(frame);
      root.removeEventListener("keydown", keydown);
      root.removeEventListener("click", click);
    },
  };
}
export default {
  id: "gantt", title: "工程表", icon: "table", styles: ["/assets/views/graph.css", "/assets/views/gantt.css"],
  render(root, ctx) {
    if (screen?.repository !== ctx.repository) {
      screen?.dispose();
      screen = mount(root, ctx);
    }
    screen.update(ctx);
  },
  dispose() { screen?.dispose(); screen = null; },
};
