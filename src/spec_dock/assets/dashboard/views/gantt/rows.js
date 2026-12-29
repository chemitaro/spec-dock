import { counts } from "./selection.js";
import { descendants, boxShell, frameShell, scopeMark } from "../graph/draw.js";
import { asMark, humanCount, idleText, prMark, wtMark } from "../graph/marks.js";
import { esc, STATES } from "../../core/ui.js";
import { icon } from "../_shared/parts.js";

export function scale(max, width = () => 48) {
  const ends = [0];
  for (let i = 1; i <= max; i++) ends.push(ends[i - 1] + width(i));
  return {
    max, ends, column: x => ends.findIndex(end => end > x),
    width: ends[max],
    center: i => (ends[i - 1] + ends[i]) / 2,
    interval: (i, j) => ({ left: ends[i - 1], width: ends[j] - ends[i - 1] }),
  };
}

const states = ["done","doing","ready","blocked","unknown"];
const emptyCounts = () => states.map(() => 0);
const sum = values => values.reduce((a,b) => a+b,0);

function aggregate(chart) {
  const totals = new Map();
  for (const issue of chart.byId.values()) {
    if (issue.kind !== "issue") continue;
    let parent = chart.byId.get(issue.parent_id);
    for (const kind of ["epic","initiative"]) {
      if (parent?.kind !== kind) break;
      if (!totals.has(parent.id)) totals.set(parent.id,emptyCounts());
      totals.get(parent.id)[states.indexOf(issue.state)]++;
      parent = chart.byId.get(parent.parent_id);
    }
  }
  for (const n of chart.nodes) if (n.summary) {
    n.totals = totals.get(n.id) ?? emptyCounts();
    n.distribution = new Map();
  }
  for (const issue of chart.nodes) if (issue.kind === "issue") {
    for (let n = chart.byNumber.get(issue.parent); n; n = chart.byNumber.get(n.parent)) {
      if (!n.distribution.has(issue.col)) n.distribution.set(issue.col,emptyCounts());
      n.distribution.get(issue.col)[states.indexOf(issue.state)]++;
    }
  }
}

export function prepare(chart, open, width) {
  const roots = [], loose = [], outside = [];
  for (const n of chart.nodes) n.children = [];
  for (const n of chart.nodes) {
    if (!n.id) outside.push(n);
    else if (n.parent) chart.byNumber.get(n.parent).children.push(n);
    else (n.kind === "initiative" ? roots : loose).push(n);
  }
  // Only leaves in this range consume columns. Folding changes rows, never the axis.
  const stages = new Set(chart.nodes.filter(n => n.id && !n.children.length && n.stage).map(n => n.stage));
  const columns = new Map([...stages].sort((a,b) => a-b).map((stage,i) => [stage,i+1]));
  const max = columns.size;
  const compare = (a,b) => (a.stage ?? Infinity) - (b.stage ?? Infinity)
    || (a.start ?? Infinity) - (b.start ?? Infinity) || a.number - b.number;
  function visit(n) {
    n.children.forEach(visit);
    n.children.sort(compare);
    const leaf = columns.get(n.stage) ?? max+1;
    n.first = n.children.length ? Math.min(...n.children.map(k => k.first)) : leaf;
    n.col = n.children.length ? Math.max(...n.children.map(k => k.col)) : leaf;
    if (n.kind === "issue") {
      n.start = n.end = n.stage;
      n.unknown = Number(!n.stage);
    } else {
      const known = n.children.filter(k => k.start);
      n.start = known.length ? Math.min(...known.map(k => k.start)) : null;
      n.end = known.length ? Math.max(...known.map(k => k.end)) : null;
      n.unknown = n.children.reduce((sum,k) => sum + k.unknown, 0);
    }
  }
  for (const list of [roots, loose]) { list.forEach(visit); list.sort(compare); }
  aggregate(chart);
  const ids = new Set(chart.nodes.map(n => n.id));
  for (const key of open) if (!ids.has(key.split(":")[0]) && !key.startsWith("root:")) open.delete(key);
  const kids = new Map();
  for (const s of chart.byId.values()) {
    if (!kids.has(s.parent_id)) kids.set(s.parent_id,[]);
    kids.get(s.parent_id).push(s);
  }
  Object.assign(chart, { roots, loose, outside, desc:descendants({kids}), columns, max, axis:scale(max+1,width) });
}

