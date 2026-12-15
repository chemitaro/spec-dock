import { esc } from "../../core/ui.js";
import { boundaries } from "./data.js";

export function indexEdges(chart) {
  for (const n of chart.nodes) { n.incoming = []; n.outgoing = []; }
  for (const e of chart.edges) {
    chart.byNumber.get(e.from).outgoing.push(e);
    chart.byNumber.get(e.to).incoming.push(e);
  }
  for (const f of chart.focus) chart.byNumber.get(f.number).focus = f;
}

export function counts(list, direction) {
  const parts = Object.entries(boundaries).map(([key,name]) => {
    const edges = list.filter(e => e.boundary === key);
    return edges.length ? `${name}${edges.length}（継承${edges.filter(e=>e.inherited).length}）` : "";
  }).filter(Boolean);
  return `<span>${direction} ${list.length} ${parts.join(" ")}</span>`;
}

export function selection(chart, layout, n) {
  const bundles = new Map(), highlights = new Map();
  const { direct, indirect, childrenOfPrerequisites } = n.focus;
  let first = Infinity, unknown = 0;
  for (const [kind, ids] of Object.entries({direct, indirect, childrenOfPrerequisites})) {
    for (const id of ids) {
      const row = layout.owners.get(id);
      if (!highlights.has(row)) highlights.set(row, { direct:[], indirect:[], childrenOfPrerequisites:[] });
      highlights.get(row)[kind].push(id);
      if (kind === "childrenOfPrerequisites") continue;
      const stage = chart.byNumber.get(id).stage;
      if (stage) first = Math.min(first, stage);
      else unknown++;
    }
  }
  for (const [direction, list] of [["入", n.incoming], ["出", n.outgoing]]) for (const e of list) {
    const from = layout.owners.get(e.from), to = layout.owners.get(e.to);
    const a = from.n?.number !== e.from, b = to.n?.number !== e.to;
    const key = JSON.stringify([direction,from.key,a,to.key,b,e.boundary,e.inherited]);
    if (!bundles.has(key)) bundles.set(key,{direction,from,to,a,b,edges:[],done:true});
    const bundle = bundles.get(key), source = chart.byNumber.get(e.from);
    bundle.edges.push(e);
    bundle.done &&= source.state === "done" || (source.kind === "external" && source.lifecycle === "closed");
  }
  const interval = n.stage && first !== Infinity ? [first,n.stage] : null;
  const reason = !n.stage ? "本人未確定" : !interval ? "確定前提なし" : unknown ? `判明分（未確定${unknown}件）` : "";
  const text = `#${n.number} 前提 直接${direct.length}・間接${indirect.length}・合計${direct.length+indirect.length} ${reason}`;
  return { bundles:[...bundles.values()], highlights, interval, text };
}

function description(chart, bundle) {
  const {direction, edges} = bundle;
  const endpoint = id => `${chart.byNumber.get(id).kind} #${id}`;
  return `${direction} ${boundaries[edges[0].boundary]} ${edges[0].inherited ? "継承" : "本人"} ×${edges.length}　`
    + edges.map(e => `${endpoint(e.from)} → ${endpoint(e.to)}（宣言 #${e.declaredBy}）`).join("、");
}

