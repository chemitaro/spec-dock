import { esc } from "../../core/ui.js";
import { edgeClass } from "../graph/draw.js";
import { edgePaths } from "../graph/router.js";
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
      const {stage,col} = chart.byNumber.get(id);
      if (stage) first = Math.min(first, col);
      else unknown++;
    }
  }
  // Each adjacency holds the original response objects, including parallel edges.
  const reached = new Map();
  for (const [direction,list,other] of [["入","incoming","from"],["出","outgoing","to"]]) {
    const seen = new Set([n.number]);
    for (const id of seen) for (const edge of chart.byNumber.get(id)[list]) {
      seen.add(edge[other]);
      if (!reached.has(edge)) reached.set(edge,direction);
    }
  }
  for (const [e,side] of reached) {
    const from = layout.owners.get(e.from), to = layout.owners.get(e.to);
    const a = from.n?.number !== e.from, b = to.n?.number !== e.to;
    const source = chart.byNumber.get(e.from), target = chart.byNumber.get(e.to);
    const done = source.state === "done" || (source.kind === "external" && source.lifecycle === "closed");
    const direct = e.from===n.number || e.to===n.number;
    const direction = e.to===n.number ? "入" : e.from===n.number ? "出" : side;
    const key = JSON.stringify([direction,direct,from.key,a,source.stage,source.col,to.key,b,target.stage,target.col,e.boundary,e.inherited,done]);
    if (!bundles.has(key)) bundles.set(key,{direction,direct,from,to,a,b,edges:[],done});
    bundles.get(key).edges.push(e);
  }
  const interval = n.stage && first !== Infinity ? [first,n.col] : null;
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


export function paintSelection(root, chart, layout, n, detail) {
  const world = root.querySelector(".gt-world");
  if (!world) return;
  world.classList.toggle("gt-selected",!!n);
  const layer = world.querySelector(".gt-links"), info = root.querySelector(".gt-info");
  for (const el of world.querySelectorAll(".is-poff,.is-sel")) el.classList.remove("is-poff","is-sel");
  for (const el of world.querySelectorAll("[data-highlight]")) {
    el.removeAttribute("data-highlight");
    const context = el.querySelector(".gt-context");
    if (context) context.textContent = "";
    el.querySelector(".gt-note").textContent = "";
    el.querySelector(".gt-note").removeAttribute("title");
    el.querySelector(".gt-extra").innerHTML = "";
    el.querySelector(".gt-anchor").innerHTML = "";
  }
  const expanded = info.querySelector(".gt-relations")?.open && Number(info.dataset.selection) === n?.number;
  world.querySelector(".gt-exceptions").innerHTML = "";
  layer.classList.remove("gt-tracing");
  layer.routes = [];
  for (const el of world.querySelectorAll(".gt-traced")) el.classList.remove("gt-traced");
  layer.innerHTML = "";
  if (!n) info.innerHTML = "";
  if (!n) return;
  const {bundles,highlights,interval,text} = selection(chart,layout,n);
  const elements = new Map([...world.querySelectorAll("[data-row]")].map(el => [el.dataset.row,el]));
  const own = elements.get(n.id);
  own.setAttribute("data-highlight","selected");
  own.querySelector(".gt-box").classList.add("is-sel");
  const related = new Set([n.number,...chart.desc(n.id).map(s=>s.number)]);
  for (const b of bundles) for (const e of b.edges) { related.add(e.from); related.add(e.to); }
  const downstream = n.state==="done" ? detail?.downstream_all : detail?.downstream;
  for (const side of [detail?.upstream,downstream]) if (side) {
    for (const id of [...side.direct,...side.indirect]) related.add(chart.byId.get(id)?.number);
  }
  const owners = new Set();
  for (const number of related) {
    let node = chart.byNumber.get(number);
    while (node) { owners.add(layout.owners.get(node.number)); node = chart.byNumber.get(node.parent); }
  }
  for (const row of layout.rows) if (row.key && !owners.has(row)) elements.get(row.key)?.classList.add("is-poff");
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
  const roots = new Map();
  for (const id of detail?.root_waits.scope_ids || []) {
    const number = chart.byId.get(id)?.number, row = layout.owners.get(number);
    if (!row) continue;
    if (!roots.has(row)) roots.set(row,[]);
    roots.get(row).push("#"+number);
  }
  for (const [row,ids] of roots) {
    const el = elements.get(row.key);
    if (!el.hasAttribute("data-highlight")) el.setAttribute("data-highlight","root");
    const note = el.querySelector(".gt-note");
    note.textContent = "◎大もと"+ids.length+" "+note.textContent;
    note.title = ids.join("、");
  }
  // The fixed label may elide annotations when narrowed.
  for (const row of new Set([...highlights.keys(),...roots.keys()])) {
    const el = elements.get(row.key), context = el.querySelector(".gt-context");
    if (context) {
      const note = el.querySelector(".gt-note");
      context.textContent = note.textContent+" "+(note.title || "");
    }
  }
  const routes = endpoints(chart,world,elements,bundles);
  const labels = routes.map(({bundle:b,key,reason})=>{
    const edge=b.edges[0];
    return `<button class="gt-bundle" data-bundle="${key}">${b.direction}${b.edges.length} ${boundaries[edge.boundary]} ${edge.inherited ? "継承" : "本人"} ${b.done ? "終了" : "待ち"}
      · ${b.direct ? "直接" : "間接"} ${esc(description(chart,b))} ${esc(reason)}</button>`;
  });
  const hidden = [...highlights].map(([row,h])=>[row.key,...Object.entries(h).map(([k,ids])=>
    ({direct:"直接",indirect:"間接",childrenOfPrerequisites:"完了説明"})[k]+" "+ids.map(i=>"#"+i).join("、"))].join(" ")).join("<br>");
  const html = `<button data-locate>選択へ</button> ${text}
    <details><summary>行の情報</summary>${own.querySelector(".gt-tip").innerHTML}
    <br>${hidden}<br>大もと ${[...roots.values()].flat().join("、")}</details>
    <details class="gt-relations"><summary>依存の内訳 ${bundles.length}束</summary>${labels.join("")}</details>`;
  if (info.lastHtml!==html || !info.querySelector(".gt-relations")) {
    info.dataset.selection = n.number;
    info.lastHtml = html;
    info.innerHTML = html;
    info.querySelector(".gt-relations").open = expanded;
  }
  drawRoutes(world,layer,n,routes);
  const focused = document.activeElement;
  if (focused && info.contains(focused) && focused.hasAttribute("data-bundle")) traceRoute(root,focused);
}

