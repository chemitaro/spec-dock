import { esc } from "../../core/ui.js";
import { matchWorktrees, normPath, summaryValid } from "../../core/orca_match.js";
import { ownWorktrees } from "../graph/command.js";
import { markIds, paintOrcaMarks } from "../_shared/orca_marks.js";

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
  for (const [id,matches] of byScope) {
    const list = matches.filter(w=>w.agents.length);
    if (!list.length) continue;
    const s = owner(id);
    const key = layout.owners.get(s?.number)?.key;
    for (const w of list) assigned.set(w,key);
    if (!key) continue;
    if (!buckets.has(key)) buckets.set(key,[]);
    buckets.get(key).push(...list);
    if (s.id !== id) outside.set(key,(outside.get(key)||0)+list.reduce((sum,w)=>sum+w.agents.length,0));
  }
  return { structure, summary:local, byScope, buckets, assigned, outside, unknown, warning:warning || uncertain.size > 0 };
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

export function paintAgents(root, ctx, layout, open) {
  const reader = ctx.orca, status = reader?.status() ?? "off";
  const state = status === "ok" ? placements(ctx.data,reader.summary(),layout) : null;
  const label = root.querySelector(".gt-orca");
  if (!label) return null;
  label.textContent = state ? (state.warning ? "一部の配置が不明" : "") :
    status === "off" ? "Orca 無効" : status === "loading" ? "Orca 読込中" :
    status === "ok" ? "配置の対応情報を取得できません" : "Orca 接続不能";
  for (const slot of root.querySelectorAll(".gt-agents")) {
    const key = slot.closest("[data-row]").dataset.row;
    const unit = slot.closest(".gt-unit"), tray = unit.querySelector(".gt-tray");
    const agents = (state?.buckets.get(key) || []).flatMap(w => w.agents);
    const extra = state?.outside.get(key), unknown = !state || state.unknown.has(key);
    const working = agents.filter(a=>a.mark === "working").length;
    const count = unknown && !agents.length ? "配置不明" :
      (unknown ? "一部不明・確認分 " : "") + `配置${agents.length}体・${working}体稼働${extra ? `（範囲外${extra}体）` : ""}`;
    const text = unit.querySelector(".gt-staff");
    if (text) text.textContent = count + " " + agents.map(a=>a.name || a.id).join("、");
    const expanded = agents.length && open.has(key);
    const icon = (working ? "●" : "") + (working<agents.length ? "○" : "") + (unknown ? "?" : "");
    const n = slot.closest("[data-row]").dataset.number;
    const html = `<span class="gt-sr">${count}</span>` + (agents.length ?
      `<button data-agents="${esc(n || key)}" data-owner="${esc(key)}" aria-label="${count}" title="${count}" aria-expanded="${expanded}">${icon}</button>` : icon);
    if (slot.dataset.content !== html) {
      const focused = slot.contains(document.activeElement);
      slot.innerHTML = html;
      slot.dataset.content = html;
      if (focused) (slot.querySelector("button") ?? slot.closest("[data-row]")).focus({preventScroll:true});
    }
    if (expanded && !tray.querySelector(".gt-marks"))
      tray.innerHTML = `<div class="gt-marks sd-orca" data-orca-scope="${esc(key)}" data-orca-max="all"></div>`;
    if (!expanded && tray.querySelector(".gt-marks")) tray.replaceChildren();
  }
  if (state) {
    const orca = {status:()=>"ok",marks:()=>reader.marks(),forScope:(_,key)=>state.buckets.get(key) || []};
    paintOrcaMarks(root.querySelector(".gt-world"),{orca},ctx.data);
    for (const el of root.querySelectorAll(".gt-marks")) {
      if (!markIds(el)?.length) label.textContent = "一部の印を表示できません";
    }
  }
  return state;
}
