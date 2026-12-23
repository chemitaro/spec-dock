import { esc } from "../../core/ui.js";
import { matchWorktrees, normPath, summaryValid } from "../../core/orca_match.js";
import { ownWorktrees } from "../graph/command.js";
import { agentName } from "../_shared/agents_logic.js";


const valid = value => typeof value === "string" && value.trim().length > 0;
const path = value => valid(value) && value.startsWith("/") ? normPath(value) : null;

// Match against the entire observation before projecting onto the current range.
export function placements(data, summary, layout) {
  const git = data.worktrees;
  if (!summaryValid(summary) || git?.status !== "ok" || !Array.isArray(git.paths) || !Array.isArray(git.items)) return null;
  const paths = git.paths.map(path).filter(Boolean);
  const structure = { ...data, worktrees:{...git,paths}, scopes:[] };
  const index = new Map(), uncertain = new Set();
  let warning = false;
  for (const s of data.scopes) {
    const worktrees = [];
    for (const record of Array.isArray(s.worktrees) ? s.worktrees : []) {
      const p = path(record?.path), branch = valid(record?.branch) ? record.branch : null;
      if (!p || !paths.includes(p)) { uncertain.add(s.id); continue; }
      worktrees.push({path:p,branch});
      for (const key of [p,branch && "branch:"+branch].filter(Boolean)) {
        if (!index.has(key)) index.set(key,new Set());
        index.get(key).add(s.id);
      }
    }
    structure.scopes.push({...s, worktrees});
  }
  const clean = { ...summary, worktrees:summary.worktrees.filter(w=>w && typeof w === "object").map(w=>({
    ...w, path:path(w.path), branch:valid(w.branch) ? w.branch : null,
    project:valid(w.project?.id) ? w.project : null,
  })) };
  const seen = new Set(), worktrees = [];
  for (const w of ownWorktrees(structure, clean)) {
    const candidates = index.get(w.path) ?? index.get("branch:"+w.branch) ?? [];
    function markUnknown() {
      warning = true;
      for (const id of candidates) uncertain.add(id);
    }
    // Reserve the first local occurrence even when its placement is ambiguous.
    const agents = (Array.isArray(w.agents) ? w.agents : []).filter(a => {
      if (!valid(a?.id)) { markUnknown(); return false; }
      if (seen.has(a.id)) return false;
      seen.add(a.id);
      return true;
    });
    if (candidates.size > 1 || !Array.isArray(w.agents)) {
      markUnknown();
      // Both Scope and command matching reconstruct project membership from local paths.
      // Retain this evidence without contributing any agents or command endpoints.
      if (paths.includes(w.path) && w.project) worktrees.push({path:w.path,project:w.project,agents:[]});
      continue;
    }
    worktrees.push({...w, agents});
  }
  const local = { ...summary, worktrees };
  const {byScope} = matchWorktrees(structure,local);
  const byId = new Map(data.scopes.map(s=>[s.id,s]));
  const buckets = new Map(), assigned = new Map(), outside = new Map();
  function owner(id) {
    let s = byId.get(id);
    const visited = new Set();
    while (s && !layout.owners.has(s.number) && !visited.has(s.id)) {
      visited.add(s.id);
      s = byId.get(s.parent_id);
    }
    return s;
  }
  const unknown = new Set([...uncertain].map(id=>layout.owners.get(owner(id)?.number)?.key));
  const members = new Map();
  for (const [id,matches] of byScope) {
    const list = matches.filter(w=>w.agents.length);
    if (!list.length) continue;
    const s = owner(id);
    const key = layout.owners.get(s?.number)?.key;
    for (const w of list) assigned.set(w,key);
    if (!key) continue;
    const scope = byId.get(id), row = layout.owners.get(s.number);
    const col = row.n ? (s.id === id ? layout.byNumber.get(scope.number).col : row.n.col) : layout.axis.max;
    for (const worktree of list) for (const agent of worktree.agents)
      members.set(agent.id,{agent,worktree,scope,key,col,outside:s.id !== id});
    if (!buckets.has(key)) buckets.set(key,[]);
    buckets.get(key).push(...list);
    if (s.id !== id) outside.set(key,(outside.get(key)||0)+list.reduce((sum,w)=>sum+w.agents.length,0));
  }
  return { structure, summary:local, members, byScope, buckets, assigned, outside, unknown, warning:warning || uncertain.size > 0 };
}

// The shared panel also asks current() for a fresh context on each notification.
export function panelContext(ctx, layout) {
  if (!ctx?.orca) return ctx;
  const reader = ctx.orca;
  const orca = Object.create(reader);
  let cached;
  orca.forScope = (data,id) => {
    if (reader.status() !== "ok") return [];
    const summary = reader.summary();
    if (!cached || cached.data !== data || cached.summary !== summary) {
      cached = {data,summary,byScope:placements(data,summary,layout)?.byScope};
    }
    return cached.byScope?.get(id)?.filter(w=>valid(w.id)) ?? [];
  };
  return {...ctx,orca,current:()=>panelContext(ctx.current(),layout)};
}

