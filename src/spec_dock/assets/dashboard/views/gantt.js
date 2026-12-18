import { createMotion } from "./graph/command_view.js";
import { paintCommands } from "./gantt/commands.js";
import { createOrcaWatch } from "./_shared/orca_marks.js";
import { paintAgents, panelContext } from "./gantt/agents.js";
import { indexEdges, paintSelection, traceRoute } from "./gantt/selection.js";
import { prepare, visible, table, sizeFrames } from "./gantt/rows.js";
import { createScopePanel } from "./_shared/panel.js";
import { gantt, scope } from "../core/api.js";
import { esc } from "../core/ui.js";
import { bindViewMenu } from "./graph/view_menu.js";
import { edgePaths } from "./graph/router.js";
import { stateIcon, STATES } from "../core/ui.js";
import { HL, rangesHtml, viewMenuHtml } from "./graph/draw.js";
import { accept, available } from "./gantt/data.js";

function legend() {
  const states = ["ready","doing","blocked","unknown","done"].map(st =>
    `<span data-st="${st}">${stateIcon(st,false)} ${STATES[st].label}</span>`);
  const marks = Object.entries({working:"作業中・監視中",blocked:"許可待ち",waiting:"入力待ち",done:"完了",sleeping:"スリープ",unknown:"不明"})
    .map(([mark,label])=>`<span><i class="gt-dot" data-mark="${mark}"></i>${label}</span>`);
  const lines = [1,2].flatMap(level => [false,true].map(done =>
    `<span><svg class="gx-edges gt-sample" width="52" height="14"><g class="e is-p${level} ${done ? "is-done" : "is-wait"}">${edgePaths([{x:1,y:7},{x:50,y:7}])}</g></svg>
    ${level===1 ? "直接" : "間接"}・${done ? "終了" : "待ち"}</span>`));
  return `<div class="gt-help" id="gt-help" role="region" aria-label="工程表の凡例" tabindex="0">
    ${states.join(" ")}　マージ待ち（${HL[3][2]}・${HL[4][2]}）
    <p>枠線は親自身の状態色。上辺が太い枠は Initiative、細い枠は Epic。完了した親の中は薄く表示。帯は表示範囲の列ごと、左の円は全範囲の配下 Issue の内訳。上から（円は12時から時計回りに）終了・作業中・着手可・待ち・不明。数字は終了数（取りやめを含む）／総数。破線は対象なし。「閉じ待ち」は配下が全件終了し、親はまだ開いている状態。← は未終了の先行数、→ は全後続の直接依存数、人は止めているタスク数。</p>
    <p>数字は着手の順を示す表示列。親の完了だけの計算段は詰め、親の帯は配下の最初から最終列まで。帯を押すとその列、キー操作では末列を選択します。元の計算段は行情報に表示。未定は順序不明、! は診断。網掛けは行・列の照合、光の輪は選択、◎は大もと。前提は実線枠が直接、破線枠が間接。前提の細線は最初の確定前提から本人まで。</p>
    ${lines.join(" ")}<p>矢印は先行から後続へ。集約した相手や順序未定の端は代理バーで表示。灰色は依存、黄色の点線は選択した Scope に直属するエージェントと親・子の指揮関係。</p><p>1点が1体。左の印・残数から一覧を開けます。? は配置不明。 ${marks.join(" ")}</p></div>`;
}

