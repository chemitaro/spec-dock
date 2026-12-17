import { markIds } from "../_shared/orca_marks.js";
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
  if (!state) {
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
  const origin = world.getBoundingClientRect(), spots = new Map();
  for (const n of byKey.values()) {
    const el = elements.get(n.id);
    const r = measure(el.querySelector(".gt-box"), origin);
    Object.assign(n,{x1:r.x,y1:r.y,x2:r.x+r.w,y2:r.y+r.h});
    const slot = el.closest(".gt-unit").querySelector(".gt-marks");
    if (!slot || held) continue;
    const ids = markIds(slot), marks = [...slot.querySelectorAll(".orca-mark")];
    if (ids?.length !== marks.length) continue;
    // A wrapped mark has its own upper edge, independent of its row and neighbours.
    marks.forEach((m,i)=>{
      const r = measure(m,origin), id = ids[i];
      const node = {id,type:"box",x1:r.x,y1:r.y,x2:r.x+r.w,y2:r.y+r.h};
      nodes.push(node);
      spots.set(node,[{id,...r}]);
      places.set(id,{kind:"mark",node});
    });
  }
  const top = spacer.getBoundingClientRect().top-origin.top+18;
  // Membership belongs to the observed scope, even when a folded row hosts other agents.
  const members = new Set((state.byScope.get(selectedId) ?? []).flatMap(w=>w.agents.map(a=>a.id)));
  const selectedPairs = placed.pairs.filter(({parent,child})=>members.has(parent.id) || members.has(child.id));
  const model = commandModel({pairs:selectedPairs,places,layout:{nodes,width:origin.width,height:origin.height},
    spotsOf:n=>spots.get(n),rows:[{key:"unscoped",left,top,lead,width,items}],ceiling:0});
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