// Every real endpoint has exactly one visible owner, including recursively hidden groups.
export function visible(chart, open) {
  const rows = [], owners = new Map();
  function hide(n, owner) {
    owners.set(n.number, owner);
    n.children.forEach(k => hide(k, owner));
  }
  function siblings(list, depth, key, faded = false) {
    const groups = new Map();
    for (const n of list) {
      const type = chart.range === "now" && n.cleanupCodes.length && !n.keep_visible ? "cleanup"
        : n.kind === "issue" && n.state === "done" ? "done" : null;
      if (!type) continue;
      if (!groups.has(type)) groups.set(type, []);
      groups.get(type).push(n);
    }
    const hidden = new Set();
    for (const n of list) {
      for (const [type, members] of groups) {
        if (members[0] !== n) continue;
        const toggle = key + ":" + type;
        const closed = open.has(toggle) === (type === "done");
        const row = { key: toggle, depth, type, members, closed, faded };
        rows.push(row);
        if (closed) for (const member of members) { hidden.add(member); hide(member, row); }
      }
      if (hidden.has(n)) continue;
      const row = { key: n.id, n, depth, faded };
      rows.push(row);
      owners.set(n.number, row);
      if (open.has(n.id)) siblings(n.children, depth + 1, n.id, faded || n.state === "done");
      else n.children.forEach(k => hide(k, row));
      row.bottom = rows.length-1;
    }
  }
  siblings(chart.roots, 0, "root:main");
  if (chart.loose.length) rows.push({ heading: "未所属" });
  siblings(chart.loose, 0, "root:loose");
  if (chart.outside.length) rows.push({ heading: "通常 Issue・欠落" });
  for (const n of chart.outside) {
    const row = { key: "outside-" + n.number, n, depth: 0 };
    rows.push(row);
    owners.set(n.number, row);
  }
  return { rows, owners, axis:chart.axis, byNumber:chart.byNumber };
}

export const spanStyle = ({left,width}) => `left:${left}px;width:${width}px`;
function summary(n) {
  if (!n.summary) return "";
  const { counts:c, empty, closing } = n.summary;
  return `直下 残り${c.open} 完了${c.completed} 取りやめ${c["not-planned"]} 不明${c.unknown} ${empty ? "未詳細" : !n.children.length ? "子は範囲外" : ""} ${closing ? "閉じ待ち" : ""}`;
}
function details(n) {
  const r = n.readiness;
  const reasons = [...r.blockers.map(b => `#${b.number} ${b.role} ${b.observed_state}`), ...r.unknown.map(u => u.message)];
  return `<div>${esc(n.lifecycle)} · ${esc(n.reason.text)} ${esc(n.state)} / ${esc(r.state)}
    開始可 ${r.ready ? "はい" : "いいえ"} · 作業中 ${r.in_progress ? "はい" : "いいえ"} ${esc(reasons.join("、"))}</div>`;
}
function group(row) {
  const { type, members, closed, key } = row;
  const count = s => members.filter(n => n.lifecycle === s).length;
  const done = count("completed"), cancelled = count("not-planned");
  return `<button data-group="${esc(key)}" aria-expanded="${!closed}">${closed ? "＋" : "−"} ${type === "cleanup" ? "片付け候補" : "終了 Issue"}
    完了${done}・取りやめ${cancelled}・他${members.length-done-cancelled}</button>`;
}