// Hidden endpoints retain their display column. Only unrouteable pairs use the unnumbered annex.
function endpoints(chart,world,elements,bundles) {
  const exceptions = [], slots = new Map();
  // A folded scope shares its box with descendants in the same column.
  const sharesBox = (row,col) => (row.n?.kind==="initiative" || row.n?.kind==="epic") &&
    col===(row.n.col ?? chart.axis.max);
  const collides = (row,col) => !sharesBox(row,col) && col===(row.n?.col ?? chart.axis.max);
  const routes = bundles.map((bundle,key)=>{
    const {from,to,a,b,edges} = bundle, edge = edges[0];
    const first = chart.byNumber.get(edge.from).col ?? chart.axis.max;
    const last = chart.byNumber.get(edge.to).col ?? chart.axis.max;
    const collision = (a && collides(from,first)) || (b && collides(to,last));
    const reason = from===to ? "同じ集約先" : collision ? "本人と同じ位置" : first>=last ? "順序未定" : "";
    const route = {bundle,key,reason};
    if (reason) {
      const label = (side,row)=>`<div><span class="gt-hidden" data-proxy="${key}-${side}"></span>
        ${edges.map(e=>"#"+e[side]).join("、")}（${esc(row.key)}）</div>`;
      exceptions.push(`<div class="gt-pair" data-pair="${key}">${label("from",from)}${label("to",to)}${reason}</div>`);
    } else {
      for (const [row,hidden,stage] of [[from,a,first],[to,b,last]]) {
        if (!hidden || sharesBox(row,stage)) continue;
        if (!slots.has(row)) slots.set(row,new Set());
        slots.get(row).add(stage);
      }
    }
    return {...route,first,last};
  });
  const annex = world.querySelector(".gt-exceptions");
  if (exceptions.length) annex.innerHTML = "<h4>順序未定・集約内の関係</h4>"+exceptions.join("");
  for (const [row,stages] of slots) {
    const el=elements.get(row.key);
    if (!el.hasAttribute("data-highlight")) el.setAttribute("data-highlight","endpoint");
    el.querySelector(".gt-anchor").innerHTML = [...stages].map(i=>
      `<span class="gt-hidden" data-proxy="${i}" style="left:${chart.axis.center(i)-10}px"></span>`).join("");
  }
  for (const r of routes) {
    const {from,to,a,b}=r.bundle;
    const end = (row,hidden,stage,side)=>r.reason ? annex.querySelector(`[data-proxy="${r.key}-${side}"]`) :
      elements.get(row.key).querySelector(hidden && !sharesBox(row,stage) ? `[data-proxy="${stage}"]` : ".gt-end");
    r.start=end(from,a,r.first,"from");
    r.finish=end(to,b,r.last,"to");
  }
  return routes;
}

