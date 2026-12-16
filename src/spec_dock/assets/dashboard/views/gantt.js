import { createMotion } from "./graph/command_view.js";
import { paintCommands } from "./gantt/commands.js";
import { createOrcaWatch } from "./_shared/orca_marks.js";
import { paintAgents } from "./gantt/agents.js";
import { indexEdges, paintSelection } from "./gantt/selection.js";
import { prepare, visible, table, sizeFrames } from "./gantt/rows.js";
import { gantt } from "../core/api.js";
import { esc } from "../core/ui.js";
import { bindViewMenu } from "./graph/view_menu.js";
import { edgePaths } from "./graph/router.js";
import { stateIcon, STATES } from "../core/ui.js";
import { HL, rangesHtml, viewMenuHtml } from "./graph/draw.js";
import { accept, available } from "./gantt/data.js";

function legend() {
  const states = ["ready","doing","blocked","unknown","done"].map(st =>
    `<span data-st="${st}">${stateIcon(st,false)} ${STATES[st].label}</span>`);
  const lines = [1,2].flatMap(level => [false,true].map(done =>
    `<span><svg class="gx-edges gt-sample" width="52" height="14"><g class="e is-p${level} ${done ? "is-done" : "is-wait"}">${edgePaths([{x:1,y:7},{x:50,y:7}])}</g></svg>
    ${level===1 ? "直接" : "間接"}・${done ? "終了" : "待ち"}</span>`));
  return `<div class="gt-help" id="gt-help" role="region" aria-label="工程表の凡例" tabindex="0">
    ${states.join(" ")}　マージ待ち（${HL[3][2]}・${HL[4][2]}）
    <p>青い枠は Initiative、細枠は Epic。色の割合は配下の内訳。完了数／直下の総数、← 入・→ 出は直接の依存数、人は止めているタスク数。</p>
    <p>数字は着手の順。未定は順序不明、! は診断。網掛けは行・列の照合、光の輪は選択、◎は大もと。前提は実線枠が直接、破線枠が間接。帯は最初の確定前提から本人まで。</p>
    ${lines.join(" ")}<p>矢印は先行から後続へ。集約した相手や順序未定の端は代理バーで表示。● 稼働、○ 待機、? 配置不明。黄色は親から子への指揮。</p></div>`;
}

let screen;
function mount(root, ctx) {
  const menu = bindViewMenu(root);
  let help = false;
  const open = new Set(), agents = new Set();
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
          placements = paintAgents(root, ctx, layout, agents);
        }
        paintCommands(root, ctx, layout, placements, motion);
      } catch {
        const label = root.querySelector(".gt-orca");
        if (label) label.textContent = "Orca の印・指揮を表示できません";
        root.querySelector(".gx-world")?.replaceChildren();
        motion.watch(null);
      }
      sizeFrames(root,layout);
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
  function toggleHelp() {
    help = !help;
    const button = root.querySelector("[data-help]");
    button.setAttribute("aria-expanded",String(help));
    root.querySelector(".gt-explanation").innerHTML = help ? legend() : "";
    button.focus({preventScroll:true});
  }
  function setWidth(value) {
    root.style.setProperty("--preferred",Math.max(146,Math.min(value,root.clientWidth-96))+"px");
    paint();
  }
  let drag;
  function startDrag(event) {
    if (!event.target.closest("[data-resize]")) return;
    event.target.setPointerCapture(event.pointerId);
    drag = root.querySelector(".gt-label").getBoundingClientRect().width-event.clientX;
  }
  function move(event) { if (drag != null) setWidth(drag+event.clientX); }
  function endDrag() { drag = null; }
  function keydown(event) {
    if (event.target.hasAttribute("data-resize") && ["ArrowLeft","ArrowRight"].includes(event.key)) {
      event.preventDefault();
      return setWidth(root.querySelector(".gt-label").getBoundingClientRect().width+(event.key==="ArrowLeft"?-16:16));
    }
    if (event.key === "Escape" && help) return toggleHelp();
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
    const tabs = rangesHtml(range) + viewMenuHtml({range,open:menu.isOpen(),id:"gt-menu"});
    const age = chart && (chart.snapshot.stale || chart.notices.some(n => n.code === "SNAPSHOT_STALE"));
    const scroll = root.querySelector(".gt-scroll");
    dirty = true;
    layout = chart && visible(chart, open);
    const tools = chart?.nodes.length ? '<button data-expand>全展開</button><button data-collapse>折り畳む</button>' : "";
    root.innerHTML = `<div class="gx gt-tools">${tools}<span class="gt-orca"></span><strong class="gt-history"></strong>${chart ? esc(chart.snapshot.fetched_at) + (age ? " 古い観測" : "") : ""}<div class="gx-tools">${tabs}</div>
      <button data-help aria-controls="gt-help" aria-label="凡例" aria-expanded="${help}">?</button></div>
      <div class="gx gt-explanation">${help ? legend() : ""}</div>`
      + (chart ? (chart.nodes.length ? '<div class="gt-info" aria-live="polite"></div>' + table(chart, open, layout) : "対象なし")
        : message ? `<p role="alert">${esc(message)} <button data-retry>再試行</button></p>` : "読込中…");
    menu.restore();
    resize?.disconnect();
    if (chart) {
      if (selected) {
        const n = layout.owners.get(selected.number)?.n;
        selected = n?.id === selected.id ? n : null;
      }
      for (const row of root.querySelectorAll(".gt-unit")) resize?.observe(row);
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
    if (button?.hasAttribute("data-help")) return toggleHelp();
    const row = event.target.closest("[data-number]");
    if (chart && row && !button && !event.target.closest("details")) select(row);
    else if (button?.hasAttribute("data-retry")) request();
    else if (button?.dataset.range && range !== button.dataset.range) {
      range = button.dataset.range;
      request();
    } else if (chart && button) {
      const b = button.dataset;
      if (b.agents) {
        if (!agents.delete(b.owner)) agents.add(b.owner);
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
  const handles = {pointerdown:startDrag,pointermove:move,lostpointercapture:endDrag};
  for (const [name,fn] of Object.entries(handles)) root.addEventListener(name,fn);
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
      for (const [name,fn] of Object.entries(handles)) root.removeEventListener(name,fn);
      menu.dispose();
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