export function explanation(n,chart) {
  const codes = n.diagnostics.map(d => `${d.code} #${d.cause}`).join("、");
  const status = esc(n.lifecycle + (codes ? " · "+codes : ""));
  const diagnosis = n.diagnostics.map(d => d.code.includes("CYCLE") ? "依存の循環" :
    d.code==="DEPENDENCY_NOT_IN_SNAPSHOT" ? "観測にない依存先" : "").filter(Boolean);
  const identity = `#${n.number} ${esc(n.title)} · ${esc(n.kind)} ${esc(n.id || "")}`;
  if (!n.id) return `<div>${status}</div>${identity} ${diagnosis.join(" ")}`;
  const s = chart.byId.get(n.id), human = humanCount(s).count;
  const column = n.col > chart.max ? "未定" : n.col;
  const work = n.summary ? `作業 ${n.start ? chart.columns.get(n.start)+"〜"+chart.columns.get(n.end) : "なし"} ${n.unknown ? "判明分・未定"+n.unknown+"件" : ""} 計算段・完了位置 ${n.stage ?? "未定"}` : `計算段 ${n.stage ?? "未定"}`;
  return `${identity}<br>${esc(STATES[n.state].label)} · ${status} ${diagnosis.join(" ")}
    ${esc(idleText(s,chart.byId))} PR ${esc(s.pr?.state || s.merge || "—")} 後続 ${s.downstream ?? 0} 人 ${human}
    <br>表示列 ${column} ${summary(n)} ${work} ${n.summary ? breakdown(n,chart.max) : ""}
    <br>${counts(n.incoming,"入")} ${counts(n.outgoing,"出")} ${details(n)}`;
}

function breakdown(n, max) {
  const describe = values => states.map((st,i)=>STATES[st].label+values[i]).join("、");
  const columns = [...n.distribution].sort(([a],[b])=>a-b)
    .map(([col,values])=>`${col>max ? "未定" : col+"列"} ${describe(values)}`);
  return `全範囲 終了 ${n.totals[0]}/${sum(n.totals)}（${describe(n.totals)}） 表示範囲 ${columns.join(" / ") || "Issue なし"}`;
}

function progress(n,max) {
  const {totals,summary:{closing}} = n, total = sum(totals);
  let start = 0;
  const arcs = total ? totals.map((count,i)=>{
    const offset = start / total;
    start += count;
    return `<circle class="gt-arc" data-st="${states[i]}" cx="6" cy="6" r="3" pathLength="1"
      stroke-dasharray="${count/total} 1" stroke-dashoffset="${-offset}" transform="rotate(-90 6 6)"></circle>`;
  }).join("") : '<circle class="gt-empty" cx="6" cy="6" r="5"></circle>';
  return {
    label: ` ${breakdown(n,max)}${closing ? " 閉じ待ち" : ""}`,
    html: `<span class="gt-progress"><svg class="gt-ring" aria-hidden="true" width="12" height="12" viewBox="0 0 12 12">
      ${arcs}</svg><span class="gt-fraction">${totals[0]}/${total}</span>${closing ? '<span class="gt-closing">閉じ待ち</span>' : ""}</span>`,
  };
}

// Reserve the minimum for small segments, then redistribute only the remaining height.
function heights(values) {
  let available = 14, remaining = sum(values);
  const result = values.map(()=>0);
  while (remaining) {
    const small = values.findIndex((v,i)=>v && !result[i] && v*available < 2*remaining);
    if (small < 0) break;
    result[small] = 2;
    available -= 2;
    remaining -= values[small];
  }
  return values.map((v,i)=>result[i] || v*available/remaining);
}

function area(n,axis,left,width) {
  if (!n.distribution.size) return "";
  let current = n.distribution.get(Math.min(...n.distribution.keys()));
  const columns = [];
  for (let col=n.first;col<=n.col;col++) {
    current = n.distribution.get(col) ?? current;
    columns.push(heights(current));
  }
  const cumulative = columns.map(()=>0);
  const paths = states.map((state,i)=>{
    if (!columns.some(c=>c[i])) return "";
    const y = cumulative.map(v=>Math.round(v*1000)/1000);
    let d = `M0 ${y[0]}`;
    for (let j=1;j<columns.length;j++) {
      if (y[j-1]===y[j]) continue;
      const k = n.first+j-1, x = axis.ends[k]-left;
      const half = Math.min(12,axis.interval(k,k).width/2,axis.interval(k+1,k+1).width/2,x,width-x);
      d += ` L${x-half} ${y[j-1]} C${x} ${y[j-1]} ${x} ${y[j]} ${x+half} ${y[j]}`;
    }
    d += ` L${width} ${y.at(-1)} V14 H0 Z`;
    columns.forEach((c,j)=>cumulative[j]+=c[i]);
    return `<path data-st="${state}" d="${d}"></path>`;
  });
  return `<svg class="gt-area" aria-hidden="true" width="${width}" height="14">${paths.join("")}</svg>`;
}