function drawRoutes(world,layer,n,routes) {
  const origin=world.getBoundingClientRect(), exits=new Map(), upper=new Map(), lower=new Map();
  const path={upDirect:new Set(n.incoming.map(e=>e.from)),downDirect:new Set(n.outgoing.map(e=>e.to)),related:new Set()};
  function port(map,element) {
    if (!map.has(element)) map.set(element,{rect:element.getBoundingClientRect(),count:0});
    const group=map.get(element);
    return {group,index:group.count++};
  }
  for (const r of routes) {
    for (const e of r.bundle.edges) { path.related.add(e.from); path.related.add(e.to); }
    r.exit=port(exits,r.start);
    r.sign=r.finish.getBoundingClientRect().top>=r.exit.group.rect.bottom ? 1 : -1;
    r.entry=port(r.sign===1 ? upper : lower,r.finish);
  }
  const spread = ({group,index},space,step)=>(index-(group.count-1)/2)*Math.min(step,space/Math.max(1,group.count-1));
  layer.innerHTML = routes.sort((a,b)=>Number(a.bundle.direct)-Number(b.bundle.direct)).map(r=>{
    const {sign,exit,entry,bundle,key} = r, a=exit.group.rect, b=entry.group.rect;
    const x=a.right-origin.left, y=a.top-origin.top+a.height/2+spread(exit,10,3);
    const tx=b.left-origin.left+b.width/2+spread(entry,b.width-10,8);
    const ty=(sign>0 ? b.top : b.bottom)-origin.top;
    // Rotate into the shared router's right-facing frame and back.
    const points=[{x:sign*y,y:-sign*x},{x:sign*y,y:-sign*tx},{x:sign*ty,y:-sign*tx}];
    const pairs=bundle.edges.map(e=>[e.from,e.to]);
    const cls=edgeClass({sel:n.number,path},{done:bundle.done,pairs});
    return `<g class="gt-link e ${cls}" data-route="${key}" data-pairs="${pairs.map(p=>p.join("→")).join(",")}" data-direction="${bundle.direction}" transform="rotate(${sign*90})">
      <title>${esc(descriptionForRoute(bundle))}</title>${edgePaths(points)}</g>`;
  }).join("");
  layer.routes=routes;
}

function descriptionForRoute(bundle) {
  return bundle.edges.map(e=>`#${e.from} → #${e.to}（宣言 #${e.declaredBy}）`).join("、");
}

export function traceRoute(root,button,move=false) {
  const layer=root.querySelector(".gt-links");
  if (!layer) return;
  for (const el of root.querySelectorAll(".gt-traced")) el.classList.remove("gt-traced");
  layer.classList.toggle("gt-tracing",!!button);
  if (!button) return;
  const key=button.dataset.bundle, route=layer.routes?.find(r=>String(r.key)===key);
  if (!route) return;
  const line=layer.querySelector(`[data-route="${key}"]`);
  layer.append(line);
  for (const el of [line,route.start,route.finish]) el.classList.add("gt-traced");
  if (move) route.start.scrollIntoView({block:"center",inline:"center"});
}
