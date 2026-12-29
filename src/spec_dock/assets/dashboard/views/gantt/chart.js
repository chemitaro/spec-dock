import { createMotion } from "../graph/command_view.js";
import { paintCommands } from "./commands.js";
import { createOrcaWatch } from "../_shared/orca_marks.js";
import { paintAgents, panelContext } from "./agents.js";
import { agentName } from "../_shared/agents_logic.js";
import { agentNameHtml } from "../_shared/parts.js";
import { indexEdges, paintSelection, traceRoute } from "./selection.js";
import { prepare, spanStyle, visible, table, issueTotal, sizeFrames } from "./rows.js";
import { createScopePanel } from "../_shared/panel.js";
import { overviewWarnings } from "../_shared/logic.js";
import { scope } from "../../core/api.js";
import { range as shared } from "../../core/range.js";
import { dropGantt, readGantt } from "../../core/store.js";
import { esc } from "../../core/ui.js";
import { accept, available } from "./data.js";

// One repository's part of the schedule: its rows, lines, agents and selection in its own section of the shared table.
// `slots` are the places outside the section: {scroll (shared), detail, info (its own)}, and `open`, its unfolded rows. hooks: claim() before a selection here (the
// other parts give theirs up), axis() after the columns changed, shade(column) after the picked column changed, steady()
// before a drawing changes the part's height (it returns what puts the reader's place back). A folded part is read as an
// open one and shows one bar in its heading.
export function mountChart(root, ctx, slots, hooks) {
  const part = root.querySelector(".gt-part"), head = root.querySelector(".gt-repo-head");
  const { open } = slots;
  let roster, narrow;
  const motion = createMotion(root);
  let layout, selected, frame, pick;
  let dirty = true, placements;
  const watch = createOrcaWatch(() => { dirty = true; paint(); });
  function paint() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = null;
      if (!token || !chart || folded || !current()) return;
      const back = dirty ? hooks.steady() : null;
      // Keep dependency selection usable even when the optional marks component fails.
      try {
        const small = slots.scroll.clientWidth < 600;
        if (dirty || small!==narrow) {
          narrow = small;
          dirty = false;
          placements = paintAgents(root, ctx, layout, narrow);
          paintRoster();
        }
        paintCommands(root, ctx, layout, placements, motion, selected?.id, { head, scroll:slots.scroll, open:places });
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
      back?.();
      sizeFrames(root,layout);
      paintSelection(root, chart, layout, selected, detail, slots.info);
      shade();
    });
  }
  const resize = typeof ResizeObserver === "function" ? new ResizeObserver(paint) : null;
  function choose(next, target) {
    if (next) hooks.claim();
    if (next && next.col === chart.axis.max) next.col = "unknown";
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
    const tick = col && root.querySelector(`[data-column="${col}"]`); // "未定" only: the numbers are in the shared axis
    const top = row && row.getBoundingClientRect().top-body.getBoundingClientRect().top;
    row?.querySelector(".gt-label").setAttribute("data-shaded","true");
    tick?.setAttribute("data-shaded","true");
    const span = col && col <= chart.axis.max && chart.axis.interval(col,col);
    hooks.shade(col <= chart.max ? col : null);
    body.querySelector(".gt-shades").innerHTML =
      (row ? `<div class="gt-row-shade" data-row-key="${esc(pick.key)}" style="top:${top}px"></div>` : "") +
      (span ? `<div class="gt-col-shade" data-col-key="${col}" style="margin-left:${span.left}px;width:${span.width}px"></div>` : "");
  }
  let press, moved;
  function trackPress(event) {
    if (press && Math.hypot(event.clientX-press.x,event.clientY-press.y)>6) moved = true;
  }
  function startDrag(event) {
    moved = event.isPrimary === false;
    press = {x:event.clientX,y:event.clientY};
  }
  function escape() {
    if (!chart || !current()) return;
    if (roster || detailOpen) closeDetail();
    else if (pick) choose(null);
  }
  function keydown(event) {
    if (!chart || !current()) return;
    if (event.target.closest("[data-number]") && !event.target.closest("button") && ["Enter"," "].includes(event.key)) {
      event.preventDefault();
      if (!event.repeat && !event.target.closest(".gt-hidden,.gt-detail")) select(event.target.closest("[data-number]"),event.target);
    }
  }
  const repository = ctx.repository;
  let range, revision, token, chart, message, places = false, folded = false;
  let reads = new AbortController();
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
    slots.detail.replaceChildren();
  }
  function paintRoster(focus = false) {
    const holder = slots.detail;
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
        #${scope.number}${outside ? "（範囲外）" : ""} ${agent.name?.trim?.() ? agentNameHtml(agentName(agent)) : esc(`名前不明 · ${agent.agentType || "種類不明"} · ${agent.id}`)}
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
    const restore = document.activeElement === document.body || slots.detail.contains(document.activeElement);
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
    const holder = slots.detail;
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
    const age = chart && (chart.snapshot.stale || chart.notices.some(n => n.code === "SNAPSHOT_STALE"));
    const state = head.querySelector(".gt-state");
    state.textContent = ctx.error ? "更新できません（前回の表示）" : age ? "古い観測" : "";
    state.title = ctx.error || chart?.snapshot.fetched_at || "";
    dirty = true;
    if (folded) return drawTotal();
    head.querySelector(".gt-issues").textContent = "";
    const back = hooks.steady();
    layout = chart && visible(chart, open);
    // A part read again keeps its height, so the reader's place in the shared table stays.
    part.style.minHeight = chart || message ? "" : part.clientHeight + "px";
    part.innerHTML = chart ? table(chart, open, layout, places)
      : message ? `<p class="gt-none" role="alert">${esc(message)} <button data-retry>再試行</button></p>`
        : '<p class="gt-none" aria-busy="true">読込中…</p>';
    head.querySelector(".gt-track").innerHTML = chart?.nodes.length
      ? `<button class="gt-tick" data-column="${chart.max+1}" style="${spanStyle(chart.axis.interval(chart.max+1,chart.max+1))}">未定</button>` : "";
    hooks.axis();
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
      resize?.observe(slots.scroll);
      for (const row of root.querySelectorAll(".gt-unit")) resize?.observe(row);
      paint();
    }
    back();
  }
  // Folded: the heading's own line says loading, failed, nothing in this range, or the span of every Issue.
  function drawTotal() {
    const back = hooks.steady();
    pick = selected = layout = placements = null;
    resetDetail();
    slots.info.replaceChildren();
    motion.watch(null);
    resize?.disconnect();
    part.style.minHeight = "";
    part.replaceChildren();
    head.querySelector(".gt-orca").textContent = "";
    const total = chart && issueTotal(chart);
    head.querySelector(".gt-issues").textContent = total?.count ?? "";
    head.querySelector(".gt-track").innerHTML = total ? total.html
      : message ? `<span class="gt-total-note" role="alert" title="${esc(message)}">${esc(message)} ${available(ctx) ? "<button data-retry>再試行</button>" : ""}</span>`
        : '<span class="gt-total-note" aria-busy="true">読込中…</span>';
    hooks.shade(null);
    hooks.axis();
    back();
  }
  async function request() {
    resetDetail(!!selected && detailOpen);
    const task = token = {};
    reads.abort();
    reads = new AbortController();
    range = shared.value;
    if (selected) selected = { id:selected.id, number:selected.number };
    placements = null;
    motion.watch(null);
    message = chart = null;
    draw();
    try {
      const doc = await readGantt(repository, range, revision, reads.signal);
      if (task !== token) return;
      if (!current()) { token = null; return; }
      const accepted = accept(doc, ctx.data, range);
      prepare(accepted, open, ctx.stageWidth);
      indexEdges(accepted);
      chart = accepted;
    } catch (error) {
      if (task !== token) return;
      dropGantt(repository, range);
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
    if (event.target.closest("[data-places]")) {
      places = !places;
      draw();
      return root.querySelector("[data-places]").focus({preventScroll:true});
    }
    const agentButton = event.target.closest(".gt-marks button");
    if (agentButton) {
      const key = agentButton.closest("[data-row]").dataset.row, id = agentButton.dataset.person;
      if (dirty || !placements || (id && placements.members.get(id)?.key!==key)) return;
      if (detailOpen) closeDetail();
      hooks.claim();
      roster = {key,id};
      return paintRoster(true);
    }
    const button = event.target.closest("button");
    if (button?.hasAttribute("data-bundle")) return traceRoute(root,button,true);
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
    else if (button?.hasAttribute("data-retry")) request();
    else if (chart && button) {
      const b = button.dataset;
      const key = b.group || chart.byNumber.get(Number(b.toggle))?.id;
      if (!key) return;
      if (!open.delete(key)) open.add(key);
      draw();
      const attr = b.group ? "group" : "toggle";
      root.querySelector(`[data-${attr}="${b[attr]}"]`)?.focus({preventScroll:true});
    }
  }
  function expand(all) {
    if (!chart) return;
    open.clear();
    if (all) {
      for (const n of chart.nodes) if (n.id) open.add(n.id).add(n.id + ":cleanup");
      open.add("root:main:cleanup").add("root:loose:cleanup");
    }
    draw();
  }
  function trace(event) {
    const button = event.target.closest("[data-bundle]");
    if (!button) return;
    const focus = document.activeElement?.closest?.("[data-bundle]");
    // Scrolling the list to a focused button can fire pointerover without mouse movement.
    if (event.type==="pointerover" && focus) return;
    if (event.type==="pointermove" && root.querySelector(".gt-link.gt-traced")?.dataset.route===button.dataset.bundle) return;
    if (event.type==="pointerout") return traceRoute(root,focus);
    if (event.type==="focusout") return traceRoute(root,slots.info.querySelector("[data-bundle]:hover"));
    traceRoute(root,button);
  }
  const handles = {focusin:trace,focusout:trace,pointerover:trace,pointerout:trace,pointerdown:startDrag,
    pointermove:event=>{ trackPress(event); trace(event); },
    pointerup:event=>{ trackPress(event); press=null; },
    pointercancel:()=>{ moved=true; press=null; },keydown,click};
  const areas = [root,slots.detail,slots.info];
  for (const area of areas) for (const [name,fn] of Object.entries(handles)) area.addEventListener(name,fn);
  const onScroll = ()=>{ if (selected) paint(); };
  slots.scroll.addEventListener("scroll",onScroll,{passive:true});
  return {
    escape, expand, paint,
    clear() { if (roster) { roster = null; paintRoster(); } if (pick) choose(null); },
    columns: ()=>chart?.max ?? 0,
    settled: ()=>!!(chart || message),
    // the shared axis: this column is picked in every part (null: none)
    column(col) {
      if (!chart || folded || !current()) return;
      pick = col && col <= chart.max ? {type:"column",col} : null;
      selected = null;
      resetDetail();
      paint();
    },
    update(next, closed) {
      ctx = next;
      folded = closed;
      watch.follow(ctx.orca);
      if (!available(ctx)) {
        pick = selected = null;
        resetDetail();
        token = chart = placements = layout = null;
        resize?.disconnect();
        motion.watch(null);
        reads.abort();
        const why = overviewWarnings(ctx.data, ctx.error).map(w=>w.text);
        message = ctx.data || ctx.error ? why.join(" ") || "構造を取得できません。" : null;
        head.querySelector(".gt-state").textContent = "";
        if (folded) return drawTotal();
        head.querySelector(".gt-issues").textContent = "";
        const back = hooks.steady();
        part.style.minHeight = "";
        part.innerHTML = message ? `<p class="gt-none" role="alert">${esc(message)}</p>` : '<p class="gt-none" aria-busy="true">読込中…</p>';
        head.querySelector(".gt-track").innerHTML = "";
        hooks.axis();
        back();
      } else if (!token || revision !== ctx.data.revision || range !== shared.value) {
        if (range !== shared.value) pick = selected = null;
        revision = ctx.data.revision;
        request();
      } else draw();
    },
    dispose() {
      for (const area of areas) for (const [name,fn] of Object.entries(handles)) area.removeEventListener(name,fn);
      slots.scroll.removeEventListener("scroll",onScroll);
      reads.abort();
      resetDetail();
      slots.info.replaceChildren();
      watch.stop();
      motion.stop();
      token = null;
      resize?.disconnect();
      if (frame) cancelAnimationFrame(frame);
    },
  };
}