// A folded repository: one bar over the columns of every Issue in the range, whatever rows are unfolded.
export function issueTotal(chart) {
  const issues = chart.nodes.filter(n => n.kind === "issue");
  if (!issues.length) return { count: "", html: '<span class="gt-total-note">対象の Issue なし</span>' };
  const distribution = new Map(), all = emptyCounts();
  for (const n of issues) {
    if (!distribution.has(n.col)) distribution.set(n.col,emptyCounts());
    distribution.get(n.col)[states.indexOf(n.state)]++;
    all[states.indexOf(n.state)]++;
  }
  const first = Math.min(...distribution.keys()), col = Math.max(...distribution.keys());
  const span = chart.axis.interval(first,col), left = span.left+3, width = span.width-6;
  const place = c => c > chart.max ? "未定" : `${c}列`, unknown = issues.filter(n => n.col > chart.max).length;
  const text = `${issues.length}件${unknown ? `・未定${unknown}` : ""}`;
  const label = `Issue ${text}、${first === col ? place(col) : `${place(first)}〜${place(col)}`}（${states.map((st,i) => all[i] ? STATES[st].label+all[i] : "").filter(Boolean).join("、")}）`;
  return { count: `${issues.length}件`, html: `<div class="gt-total" role="img" aria-label="${esc(label)}" title="${esc(label)}" data-interval="${first}-${col}" style="${spanStyle({left,width})}">${area({distribution,first,col},chart.axis,left+1,width-2)}</div>` };
}

