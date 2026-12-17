import { counts } from "./selection.js";
import { descendants, boxShell, frameShell, scopeMark } from "../graph/draw.js";
import { humanCount, idleText } from "../graph/marks.js";
import { esc, STATES } from "../../core/ui.js";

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
  return { rows, owners };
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
    <br>表示列 ${column} ${summary(n)} ${work}
    <br>${counts(n.incoming,"入")} ${counts(n.outgoing,"出")} ${details(n)}`;
}

function progress({counts,closing}) {
  const done = counts.completed;
  const total = done + counts.open + counts["not-planned"] + counts.unknown;
  const fraction = done+"/"+total;
  return {
    label: ` 完了 ${fraction}${closing ? " 閉じ待ち" : ""}`,
    html: `<span class="gt-progress"><svg class="gt-ring" aria-hidden="true" width="13" height="13" viewBox="0 0 16 16">
      <circle cx="8" cy="8" r="6"></circle>
      <circle class="gt-arc" cx="8" cy="8" r="6" pathLength="1" stroke-dasharray="${total ? done/total : 0} 1" transform="rotate(-90 8 8)"></circle>
      </svg><span class="gt-fraction">${fraction}</span>${closing ? '<span class="gt-closing">閉じ待ち</span>' : ""}</span>`,
  };
}

const short = n => n>999 ? "999+" : n;
function rowHtml(row, chart, open) {
  if (row.heading) return `<h3 class="gt-heading">${row.heading}</h3>`;
  const { n, key, depth } = row, { axis, byId } = chart;
  const attrs = n?.id ? `data-number="${n.number}" data-stage="${n.col > chart.max ? "" : n.col}" tabindex="0"` : "";
  const toggle = n?.children.length ? `<button data-toggle="${n.number}" aria-expanded="${open.has(n.id)}" aria-label="#${n.number} の開閉">${open.has(n.id) ? "−" : "＋"}</button>` : "";
  const meter = n?.summary && progress(n.summary);
  const s = byId.get(n?.id), human = s && humanCount(s).count;
  const title = n ? `<span class="gt-name" ${n.id ? 'role="button"' : ""} tabindex="0" aria-label="${esc(n.kind)} #${n.number} ${esc(n.title)}${meter?.label || ""}">
    <b>#${n.number}</b><span class="gt-title">${esc(n.title || n.kind)}</span>
    ${meter?.html || ""}
    ${human ? `<small>人 ${human}</small>` : ""}
    <span class="gt-counts">←${short(n.incoming.length)} →${short(n.outgoing.length)}</span></span>` : group(row);
  const tip = n ? `<div class="gt-tip" role="tooltip">${explanation(n,chart)} <span class="gt-staff"></span> <span class="gt-context"></span></div>` : "";
  const stage = n?.col ?? axis.max;
  let frame = "";
  if (n?.summary) {
    const a = n.first, z = n.col;
    const span = axis.interval(a,z), pad = 2*depth;
    frame = frameShell(s," gt-frame",`data-interval="${a}-${z}" style="left:${span.left+pad}px;width:${span.width-2*pad}px"`,"");
  }
  const contents = (s ? scopeMark(s,byId) : "") + (n?.diagnostics.length ? "<em>!</em>" : "")
    + (n && !s ? "" : '<span class="gt-agents"></span>');
  const box = s ? boxShell(s," gt-box gt-end",`tabindex="0" role="button" aria-label="#${n.number} ${esc(n.title)}"`,contents)
    : `<div class="gt-box gt-end">${contents}</div>`;
  return `<div class="gt-unit"><div class="gt-row${row.faded ? " gt-faded" : ""}" data-row="${esc(key)}" ${attrs} data-kind="${n?.kind || "group"}" data-st="${n?.state ?? "unknown"}">
    <div class="gt-label" style="padding-left:${3+depth*10}px">${toggle}${title}<strong class="gt-note"></strong>${tip}</div>
    <div class="gt-track">${frame}<div class="gt-extra"></div><span class="gt-anchor"></span>
    <div class="gt-cell" style="${spanStyle(axis.interval(stage,stage))}">${!n && !row.closed ? "" : box}</div></div></div>
    <div class="gt-tray" style="margin-left:calc(var(--label) + ${axis.ends[stage-1]}px)"></div></div>`;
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

export function table(chart, open, layout) {
  const { axis } = chart;
  const ticks = axis.ends.slice(1).map((_,i) => `<button class="gt-tick" data-column="${i+1}" style="${spanStyle(axis.interval(i+1,i+1))}">${i===chart.max ? "未定" : i+1}</button>`);
  const grid = axis.ends.map(x=>`<i style="left:${x}px"></i>`).join("");
  return `<div class="gx gt-scroll"><div class="gt-world" style="--track:${axis.width}px">
    <div class="gt-axis"><div class="gt-label">着手の順<button data-resize aria-label="固定列の幅を変更">↔</button></div><div class="gt-track">${ticks.join("")}</div></div>
    <div class="gt-spacer"></div><div class="gt-overlay"><div class="gx-world"></div></div>
    <div class="gt-body"><div class="gt-shades"></div><div class="gt-grid">${grid}</div>${layout.rows.map(row => rowHtml(row, chart, open)).join("")}</div>
    <div class="gt-exceptions"></div><svg class="gx-edges gt-links" aria-hidden="true"></svg></div></div>`;
}
