import { bandRowHeight, commandModel, commandPairs, placeAgents } from "../graph/command.js";
import { layersHtml, orderOf, paintBandMarks } from "../graph/command_view.js";
import { unscopedItems } from "../graph/unscoped.js";
import { placements } from "./agents.js";

function measure(el, origin) {
  const r = el.getBoundingClientRect();
  return {x:r.left-origin.left, y:r.top-origin.top, w:r.width, h:r.height};
}

export function paintCommands(root, ctx, layout, live, motion, selectedId) {
  const world = root.querySelector(".gt-world");
  if (!world) return;
  const host = world.querySelector(".gx-world"), spacer = world.querySelector(".gt-spacer");
  const doc = ctx.orca?.commandSummary?.();
  const state = doc && (live && doc === ctx.orca.summary() ? live : placements(ctx.data,doc,layout));
  const held = state && ctx.orca.status() !== "ok";
  const history = root.querySelector(".gt-history");
  history.textContent = held ? "前回の観測（指揮のみ）" : "";
  if (!state || state.failed) {
    host.innerHTML = "";
    host.lastLayers = null;
    spacer.style.height = "0px";
    motion.watch(null);
    return;
  }
  const { structure, summary, assigned } = state;
  const pairs = commandPairs(summary);
  const elements = new Map([...world.querySelectorAll("[data-row]")].map(el=>[el.dataset.row,el]));
  const nodes = [...new Set([...assigned.values()].filter(Boolean))].map(id=>({id,type:"box"}));
  const byKey = new Map(nodes.map(n=>[n.id,n]));
  const placed = placeAgents(pairs,{structure,summary,layout:{nodes}});
  // All endpoints, including hidden descendants and out-of-range agents, share the count's owner.
  for (const pair of pairs) for (const ref of [pair.parent,pair.child]) {
    const node = byKey.get(assigned.get(ref.worktree));
    if (node) placed.places.set(ref.id,{kind:"mark",node});
  }
  const used = new Set([...assigned].filter(([,key])=>key).map(([w])=>w.path));
  const git = structure.worktrees;
  const free = {...structure, worktrees:{...git,items:git.items.filter(i=>!used.has(i?.path?.replace?.(/\/+$/,"")))}};
  const {items,places} = unscopedItems({...placed,structure:free,summary,orderOf:orderOf(ctx.orca.marks())});
  const lead = held ? "Unscoped · 前回の観測" : "Unscoped";
  const left = world.querySelector(".gt-label").getBoundingClientRect().width + 8;
  const width = Math.max(300,world.clientWidth-left-16);
  const height = items.length ? bandRowHeight(items,{lead,width})+32 : 0;
  spacer.style.height = String(height)+"px";
  const origin = world.getBoundingClientRect(), spots = new Map(), dots = new Map();
  for (const n of byKey.values()) {
    const el = elements.get(n.id);
    const r = measure(el.querySelector(".gt-end"), origin);
    Object.assign(n,{x1:r.x,y1:r.y,x2:r.x+r.w,y2:r.y+r.h});
    if (held) continue;
    for (const dot of el.querySelectorAll(".gt-dot")) {
      const r = measure(dot,origin), id = dot.dataset.agentId;
      const node = {id,type:"box",x1:r.x,y1:r.y,x2:r.x+r.w,y2:r.y+r.h};
      nodes.push(node);
      dots.set(id,{x:r.x+r.w/2,y:r.y});
      spots.set(node,[{id,...r}]);
      places.set(id,{kind:"mark",node});
    }
  }
  const top = spacer.getBoundingClientRect().top-origin.top+18;
  // Membership belongs to the observed scope, even when a folded row hosts other agents.
  const members = new Set((state.byScope.get(selectedId) ?? []).flatMap(w=>w.agents.map(a=>a.id)));
  const selectedPairs = placed.pairs.filter(({parent,child})=>members.has(parent.id) || members.has(child.id));
  const model = commandModel({pairs:selectedPairs,places,layout:{nodes,width:origin.width,height:origin.height},
    spotsOf:n=>spots.get(n),rows:[{key:"unscoped",left,top,lead,width,items}],ceiling:0});
  const axis = world.querySelector(".gt-axis");
  const ceiling = axis.getBoundingClientRect().bottom-origin.top;
  const scroll = root.querySelector(".gt-scroll");
  const visibleLeft = axis.querySelector(".gt-label").getBoundingClientRect().right-origin.left;
  const visibleRight = scroll.getBoundingClientRect().left-origin.left+scroll.clientWidth;
  connectDots(model.links,dots,origin.width,ceiling,visibleLeft,visibleRight);
  const html = layersHtml(model);
  const next = html.cmd + html.top + html.band;
  const changed = host.lastLayers !== next;
  if (changed) {
    host.lastLayers = next;
    host.innerHTML = next;
  }
  // The band skeleton does not encode activity. Cache rendered marks by slot instead.
  paintBandMarks(host.querySelector(".gx-band"),model,ctx.orca.marks(),host.markCache ??= new WeakMap());
  if (changed) motion.watch(host);
}

// Keep the graph model for membership, Unscoped and retained observations.
// Only live dot-to-dot curves have the Gantt's fixed rise and column spacing.
function connectDots(links, dots, width, ceiling, visibleLeft, visibleRight) {
  const families = new Map();
  for (const link of links) {
    const a = dots.get(link.parent), b = dots.get(link.child);
    if (!a || !b) continue;
    const top = Math.min(a.y,b.y);
    // Keep the arc below the sticky axis when both endpoints are visible.
    const limit = top>=ceiling-1 ? ceiling : 0;
    const y = a.y===b.y && top-limit<5 ? top+12 : Math.max(limit,top-(Math.abs(a.y-b.y)<60 ? 22 : 34));
    link.from = a;
    link.to = b;
    link.d = `M ${a.x} ${a.y} C ${a.x} ${y} ${b.x} ${y} ${b.x} ${b.y}`;
    if (!families.has(link.parent)) families.set(link.parent,new Map());
    const columns = families.get(link.parent);
    if (!columns.has(b.x)) columns.set(b.x,[]);
    columns.get(b.x).push({link,a,b,y});
  }
  for (const columns of families.values()) for (const group of columns.values()) {
    if (group.length===1 && Math.abs(group[0].a.x-group[0].b.x)>=0.01) continue;
    group.sort((a,b)=>a.link.child<b.link.child ? -1 : 1);
    group.forEach(({link,a,b,y},i)=>{
      const lo = Math.min(a.x,b.x), hi = Math.max(a.x,b.x);
      // If both dots are visible, keep the entire Bezier hull inside the exposed track.
      const visible = lo>=visibleLeft && hi<=visibleRight;
      const left = lo-(visible ? visibleLeft : 0), right = (visible ? visibleRight : width)-hi;
      const both = Math.min(left,right)>=20;
      const sign = (right>=left ? 1 : -1)*(both && i%2 ? -1 : 1);
      const room = sign>0 ? right : left;
      const rank = both ? Math.floor(i/2) : i;
      const count = both ? Math.ceil(group.length/2) : group.length;
      const shift = sign*Math.min(22+rank*10,room*(rank+1)/(count+1));
      link.d = `M ${a.x} ${a.y} C ${a.x+shift} ${y} ${b.x+shift} ${y} ${b.x} ${b.y}`;
    });
  }
}