// Run in the gutters between stage columns, turning above or below the endpoint boxes.
export function paintSelection(root, chart, layout, n) {
  const world = root.querySelector(".gt-world");
  if (!world) return;
  const layer = world.querySelector(".gt-links"), info = root.querySelector(".gt-info");
  for (const el of world.querySelectorAll("[data-highlight]")) {
    el.removeAttribute("data-highlight");
    el.querySelector(".gt-note").textContent = "";
    el.querySelector(".gt-extra").innerHTML = "";
    el.querySelector(".gt-anchor").innerHTML = "";
  }
  const expanded = info.querySelector("details")?.open && Number(info.dataset.number) === n?.number;
  layer.innerHTML = info.innerHTML = "";
  if (!n) return;
  const {bundles,highlights,interval,text} = selection(chart,layout,n);
  const elements = new Map([...world.querySelectorAll("[data-row]")].map(el => [el.dataset.row,el]));
  const own = elements.get(n.id);
  own.setAttribute("data-highlight","selected");
  if (interval) {
    const {left,width} = chart.axis.interval(...interval);
    own.querySelector(".gt-extra").innerHTML = `<div class="gt-prereq" data-interval="${interval.join("-")}" style="left:${left}px;width:${width}px"></div>`;
  }
  for (const [row,h] of highlights) {
    const el = elements.get(row.key);
    if (el !== own) el.setAttribute("data-highlight",h.direct.length ? "direct" : h.indirect.length ? "indirect" : "child");
    el.querySelector(".gt-note").textContent = [
      h.direct.length && `直接${h.direct.length}`, h.indirect.length && `間接${h.indirect.length}`,
      h.childrenOfPrerequisites.length && `完了説明 ${h.childrenOfPrerequisites.map(i=>"#"+i).join("、")}`,
    ].filter(Boolean).join(" · ");
  }
  for (const bundle of bundles) for (const [row,hidden] of [[bundle.from,bundle.a],[bundle.to,bundle.b]]) {
    if (!hidden) continue;
    const target = elements.get(row.key);
    if (!target.hasAttribute("data-highlight")) target.setAttribute("data-highlight", "endpoint");
    target.querySelector(".gt-anchor").innerHTML = '<span class="gt-hidden">◆</span>';
  }
  const descriptions = bundles.map(b => esc(description(chart,b)));
  // Keep labels in normal flow even when many arrows terminate at the same point.
  const labels = bundles.map(b => {
    const edge = b.edges[0];
    const peer = b.direction === "入" ? b.from : b.to;
    return `<span class="gt-bundle">${b.direction}${b.edges.length} ${boundaries[edge.boundary]} ${edge.inherited ? "継承" : "本人"} ${b.done ? "終了" : "待ち"} · ${esc(peer.n ? "#"+peer.n.number : peer.key)}</span>`;
  });
  info.dataset.number = n.number;
  info.innerHTML = `${text} ${labels.join(" ")} <details><summary>依存の内訳 ${bundles.length}束</summary>${descriptions.join("<br>")}</details>`;
  info.querySelector("details").open = expanded;
  const origin = world.getBoundingClientRect();
  function point(row, hidden, side) {
    const el = elements.get(row.key);
    const r = el.querySelector(hidden ? ".gt-hidden" : ".gt-end").getBoundingClientRect();
    const box = el.querySelector(".gt-box").getBoundingClientRect();
    const above = hidden || row.n?.summary;
    if (above) side = -1;
    return {side, x:r.left-origin.left+r.width/2, y:(side > 0 ? r.bottom : r.top)-origin.top,
      turn:(above ? r.top-9 : side > 0 ? box.bottom+12 : box.top-12)-origin.top, gutter:box.right-origin.left+6};
  }
  const lanes = new Map();
  for (const b of bundles) {
    const key = JSON.stringify([b.from.key,b.a,b.to.key,b.b]);
    b.routeKey = key;
    b.lane = lanes.get(key) ?? 0;
    lanes.set(key, b.lane + 1);
  }
  layer.innerHTML = bundles.map((b,i) => {
    const side = elements.get(b.from.key).getBoundingClientRect().top <= elements.get(b.to.key).getBoundingClientRect().top ? 1 : -1;
    const a = point(b.from,b.a,side), z = point(b.to,b.b,-side);
    const count = lanes.get(b.routeKey);
    const offset = (b.lane - (count-1)/2) * Math.min(5, 9/Math.max(1,count-1));
    a.gutter += offset;
    a.turn += offset;
    z.turn += offset;
    const path = `M${a.x},${a.y} V${a.turn} H${a.gutter} V${z.turn} H${z.x} V${z.y}`;
    const pairs = b.edges.map(e=>`${e.from}→${e.to}`).join(",");
    return `<g class="gt-link" data-pairs="${pairs}" data-direction="${b.direction}"><title>${descriptions[i]}</title>
      <path d="${path}" fill="none" stroke="currentColor" stroke-width="3" ${b.done ? 'stroke-dasharray="4 3"' : ""}/>
      <path d="M${z.x},${z.y} l-5,${z.side*9} h10 Z" fill="currentColor"/>
      </g>`;
  }).join("");
}