const short = n => n>999 ? "999+" : n;
function rowHtml(row, chart, open) {
  if (row.heading) return `<h3 class="gt-heading">${row.heading}</h3>`;
  const { n, key, depth } = row, { axis, byId } = chart;
  const attrs = n?.id ? `data-number="${n.number}" data-stage="${n.col > chart.max ? "" : n.col}" tabindex="0"` : "";
  const toggle = n?.children.length ? `<button data-toggle="${n.number}" aria-expanded="${open.has(n.id)}" aria-label="#${n.number} の開閉">${open.has(n.id) ? "−" : "＋"}</button>` : "";
  const meter = n?.summary && progress(n,chart.max);
  const s = byId.get(n?.id), human = s && humanCount(s).count;
  const pending = n?.incoming.filter(e=>{
    const from = chart.byNumber.get(e.from);
    return from.id ? from.state !== "done" : !(from.kind==="external" && from.lifecycle==="closed");
  }).length;
  const title = n ? `<span class="gt-name" ${n.id ? 'role="button"' : ""} tabindex="0" aria-label="${esc(n.kind)} #${n.number} ${esc(n.title)}${meter?.label || ""}">
    <b>#${n.number}</b><span class="gt-title">${esc(n.title || n.kind)}</span>
    ${meter?.html || ""}
    ${s ? scopeMark(s,byId) : ""}
    ${s ? `<span class="gt-meta">${prMark(s.pr)}${wtMark(s.worktrees?.[0]?.branch || s.worktrees?.[0]?.path || (s.state==="doing" ? s.branch : null))}${asMark(s.assurance)}</span>` : ""}
    ${human ? `<small>人 ${human}</small>` : ""}
    <span class="gt-counts">←${short(pending)} →${short(n.outgoing.length)}</span></span>` : group(row);
  const tip = n ? `<div class="gt-tip" role="tooltip">${explanation(n,chart)} <span class="gt-staff"></span> <span class="gt-context"></span></div>` : "";
  const stage = n?.col ?? axis.max;
  let frame = "", band = "";
  if (n?.summary) {
    const a = n.first, z = n.col;
    const span = axis.interval(a,z), pad = 2*depth;
    frame = frameShell(s," gt-frame",`data-open="${!!n.children.length && open.has(n.id)}" data-interval="${a}-${z}" style="left:${span.left+pad}px;width:${span.width-2*pad}px"`,"");
    const left = span.left+pad+3, width = span.width-2*(pad+3);
    const end = axis.interval(z,z);
    // Keep the inner edge one pixel from the band bounds, including fractional strokes.
    const stroke = n.kind==="initiative" ? 1.5 : 1, inset = 1-stroke/2;
    const rim = `<svg class="gt-outline" aria-hidden="true" width="${width}" height="16">
      <rect class="gt-rim" x="${inset}" y="${inset}" width="${width-2*inset}" height="${16-2*inset}" rx="4" stroke-width="${stroke}"></rect></svg>`;
    band = boxShell(s," gt-box gt-band"+(n.distribution.size ? "" : " gt-empty"),
      `style="left:${left}px;width:${width}px" tabindex="0" role="button" aria-label="#${n.number} ${esc(n.title)}${meter.label}"`,
      area(n,axis,left+1,width-2) + rim +
      `<span class="gt-end" style="left:${end.left-left+5}px;width:${end.width-10}px">${n.diagnostics.length ? "<em>!</em>" : ""}<span class="gt-agents"></span></span>`);
  }
  const contents = (s ? scopeMark(s,byId) : "") + (n?.diagnostics.length ? "<em>!</em>" : "")
    + (n && !s ? "" : '<span class="gt-agents"></span>');
  const box = s ? boxShell(s," gt-box gt-end",`tabindex="0" role="button" aria-label="#${n.number} ${esc(n.title)}"`,contents)
    : `<div class="gt-box gt-end">${contents}</div>`;
  return `<div class="gt-unit"><div class="gt-row${row.faded ? " gt-faded" : ""}" data-row="${esc(key)}" ${attrs} data-kind="${n?.kind || "group"}" data-st="${n?.state ?? "unknown"}">
    <div class="gt-label" style="padding-left:${3+depth*10}px">${toggle}${title}<span class="gt-marks sd-orca"></span><strong class="gt-note"></strong>${tip}</div>
    <div class="gt-track">${frame}${band}<span class="gt-dots" aria-hidden="true"></span><div class="gt-extra"></div><span class="gt-anchor"></span>
    <div class="gt-cell" style="${spanStyle(axis.interval(stage,stage))}">${band || (!n && !row.closed) ? "" : box}</div></div></div>
    </div>`;
}

export function sizeFrames(root,layout) {
  const units = [...root.querySelectorAll(".gt-unit")];
  const rects = units.map(u=>u.getBoundingClientRect());
  let i = 0;
  const heights = layout.rows.map((row,j)=>{
    if (row.heading) { i++; return; }
    if (row.n?.summary) return [units[j-i].querySelector(".gt-frame"),rects[row.bottom-i].bottom-rects[j-i].top-row.depth];
  });
  for (const entry of heights) if (entry) entry[0].style.height = entry[1]+"px";
}

// `places`: whether the work places tied to no Scope are unfolded; paintCommands counts and draws them.
export function table(chart, open, layout, places) {
  const { axis } = chart;
  const grid = axis.ends.map(x=>`<i style="left:${x}px"></i>`).join("");
  return `<div class="gt-world" style="--track:${axis.width}px"><div class="gt-overlay"><div class="gx-world"></div></div>
    <div class="gt-body"><div class="gt-shades"></div><div class="gt-grid">${grid}</div>${layout.rows.map(row => rowHtml(row, chart, open)).join("")}</div>
    ${chart.nodes.length ? "" : '<p class="gt-none">対象なし</p>'}
    <button class="gt-places" data-places aria-expanded="${places}" hidden>${icon(places ? "chevronDown" : "chevronRight")}<span>作業場所（どの仕事にも結び付かないもの）</span><b></b></button><div class="gt-spacer"></div>
    <div class="gt-exceptions"></div><svg class="gx-edges gt-links" aria-hidden="true"></svg></div>`;
}
