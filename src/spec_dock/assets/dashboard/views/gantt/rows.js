import { counts } from "./selection.js";
import { esc, stateMark, STATES } from "../../core/ui.js";

export function scale(max, width = () => 182) {
  const ends = [0];
  for (let i = 1; i <= max; i++) ends.push(ends[i - 1] + width(i));
  return {
    max, width: ends[max],
    center: i => (ends[i - 1] + ends[i]) / 2,
    interval: (i, j) => ({ left: ends[i - 1], width: ends[j] - ends[i - 1] }),
  };
}

export function prepare(chart, open, width) {
  const roots = [], loose = [], outside = [];
  let max = 0;
  for (const n of chart.nodes) {
    n.children = [];
    if (n.stage) max = Math.max(max, n.stage);
  }
  for (const n of chart.nodes) {
    if (!n.id) outside.push(n);
    else if (n.parent) chart.byNumber.get(n.parent).children.push(n);
    else (n.kind === "initiative" ? roots : loose).push(n);
  }
  const compare = (a,b) => (a.stage ?? Infinity) - (b.stage ?? Infinity)
    || (a.start ?? Infinity) - (b.start ?? Infinity) || a.number - b.number;
  function visit(n) {
    n.children.forEach(visit);
    n.children.sort(compare);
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
  Object.assign(chart, { roots, loose, outside, axis: scale(max, width) });
}

// Every real endpoint has exactly one visible owner, including recursively hidden groups.
export function visible(chart, open) {
  const rows = [], owners = new Map();
  function hide(n, owner) {
    owners.set(n.number, owner);
    n.children.forEach(k => hide(k, owner));
  }
  function siblings(list, depth, key) {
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
        const row = { key: toggle, depth, type, members, closed };
        rows.push(row);
        if (closed) for (const member of members) { hidden.add(member); hide(member, row); }
      }
      if (hidden.has(n)) continue;
      const row = { key: n.id, n, depth };
      rows.push(row);
      owners.set(n.number, row);
      if (open.has(n.id)) siblings(n.children, depth + 1, n.id);
      else n.children.forEach(k => hide(k, row));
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
  return `<details><summary>${esc(n.lifecycle)} · ${esc(n.reason.text)}</summary>${esc(n.state)} / ${esc(r.state)}
    開始可 ${r.ready ? "はい" : "いいえ"} · 作業中 ${r.in_progress ? "はい" : "いいえ"} ${esc(reasons.join("、"))}</details>`;
}
function group(row) {
  const { type, members, closed, key } = row;
  const count = s => members.filter(n => n.lifecycle === s).length;
  const done = count("completed"), cancelled = count("not-planned");
  return `<button data-group="${esc(key)}" aria-expanded="${!closed}">${closed ? "＋" : "−"} ${type === "cleanup" ? "片付け候補" : "終了 Issue"}
    完了${done}・取りやめ${cancelled}・他${members.length-done-cancelled}</button>`;
}

function rowHtml(row, chart, open) {
  if (row.heading) return `<h3 class="gt-heading">${row.heading}</h3>`;
  const { n, key, depth } = row, { axis, byId } = chart;
  const attrs = n?.id ? `data-number="${n.number}" data-stage="${n.stage ?? ""}" tabindex="0"` : "";
  const reason = n?.diagnostics.map(d => `${d.code} #${d.cause}`).join("、");
  const toggle = n?.children.length ? `<button data-toggle="${n.number}" aria-expanded="${open.has(n.id)}" aria-label="#${n.number} の開閉">${open.has(n.id) ? "−" : "＋"}</button> ` : "";
  const label = n ? `${toggle}<b>#${n.number} ${esc(n.title)}</b> <small>${esc(n.kind)}</small>
    <div>${n.id ? summary(n) + details(n) : esc(n.lifecycle) + (reason ? " · " : "")}${esc(reason)}</div>` : group(row);
  if (!n && !row.closed) return `<div class="gt-row"><div class="gt-label">${label}</div></div>`;
  const parent = n?.summary;
  const band = parent && n.start ? `<div class="gt-work" data-interval="${n.start}-${n.end}" style="${spanStyle(axis.interval(n.start,n.end))}"></div>` : "";
  const pos = n?.stage ? axis.interval(n.stage,n.stage) : { left:axis.width, width:182 };
  const mark = n?.id ? stateMark(byId.get(n.id), byId, {motion:true}) : "";
  const point = parent ? `<strong class="gt-diamond gt-end" data-stage="${n.stage ?? ""}" title="${n.stage ? "完了段 " + n.stage : "未確定"}">◇</strong>` : "";
  return `<div class="gt-row" data-row="${esc(key)}" ${attrs} data-st="${n?.state ?? "unknown"}">
    <div class="gt-label" style="padding-left:${8+depth*12}px">${label}
      ${n?.id ? `<div class="gt-counts">${counts(n.incoming,"入")}${counts(n.outgoing,"出")}</div>` : ""}
      <strong class="gt-note"></strong></div>
    <div class="gt-track">${band}<div class="gt-extra"></div><div class="gt-cell" style="${spanStyle(pos)}">${point}<span class="gt-anchor"></span>
      <div class="gt-box ${parent ? "gt-parent" : "gt-end"}">${mark}
      ${n ? `#${n.number} ${n.id ? esc(STATES[n.state].label) : esc(n.lifecycle)}` : "集約"}
      ${n?.unknown ? `<div>${n.start ? "判明分・" : ""}未確定 ${n.unknown}件</div>` : ""}
      ${n && !n.id ? "" : '<div class="gt-agents"></div>'}</div></div></div></div>`;
}

export function table(chart, open, layout) {
  const { axis } = chart;
  const ticks = Array.from({length:axis.max}, (_,i) => `<b class="gt-tick" style="${spanStyle(axis.interval(i+1,i+1))}">段 ${i+1}</b>`);
  return `<div class="gt-scroll"><div class="gt-world" style="--track:${axis.width+182}px">
    <div class="gt-axis"><div class="gt-label">対象 · 作業帯 ━　完了 ◇</div><div class="gt-track">${ticks.join("")}<b style="left:${axis.width}px">未確定・集約</b></div></div>
    <div class="gt-spacer"></div><div class="gx gt-overlay"><div class="gx-world"></div></div>${layout.rows.map(row => rowHtml(row, chart, open)).join("")}<svg class="gt-links" aria-hidden="true"></svg></div></div>`;
}