export function orcaText(orca) {
  const status = orca?.status() ?? "off";
  if (status === "ok") return "";
  const text = status === "off" ? "Orca 無効" : status === "loading" ? "Orca 読込中" : "Orca 接続不能";
  return text + (orca?.commandSummary?.() ? "・前回の観測（指揮のみ）" : "");
}

export function paintAgents(root, ctx, layout, narrow) {
  const reader = ctx.orca, status = reader?.status() ?? "off";
  const state = status === "ok" ? placements(ctx.data,reader.summary(),layout) : null;
  const label = root.querySelector(".gt-orca");
  if (!label) return null;
  // what holds for this repository only: the reader's own state is told once above the table (orcaText)
  label.textContent = state ? (state.warning ? "一部の配置が不明" : "") : status === "ok" ? "配置の対応情報を取得できません" : "";
  for (const slot of root.querySelectorAll(".gt-agents")) {
    const key = slot.closest("[data-row]").dataset.row;
    const unit = slot.closest(".gt-unit");
    const agents = (state?.buckets.get(key) || []).flatMap(w => w.agents);
    const extra = state?.outside.get(key), unknown = !state || state.unknown.has(key);
    const working = agents.filter(a=>a.mark === "working").length;
    const count = unknown && !agents.length ? "配置不明" :
      (unknown ? "一部不明・確認分 " : "") + `配置${agents.length}体・${working}体稼働${extra ? `（範囲外${extra}体）` : ""}`;
    const text = unit.querySelector(".gt-staff");
    if (text) text.textContent = count + " " + agents.map(a=>agentName(a)?.text ?? a.id).join("、");
    slot.innerHTML = `<span class="gt-sr">${count}</span>`;
    const left = unit.querySelector(".gt-marks"), dots = unit.querySelector(".gt-dots");
    const focused = left.contains(document.activeElement);
    const previous = focused && document.activeElement.dataset.person;
    left.replaceChildren();
    delete left.dataset.agents;
    left.removeAttribute("title");
    dots.replaceChildren();
    if (!agents.length) {
      if (unknown) left.textContent = "?";
      continue;
    }
    const row = slot.closest("[data-row]");
    const group = {agents}, now = Date.now(), max = narrow ? 2 : 4;
    left.dataset.agents = row.dataset.number || key;
    left.title = count;
    try {
      const module = reader.marks();
      const {marks} = module.buildMarks(group,{now,max:agents.length});
      const ids = new Set(agents.map(a=>a.id));
      if (marks.length!==agents.length || !marks.every(m=>ids.delete(m.id))) throw Error("mark IDs");
      const shown = marks.length>max ? max-1 : marks.length;
      left.innerHTML = marks.slice(0,shown).map(m=>
        `<button data-person="${esc(m.id)}" aria-label="${esc([m.name,m.label].filter(Boolean).join("、") || m.id)}"></button>`).join("")
        + (shown<marks.length ? `<button data-more>+${marks.length-shown}</button>` : "");
      for (const button of left.querySelectorAll("[data-person]")) {
        const {agent} = state.members.get(button.dataset.person);
        module.renderAgentMarks(button,{agents:[{...agent,elapsedFrom:null}]},{now,max:1,size:"sm"});
        const icon = button.querySelector(".orca-mark");
        if (!icon || (icon.dataset.agentId && icon.dataset.agentId!==agent.id)) throw Error("mark mismatch");
      }
      for (const mark of marks) state.members.get(mark.id).view = mark;
      dots.innerHTML = dotHtml(marks,state.members,layout.axis,!!row.querySelector(".gt-band"));
    } catch {
      label.textContent = "一部の印を表示できません";
      left.innerHTML = `<button data-more>${agents.length}体</button>`;
      state.failed = true;
    }
    if (focused) ([...left.querySelectorAll("button")].find(b=>b.dataset.person===previous) ??
      left.querySelector("[data-more]") ?? row).focus({preventScroll:true});
  }
  return state;
}

function dotHtml(marks,members,axis,band) {
  const columns = new Map();
  for (const mark of marks) {
    const {col} = members.get(mark.id);
    if (!columns.has(col)) columns.set(col,[]);
    columns.get(col).push(mark);
  }
  let html = "";
  for (const [col,list] of columns) {
    const {width} = axis.interval(col,col);
    const size = list.length;
    const scale = band ? Math.min(1,(width-6)/(9*Math.min(4,size)),16/(8*(Math.ceil(size/4)-1)+4))
      : Math.min(1,(width-10)/(8*size));
    list.forEach((m,i)=>{
      const line = band ? Math.floor(i/4) : 0;
      const x = band ? axis.center(col)+(i%4-(Math.min(4,size-line*4)-1)/2)*9*scale
        : axis.ends[col]-5-(4+8*(size-1-i))*scale;
      const y = 3+line*8*scale;
      html += `<i class="gt-dot" data-agent-id="${esc(m.id)}" data-col="${col}" data-mark="${esc(m.mark)}"
        style="left:${x}px;top:${y}px;transform:translate(-50%,-50%) scale(${scale})"></i>`;
    });
  }
  return html;
}