let screen;
function mount(root, ctx) {
  const menu = bindViewMenu(root);
  let help = false;
  const open = new Set();
  let roster, narrow;
  const motion = createMotion(root);
  let layout, selected, frame, pick;
  let dirty = true, placements;
  const watch = createOrcaWatch(() => { dirty = true; paint(); });
  function paint() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = null;
      if (!token || !chart || !current()) return;
      // Keep dependency selection usable even when the optional marks component fails.
      try {
        const small = root.clientWidth < 600;
        if (dirty || small!==narrow) {
          narrow = small;
          dirty = false;
          placements = paintAgents(root, ctx, layout, narrow);
          paintRoster();
        }
        paintCommands(root, ctx, layout, placements, motion, selected?.id);
      } catch {
        const label = root.querySelector(".gt-orca");
        if (label) label.textContent = "Orca の印・指揮を表示できません";
        dirty = true;
        placements = null;
        const host = root.querySelector(".gt-world .gx-world");
        if (host) {
          host.replaceChildren();
          host.lastLayers = null;
        }
        motion.watch(null);
      }
      sizeFrames(root,layout);
      paintSelection(root, chart, layout, selected, detail);
      shade();
    });
  }
  const resize = typeof ResizeObserver === "function" ? new ResizeObserver(paint) : null;
  function choose(next, target) {
    if (next?.col === chart.axis.max) next.col = "unknown";
    pick = next?.type === "column" && pick?.type === "column" && pick.col === next.col ? null : next;
    selected = pick?.type === "row" ? chart.byNumber.get(pick.number) : null;
    resetDetail();
    if (selected) loadDetail();
    if (next?.type === "cell") target = root.querySelector(`[data-row="${next.key}"] .gt-name`);
    target?.focus({preventScroll:true});
    paint();
  }
  function select(row,target=row,clientX) {
    const key = row.dataset.row, number = Number(row.dataset.number);
    if (selected?.id === key) {
      target.focus({preventScroll:true});
      return openDetail();
    }
    const n = chart.byNumber.get(number);
    let col = target.closest(".gt-box") ? n.col : undefined;
    let stage;
    if (target.closest(".gt-band") && Number.isFinite(clientX)) {
      const hit = chart.axis.column(clientX-row.querySelector(".gt-track").getBoundingClientRect().left);
      if (hit>=n.first && hit<=n.col) {
        col = hit;
        stage = hit===chart.axis.max ? "unknown" : [...chart.columns.keys()][hit-1];
      }
    }
    choose({type:"row",key,number,col,stage},target);
  }
  function shade() {
    const body = root.querySelector(".gt-body");
    if (!body) return;
    for (const el of root.querySelectorAll("[data-shaded]")) el.removeAttribute("data-shaded");
    const row = pick?.key && body.querySelector(`[data-row="${pick.key}"]`);
    const col = pick?.col === "unknown" ? chart.axis.max : pick?.col;
    const tick = col && root.querySelector(`[data-column="${col}"]`);
    const top = row && row.getBoundingClientRect().top-body.getBoundingClientRect().top;
    row?.querySelector(".gt-label").setAttribute("data-shaded","true");
    tick?.setAttribute("data-shaded","true");
    const span = tick && chart.axis.interval(col,col);
    body.querySelector(".gt-shades").innerHTML =
      (row ? `<div class="gt-row-shade" data-row-key="${esc(pick.key)}" style="top:${top}px"></div>` : "") +
      (tick ? `<div class="gt-col-shade" data-col-key="${col}" style="margin-left:${span.left}px;width:${span.width}px"></div>` : "");
  }
  function toggleHelp() {
    help = !help;
    const button = root.querySelector("[data-help]");
    button.setAttribute("aria-expanded",String(help));
    root.querySelector(".gt-explanation").innerHTML = help ? legend() : "";
    button.focus({preventScroll:true});
  }
  function setWidth(value) {
    root.style.setProperty("--preferred",Math.max(216,Math.min(value,root.clientWidth-96))+"px");
    paint();
  }
  let drag, press, moved;
  function trackPress(event) {
    if (press && Math.hypot(event.clientX-press.x,event.clientY-press.y)>6) moved = true;
  }
  function startDrag(event) {
    moved = event.isPrimary === false;
    press = {x:event.clientX,y:event.clientY};
    if (!event.target.closest("[data-resize]")) return;
    event.target.setPointerCapture(event.pointerId);
    drag = root.querySelector(".gt-label").getBoundingClientRect().width-event.clientX;
  }
  function move(event) { if (drag != null) setWidth(drag+event.clientX); }
  function endDrag() { drag = null; }
  // Replacing the focused row or retry button leaves the document body focused.
  function bodyEscape(event) {
    if (event.key === "Escape" && event.target === document.body && !event.defaultPrevented && !menu.isOpen()) keydown(event);
  }
  function keydown(event) {
    if (event.target.hasAttribute("data-resize") && ["ArrowLeft","ArrowRight"].includes(event.key)) {
      event.preventDefault();
      return setWidth(root.querySelector(".gt-label").getBoundingClientRect().width+(event.key==="ArrowLeft"?-16:16));
    }
    if (event.key === "Escape" && help) return toggleHelp();
    if (!chart || !current()) return;
    if (event.key === "Escape") return roster || detailOpen ? closeDetail() : choose(null);
    else if (event.target.closest("[data-number]") && !event.target.closest("button") && ["Enter"," "].includes(event.key)) {
      event.preventDefault();
      if (!event.repeat && !event.target.closest(".gt-hidden,.gt-detail")) select(event.target.closest("[data-number]"),event.target);
    }
  }
  const repository = ctx.repository;
  let range = "now", revision, token, chart, message;
  const current = () => {
    const live = ctx.current();
    return live?.route.view === "gantt" && live.repository === repository && available(live)
      && live.data.revision === revision;
  };
  let panel, detail, reading, detailOpen = false, failed = false;
  function resetDetail(keepOpen = false) {
    roster = null;
    detailOpen = keepOpen;
    failed = false;
    reading = detail = null;
    panel?.destroy();
    panel = null;
    root.querySelector(".gt-detail")?.replaceChildren();
  }
  function paintRoster(focus = false) {
    const holder = root.querySelector(".gt-detail");
    if (!holder) return;
    const key = roster?.key ?? (detailOpen && selected?.id);
    let list = holder.querySelector(".gt-roster");
    if (!key) { list?.remove(); return; }
    const entries = [...(placements?.members.values() ?? [])].filter(m=>m.key===key);
    if (!list) {
      list = document.createElement("section");
      list.classList.add("gt-roster");
      holder.append(list);
    }
    const hadFocus = list.contains(document.activeElement);
    const previous = hadFocus ? document.activeElement.dataset.member : roster?.id;
    list.innerHTML = (roster ? '<button data-close-roster>閉じる</button>' : "") +
      (entries.length ? entries.map(({agent,scope,view,outside})=>
        `<div tabindex="-1" class="gt-person" data-member="${esc(agent.id)}"><span class="gt-logo"></span>
        #${scope.number}${outside ? "（範囲外）" : ""} ${esc(agent.name?.trim?.() || `名前不明 · ${agent.agentType || "種類不明"} · ${agent.id}`)}
        ${esc(view?.label || agent.mark || "不明")} · 経過 ${esc(view?.elapsed || "不明")}</div>`).join("")
        : placements && !placements.unknown.has(key) ? "配置0体" : "配置不明");
    const people = [...list.querySelectorAll(".gt-person")];
    people.forEach((el,i)=>{
      const {view,agent} = entries[i];
      if (!view) return;
      try { ctx.orca.marks().renderAgentMarks(el.querySelector(".gt-logo"),{agents:[agent]},{max:1,size:"sm"}); }
      catch { root.querySelector(".gt-orca").textContent = "一部の印を表示できません"; }
    });
    if (focus || hadFocus) (people.find(el=>el.dataset.member===previous) ??
      list.querySelector("button"))?.focus({preventScroll:!focus});
  }
  function closeDetail() {
    if (roster) {
      const {key,id} = roster;
      roster = null;
      paintRoster();
      const row = root.querySelector(`[data-row="${key}"]`);
      ([...(row?.querySelectorAll(".gt-marks button") ?? [])].find(b=>b.dataset.person===id)
        ?? row?.querySelector("[data-more],.gt-name,[data-group]"))?.focus({preventScroll:true});
      return;
    }
    const restore = document.activeElement === document.body || root.querySelector(".gt-detail")?.contains(document.activeElement);
    detailOpen = false;
    panel?.hide();
    paintRoster();
    if (restore) root.querySelector(`[data-row="${selected.id}"] ${pick.col ? ".gt-box" : ".gt-name"}`)?.focus({preventScroll:true});
  }
  function openDetail() {
    if (roster) closeDetail();
    if (detailOpen) return;
    detailOpen = true;
    showDetail();
  }
  function showDetail() {
    if (!detailOpen) return;
    const state = failed ? "failed" : detail ? "ok" : "loading";
    const holder = root.querySelector(".gt-detail");
    if (!panel) {
      holder.innerHTML = '<aside></aside>';
      panel = createScopePanel(holder.querySelector("aside"),{
        onClose:closeDetail,
        onSelect:id=>{
          const row = root.querySelector(`[data-row="${id}"]`);
          if (row?.dataset.number) {
            select(row);
            openDetail();
            row.scrollIntoView?.({block:"nearest"});
          } else if (chart.byId.has(id)) ctx.navigate(chart.byId.get(id).path);
        },
        extraActions:()=>failed ? '<button data-detail-retry>再試行</button>' : "",
      });
    }
    paintRoster();
    panel.show({ctx:panelContext(ctx,layout),scope:chart.byId.get(selected.id),doc:detail,docState:state,byId:chart.byId});
  }
  async function loadDetail() {
    const task = reading = {}, requestToken = token, id = selected.id;
    const live = ()=>{
      if (reading!==task || token!==requestToken || selected?.id!==id) return false;
      if (current()) return true;
      reading = null; // Navigation can be cancelled before this mount is disposed.
      return false;
    };
    showDetail();
    try {
      const doc = await scope(repository,id,ctx.baseline);
      if (!live()) return;
      const ids = list=>Array.isArray(list) && list.every(v=>typeof v==="string");
      if (doc?.schema!==ctx.data.schema || doc.repository!==repository || doc.revision!==revision ||
        doc.scope?.id!==id || doc.scope.number!==selected.number || !ids(doc.root_waits?.scope_ids) ||
        ![doc.upstream,doc.downstream,doc.downstream_all].every(v=>ids(v?.direct)&&ids(v?.indirect))) throw Error("invalid detail");
      detail = doc;
      showDetail();
    } catch {
      if (!live()) return;
      detail = null;
      failed = true;
      showDetail();
    }
    paint();
  }
  function draw() {
    roster = null;
    panel?.destroy();
    panel = null;
    const focus = document.activeElement;
    const focusRange = focus && root.contains(focus) && focus.dataset?.range;
    const tabs = rangesHtml(range) + viewMenuHtml({range,open:menu.isOpen(),id:"gt-menu"});
    const age = chart && (chart.snapshot.stale || chart.notices.some(n => n.code === "SNAPSHOT_STALE"));
    const scroll = root.querySelector(".gt-scroll");
    const left = scroll?.scrollLeft, top = scroll?.scrollTop;
    dirty = true;
    layout = chart && visible(chart, open);
    const tools = chart?.nodes.length ? '<button data-expand>全展開</button><button data-collapse>折り畳む</button>' : "";
    root.innerHTML = `<div class="gx gt-tools">${tools}<span class="gt-orca"></span><strong class="gt-history"></strong>${chart ? esc(chart.snapshot.fetched_at) + (age ? " 古い観測" : "") : ""}<div class="gx-tools">${tabs}</div>
      <button data-help aria-controls="gt-help" aria-label="凡例" aria-expanded="${help}">?</button></div>
      <div class="gx gt-explanation">${help ? legend() : ""}</div>`
      + (chart ? (chart.nodes.length ? '<div class="gt-stage">' + table(chart, open, layout) + '<div class="gt-detail"></div></div><div class="gt-info" aria-live="polite"></div>'  : "対象なし")
        : message ? `<p role="alert">${esc(message)} <button data-retry>再試行</button></p>` : "読込中…");
    menu.restore();
    resize?.disconnect();
    if (chart) {
      if (pick && (!chart.nodes.length || (pick.key && !layout.rows.some(r=>r.key===pick.key)) || (pick.type !== "row" && typeof pick.col === "number" && pick.col > chart.max))) pick = null;
      if (selected) {
        const n = layout.owners.get(selected.number)?.n;
        selected = n?.id === selected.id ? n : null;
        if (!selected) pick = null;
        else if (pick?.col) {
          const hit = pick.stage==="unknown" ? chart.axis.max : chart.columns.get(pick.stage);
          if (!(hit>=n.first && hit<=n.col)) pick.stage = undefined;
          const col = pick.stage===undefined ? n.col : hit;
          pick.col = col===chart.axis.max ? "unknown" : col;
        }
      }
      if (!selected) resetDetail();
      else if (reading) showDetail();
      else loadDetail();
      resize?.observe(root);
      for (const row of root.querySelectorAll(".gt-unit")) resize?.observe(row);
      paint();
    }
    if (focusRange) root.querySelector(`[data-range="${focusRange}"]`)?.focus({preventScroll:true});
    const next = root.querySelector(".gt-scroll");
    next?.addEventListener("scroll",()=>{ if (selected) paint(); },{passive:true});
    if (scroll && next) {
      next.scrollLeft = left;
      next.scrollTop = top;
    }
  }
  async function request() {
    resetDetail(!!selected && detailOpen);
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
    if (event.detail && moved && event.target.closest(".gt-scroll")) return;
    if (event.target.closest(".gt-hidden")) return;
    if (event.target.closest("[data-close-roster]")) return closeDetail();
    const agentButton = event.target.closest(".gt-marks button");
    if (agentButton) {
      const key = agentButton.closest("[data-row]").dataset.row, id = agentButton.dataset.person;
      if (dirty || !placements || (id && placements.members.get(id)?.key!==key)) return;
      if (detailOpen) closeDetail();
      roster = {key,id};
      return paintRoster(true);
    }
    const button = event.target.closest("button");
    if (button?.hasAttribute("data-bundle")) return traceRoute(root,button,true);
    if (button?.hasAttribute("data-help")) return toggleHelp();
    if (button?.hasAttribute("data-detail-retry") && selected) { resetDetail(true); return loadDetail(); }
    if (event.target.closest(".gt-detail")) return;
    if (button?.hasAttribute("data-locate") && selected) {
      root.querySelector(`[data-row="${selected.id}"] .gt-end`)?.scrollIntoView?.({block:"center",inline:"center"});
      return;
    }
    const row = event.target.closest("[data-number]");
    const track = event.target.closest(".gt-track"), key = track?.closest("[data-row]")?.dataset.row;
    if (chart && button?.dataset.column) choose({type:"column",col:Number(button.dataset.column)},button);
    else if (chart && !button && track && key && !event.target.closest(".gt-box")) {
      const col = chart.axis.column(event.clientX-track.getBoundingClientRect().left);
      if (col>0 && (row || key.startsWith("outside-"))) choose({type:"cell",key,col});
    }
    else if (chart && row && !button) select(row,event.target.closest(".gt-name,.gt-box") || row,event.detail ? event.clientX : undefined);
    else if (chart && !button && event.target.closest(".gt-stage") && !event.target.closest(".gt-unit,.gt-axis,.gt-exceptions")) {
      const scroll = root.querySelector(".gt-scroll");
      if (event.target === scroll && (event.offsetX >= scroll.clientWidth || event.offsetY >= scroll.clientHeight)) return;
      choose(null);
    }
    else if (button?.hasAttribute("data-retry")) request();
    else if (button?.dataset.range && range !== button.dataset.range) {
      pick = selected = null;
      range = button.dataset.range;
      request();
    } else if (chart && button) {
      const b = button.dataset;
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
  function trace(event) {
    const button = event.target.closest("[data-bundle]");
    if (!button) return;
    const focus = document.activeElement?.closest?.("[data-bundle]");
    // Scrolling the list to a focused button can fire pointerover without mouse movement.
    if (event.type==="pointerover" && focus) return;
    if (event.type==="pointermove" && root.querySelector(".gt-link.gt-traced")?.dataset.route===button.dataset.bundle) return;
    if (event.type==="pointerout") return traceRoute(root,focus);
    if (event.type==="focusout") return traceRoute(root,root.querySelector("[data-bundle]:hover"));
    traceRoute(root,button);
  }
  const handles = {focusin:trace,focusout:trace,pointerover:trace,pointerout:trace,pointerdown:startDrag,
    pointermove:event=>{ trackPress(event); move(event); trace(event); },
    pointerup:event=>{ trackPress(event); press=null; },
    pointercancel:()=>{ moved=true; press=null; },lostpointercapture:endDrag};
  for (const [name,fn] of Object.entries(handles)) root.addEventListener(name,fn);
  document.addEventListener("keydown", bodyEscape);
  root.addEventListener("keydown", keydown);
  root.addEventListener("click", click);
  return {
    repository,
    update(next) {
      ctx = next;
      watch.follow(ctx.orca);
      if (!available(ctx)) {
        pick = selected = null;
        resetDetail();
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
      resetDetail();
      menu.dispose();
      watch.stop();
      motion.stop();
      token = null;
      resize?.disconnect();
      if (frame) cancelAnimationFrame(frame);
      document.removeEventListener("keydown", bodyEscape);
      root.removeEventListener("keydown", keydown);
      root.removeEventListener("click", click);
    },
  };
}
export default {
  id: "gantt", title: "工程表", icon: "table", styles: ["/assets/views/_shared/parts.css","/assets/views/_shared/scope_tabs.css","/assets/views/_shared/panel.css","/assets/views/graph.css", "/assets/views/gantt.css"],
  render(root, ctx) {
    if (screen?.repository !== ctx.repository) {
      screen?.dispose();
      screen = mount(root, ctx);
    }
    screen.update(ctx);
  },
  dispose() { screen?.dispose(); screen = null; },
};
