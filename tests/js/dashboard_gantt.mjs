import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, hooks, install, json, settle } from "./fake_dom.mjs";

const examples = JSON.parse(readFileSync(0, "utf8"));
const { band } = examples;
const load = path => import(pathToFileURL(process.argv[2] + "/" + path).href);
const requests = [];
const page = install({ fetch: url => new Promise((resolve, reject) => requests.push({ url, resolve, reject })) });
const { parseRoute } = await load("core/route.js");
const { repository } = band.structure;
const route = parseRoute(`/r/${repository}/gantt?embed=1`);
assert.equal(route.view, "gantt");
assert.equal(route.embed, true);
assert.equal(parseRoute("/gantt").view, "overview");
assert.equal(parseRoute(`/r/${repository}/`).view, "graph");
const { gantt } = (await load("views/index.js")).VIEWS;
const root = new Element("main");
const ctx = { href:x=>x, repository, route, data: band.structure, current: () => ctx };
const render = () => gantt.render(root, ctx);
const tick = async () => { await settle(2); page.flushFrames(); };
const click = async selector => { root.querySelector(selector).dispatch("click"); await tick(); };
const range = value => click(`[data-range="${value}"]`);
const answer = async (body, status) => { requests.at(-1).resolve(json(body, status)); await tick(); };
render();
render();
assert.equal(requests.length, 1);
assert.equal(requests[0].url, `/api/v1/r/${repository}/gantt?range=now`);
await range("next");
await range("now");
assert.equal(requests.length, 3);
const empty = { ...band.now, gantt: { range: "now", nodes: [], edges: [], focus: [] } };
await answer(empty);
requests[0].resolve(json(band.now));
requests[1].reject(new Error("late"));
await tick();
assert.match(root.textContent, /対象なし/);
assert.equal(root.querySelector("[data-help]")?.textContent,"?");
assert.equal(root.querySelectorAll(".gt-legend").length,0);
await click("[data-help]");
assert.equal(root.querySelectorAll(".gt-sample").length,4);
assert.equal(root.querySelectorAll(".gt-help [data-mark]").length,6);
assert.match(root.querySelector(".gt-help").textContent,/許可待ち.*入力待ち/);
root.dispatch("keydown",{key:"Escape"});
assert.equal(root.querySelector("[data-help]").getAttribute("aria-expanded"),"false");
assert.equal(root.querySelectorAll("[data-act=\"range\"]").length,6);
for (const bad of [null, { ...band.now, notices:[null] }, { ...band.now, revision: "old" }, band.next, ...[
  c => c.nodes.push({id:null,kind:"missing",number:999,title:"",parent:null,stage:null,lifecycle:"missing",diagnostics:[],state:'x" data-extra="bad'}),
  c => c.nodes.push(c.nodes[0]), c => c.nodes[0].id = "bad", c => c.nodes[0].readiness.in_progress = 1,
  c => c.edges.push({from: 99, to: 2}), c => c.focus[0].direct.push(999),
].map(mutate => { const doc = structuredClone(band.now); mutate(doc.gantt); return doc; })]) {
  await range("all");
  await range("now");
  await answer(bad);
  assert.ok(root.querySelector("[data-retry]"));
  assert.match(root.textContent, bad?.revision === "old" ? /同期待ち/ : /形式/);
}
for (const code of [404, 503, 0]) {
  await click("[data-retry]");
  if (code) await answer({}, code);
  else { requests.at(-1).reject(Error("<img>")); await tick(); }
  assert.ok(root.querySelector("[data-retry]"));
  assert.equal(root.querySelector("img"), null);
}
await click("[data-retry]");
await answer({ ...empty, snapshot: { ...empty.snapshot, stale: true } });
assert.match(root.textContent, /古い/);
await range("next");
gantt.dispose();
render();
requests.at(-2).resolve(json(band.next));
await tick();
assert.match(root.textContent, /読込/);
await answer(band.now);
assert.match(root.textContent, /Scope 1/);
gantt.dispose();

async function show(example, span = "now") {
  gantt.dispose();
  ctx.data = example.structure;
  render();
  if (span !== "now") await range(span);
  await answer(example[span]);
  assert.equal(root.querySelector("[data-retry]"), null, root.textContent);
}
function leafStages(nodes) {
  const parents = new Set(nodes.map(n=>n.parent));
  return [...new Set(nodes.filter(n=>n.id && n.stage && !parents.has(n.number)).map(n=>n.stage))].sort((a,b)=>a-b);
}
const rows = () => root.querySelectorAll("[data-number]").map(el => Number(el.dataset.number));
const outside = structuredClone(band);
const boundary = { id:null, title:"", parent:null, stage:null };
outside.now.gantt.nodes.push(
  { ...boundary, number:999, kind:"missing", lifecycle:"unknown", diagnostics:[{code:"DEPENDENCY_NOT_IN_SNAPSHOT", cause:999}] },
  { ...boundary, number:998, kind:"external", lifecycle:"open", diagnostics:[] },
  { ...boundary, number:997, kind:"external", lifecycle:"closed", diagnostics:[{code:"A", cause:1}, {code:"B", cause:2}] },
);
for (const from of [997,997,998,999]) outside.now.gantt.edges.push({
  from,to:3,declaredBy:3,inherited:false,boundary:from===999?"missing":"external"
});
await show(outside);
await click("[data-expand]");
assert.equal(root.querySelector('[data-number="3"] .gt-counts').textContent,"←2 →0");
assert.match(root.querySelector('[data-number="3"] .gt-tip').textContent,/入 4/);
const outsideStatus = number => root.querySelector(`[data-row="outside-${number}"]`).querySelector(".gt-tip").querySelector("div").textContent;
assert.equal(outsideStatus(999), "unknown · DEPENDENCY_NOT_IN_SNAPSHOT #999");
assert.equal(outsideStatus(998), "open");
assert.equal(outsideStatus(997), "closed · A #1、B #2");
await show(band);
assert.deepEqual(rows(), [1]);
await click("[data-expand]");
assert.deepEqual(rows(), [1,2,3]);
assert.deepEqual(root.querySelectorAll(".gt-frame").map(el => el.dataset.interval), ["1-1","1-1"]);
assert.equal(root.querySelectorAll(".gt-work").length,0);
assert.equal(root.querySelectorAll(".gt-diamond").length,0);
assert.equal(root.querySelectorAll(".gx-box").length,3);
assert.deepEqual(root.querySelectorAll(".gt-tick").map(el=>el.textContent),["1","未定"]);
assert.doesNotMatch(root.textContent,/◇/);
assert.match(root.querySelector('[data-number="1"] .gt-tip').textContent,/表示列 1.*作業 1〜1.*完了位置 3/);
await show(examples.successor,"all");
await click("[data-expand]");
const displayed = n=>root.querySelector(`[data-number="${n}"]`).dataset.stage;
assert.deepEqual([1,2,3,4,5].map(displayed),["1","1","1","2","1"]);
assert.match(root.querySelector('[data-number="5"]').textContent,/未詳細/);
assert.match(root.textContent,/未所属/);
await click('[data-number="4"]');
assert.equal(root.querySelector(".gt-prereq").dataset.interval,"1-2");
assert.equal(root.querySelector(".gt-link").dataset.pairs,"1→4");
assert.equal(displayed(8),"");
const mixed = structuredClone(examples.successor);
const changeStage = (n,value)=>mixed.all.gantt.nodes.find(node=>node.number===n).stage=value;
changeStage(5,2); // Another branch uses an intermediate stage.
await show(mixed,"all");
await click("[data-expand]");
assert.equal(displayed(4),"3");
changeStage(5,null);
changeStage(7,null);
await show(mixed,"all");
await click("[data-expand]");
assert.equal(displayed(7),"");
assert.equal(root.querySelector('[data-number="7"] .gt-frame').dataset.interval,"2-3");
changeStage(5,1);
await show(mixed,"all");
await click("[data-expand]");
assert.equal(displayed(7),"2");
assert.match(root.querySelector('[data-number="7"]').textContent,/完了位置 未定/);
await click('[data-number="7"]');
assert.equal(root.querySelector(".gt-prereq"),null);
const unknown = structuredClone(band);
for (const n of unknown.now.gantt.nodes) n.stage=null;
await show(unknown);
assert.deepEqual(root.querySelectorAll(".gt-tick").map(el=>el.textContent),["未定"]);
assert.match(root.textContent,/判明分・未定1件/);
const filtered = structuredClone(band);
filtered.now.gantt.nodes.pop();
filtered.now.gantt.focus.pop();
filtered.now.gantt.nodes[0].stage=2;
filtered.now.gantt.nodes[1].stage=1;
for (const f of filtered.now.gantt.focus) f.indirect=f.childrenOfPrerequisites=f.number===1?[2]:[];
await show(filtered);
await click("[data-expand]");
assert.match(root.querySelector('[data-number="2"]').textContent,/子は範囲外/);
assert.equal(displayed(2),"1");
await show(examples.siblings, "all");
await click("[data-expand]");
assert.deepEqual(rows(), [1,6,4,5,2,3]);
await click('[data-toggle="1"]');
assert.deepEqual(rows(), [1]);
await click('[data-toggle="1"]');
assert.deepEqual(rows(), [1,6,4,5,2,3]);
for (const ex of [examples.next, examples.parents]) for (const span of ["all","now","next"]) {
  await show(ex, span);
  await click("[data-expand]");
  if (ex===examples.parents) {
    checkProgress(95,"1/1");
    assert.ok(!root.querySelector('[data-number="95"] .gt-area [data-st="ready"]'));
    assert.ok(root.querySelector('[data-number="98"] .gt-tip').textContent.includes("#98"));
  }
  assert.deepEqual(rows().sort((a,b)=>a-b), ex[span].gantt.nodes.filter(n=>n.id).map(n=>n.number));
  assert.equal(root.querySelectorAll(".gt-tick").length-1, leafStages(ex[span].gantt.nodes).length);
}
const { scale } = await load("views/gantt/rows.js");
assert.deepEqual(scale(3, i => i * 100).interval(2,3), {left:100, width:500});
assert.equal(scale(3, i => i * 100).center(3),450);
await show(examples.counts, "all");
await click("[data-expand]");
assert.match(root.textContent, /残り1 完了1 取りやめ1 不明2/);
assert.doesNotMatch(root.textContent, /閉じ待ち/);
assert.match(root.querySelector('[data-number="3"]').textContent, /作業中 はい/);
assert.match(root.querySelector('[data-number="4"]').textContent, /作業中 いいえ/);
assert.equal(root.querySelector("img"), null);
await click('[data-group="epic-00002:done"]');
assert.ok(!rows().includes(4) && !rows().includes(5));
await click('[data-group="epic-00002:done"]');
assert.equal(rows().length, 7);
await show(examples.progress,"all");
await click("[data-expand]");
function checkProgress(number,fraction,closing=false) {
  const label=root.querySelector(`[data-number="${number}"] .gt-name`);
  assert.equal(label.querySelectorAll(".gt-ring").length,1);
  assert.equal(label.querySelector(".gt-fraction").textContent,fraction);
  assert.ok(label.getAttribute("aria-label").includes(fraction));
  const [done,total]=fraction.split("/").map(Number);
  assert.equal(label.querySelector(".gt-ring").getAttribute("width"),"12");
  if(total) assert.equal(label.querySelector(".gt-arc").getAttribute("stroke-dasharray"),`${done/total} 1`);
  else assert.ok(label.querySelector(".gt-empty"));
  assert.equal(label.querySelectorAll(".gt-closing").length,Number(closing));
  if (closing) assert.equal(label.querySelector(".gt-closing").textContent,"閉じ待ち");
}
checkProgress(10,"2/2");
checkProgress(11,"2/2",true);
checkProgress(14,"0/0");
checkProgress(21,"2/2");
checkProgress(30,"2/2",true);
checkProgress(40,"3/4");
checkProgress(41,"3/4");
assert.equal(root.querySelectorAll(".gt-ring").length,14);
assert.equal(root.querySelectorAll(".gt-closing").length,2);
assert.equal(root.querySelectorAll(".gt-body .sbar").length,0);
await click('[data-toggle="11"]');
checkProgress(11,"2/2",true);
await show(examples.progress,"next");
await click("[data-expand]");
checkProgress(41,"3/4");
const parentRow = n=>root.querySelector(`[data-number="${n}"]`);
assert.equal(parentRow(41).querySelectorAll(".gt-area path").length,1);
assert.equal(parentRow(41).querySelector(".gt-area path").dataset.st,"doing");
const three=structuredClone(examples.counts);
three.structure.scopes=three.structure.scopes.filter(n=>n.number<=5);
three.structure.scopes.find(s=>s.number===2).children=["iss-00003","iss-00004","iss-00005"];
for(const span of ["all","next"]) {
  const g=three[span].gantt;
  g.nodes=g.nodes.filter(n=>n.number<=5);
  g.nodes.find(n=>n.number===2).summary.counts.unknown=0;
  g.focus=g.focus.filter(f=>f.number<=5);
  for(const f of g.focus) for(const key of ["indirect","childrenOfPrerequisites"]) f[key]=f[key].filter(n=>n<=5);
  await show(three,span);
  checkProgress(1,"2/3");
  assert.deepEqual(parentRow(1).querySelectorAll(".gt-area path").map(p=>p.dataset.st),
    span==="all" ? ["done","doing"] : ["doing"]);
}
await show(filtered);
assert.ok(parentRow(1).querySelector(".gt-band.gt-empty"));
checkProgress(1,"0/1");

// Real paired documents, with controlled stage and state distributions.
const distribution=structuredClone(examples.join);
function setIssue(ex,number,stage,state) {
  Object.assign(ex.all.gantt.nodes.find(n=>n.number===number),{stage,state});
  ex.structure.scopes.find(s=>s.number===number).state=state;
}
for(const [i,st] of ["doing","blocked","blocked","blocked","blocked"].entries())
  setIssue(distribution,i+3,i<3?1:2,st);
await show(distribution,"all");
const areas=()=>parentRow(1).querySelectorAll(".gt-area path").map(p=>[p.dataset.st,p.getAttribute("d")]);
const foldedAreas=areas();
assert.deepEqual(foldedAreas.map(([st])=>st),["doing","blocked"]);
assert.match(foldedAreas[1][1],/L32 4.667 C44 4.667 44 0 56 0/);
await click("[data-expand]");
assert.deepEqual(areas(),foldedAreas);
for (const [i,st] of ["done","doing","ready","blocked","unknown"].entries())
  setIssue(distribution,i+3,i<3?1:2,st);
await show(distribution,"all");
assert.match(areas()[3][1],/^M0 14 L32 14 /);
const crowded=structuredClone(examples.join);
const wire=crowded.all.gantt, scopes=crowded.structure.scopes;
function cloneScope(source,number,parent) {
  const n=structuredClone(wire.nodes.find(v=>v.number===source));
  const scope=structuredClone(scopes.find(s=>s.number===source));
  const id=n.id.split("-")[0]+"-"+String(number).padStart(5,"0");
  Object.assign(n,{number,id,parent});
  Object.assign(n.readiness,{number,scope_id:id});
  Object.assign(scope,{number,id,parent_id:scopes.find(s=>s.number===parent).id});
  if (n.summary) {
    n.summary.counts={open:0,completed:0,"not-planned":0,unknown:0};
    n.summary.empty=true;
  }
  const summary=wire.nodes.find(v=>v.number===parent).summary;
  summary.counts.open++;
  summary.empty=false;
  scopes.push(scope);
  wire.nodes.push(n);
  wire.focus.push({number,direct:[],indirect:[],childrenOfPrerequisites:[]});
}
cloneScope(2,103,1);
for(let i=8;i<=102;i++) cloneScope(3,i,103);
for(let i=3;i<=102;i++) setIssue(crowded,i,1,["doing","ready","blocked","unknown"][i-3] ?? "done");
await show(crowded,"all");
checkProgress(1,"96/100");
assert.deepEqual(areas().map(([st,d])=>[st,d.split(" ")[1]]),
  [["done","0"],["doing","6"],["ready","8"],["blocked","10"],["unknown","12"]]);
assert.deepEqual(parentRow(1).querySelectorAll(".gt-arc").map(c=>c.getAttribute("stroke-dasharray")),
  ["0.96 1","0.01 1","0.01 1","0.01 1","0.01 1"]);
// Empty Epics keep the leading and intermediate leaf columns on the axis.
for (const [number,stage] of [[104,1],[105,3],[106,4]]) {
  cloneScope(2,number,1);
  wire.nodes.at(-1).stage=stage;
}
for(let i=3;i<=102;i++) setIssue(crowded,i,i<6?2:5,i===6?"doing":"done");
await show(crowded,"all");
assert.deepEqual(areas().map(([st])=>st),["done","doing"]);
assert.equal(areas()[1][1],"M0 14 L176 14 C188 14 188 12 200 12 L232 12 V14 H0 Z");
assert.equal(parentRow(1).querySelector(".gt-rim").getAttribute("stroke-width"),"1.5");
for(const parent of ["epic-00002","init-99999","iss-00003",null]) {
  const broken=structuredClone(band);
  broken.structure.scopes.find(s=>s.number===2).parent_id=parent;
  broken.now.gantt.nodes.find(n=>n.number===2).parent=null;
  const summary=broken.now.gantt.nodes.find(n=>n.number===1).summary;
  summary.counts.open=0;
  summary.empty=true;
  await show(broken);
  checkProgress(1,"0/0");
  checkProgress(2,"0/1");
}
await show(examples.join);
await click("[data-expand]");
const lines = () => root.querySelectorAll(".gt-link");
assert.equal(lines().length, 0);
await click('[data-column="2"]');
assert.equal(root.querySelector(".gt-col-shade")?.dataset.colKey,"2");
root.querySelector('[data-number="6"] .gt-track').dispatch("click",{clientX:49});
await tick();
assert.equal(root.querySelector(".gt-row-shade")?.dataset.rowKey,"iss-00006");
assert.equal(root.querySelector(".gt-col-shade")?.dataset.colKey,"2");
assert.equal(lines().length,0);
await click('[data-number="6"]');
assert.equal(lines().length, 5);
assert.equal(root.querySelectorAll(".gt-link.is-p1 .ah").length,3);
assert.equal(root.querySelectorAll(".gt-link.is-p2 .ln").length,2);
assert.match(requests.at(-1).url,/scopes\/iss-00006/);
const firstRead = requests.length;
assert.equal(root.querySelector(".sd-pn"),null);
await click("[data-locate]");
assert.equal(root.querySelector(".sd-pn"),null);
await answer({...examples.join.structure,scope:{id:"iss-00006",number:6},revision:"stale"});
assert.equal(root.querySelector(".sd-pn"),null);
await click('[data-number="6"] .gt-box');
assert.equal(root.querySelector(".gt-col-shade"),null);
assert.ok(root.querySelector("[data-detail-retry]"));
assert.equal(requests.length,firstRead);
assert.equal(lines().length,5);
await click("[data-detail-retry]");
const lateDetail=requests.at(-1);
assert.match(root.textContent, /直接2・間接1・合計3/);
assert.equal(root.querySelector(".gt-prereq").dataset.interval, "1-3");
assert.deepEqual(lines().map(l => l.dataset.pairs).sort(), ["3→4","3→5","4→6","5→6","6→7"]);
root.querySelector('[data-number="4"]').dispatch("keydown", {key:"Enter"});
await tick();
assert.equal(lines().length,3);
lateDetail.reject(Error("late"));
await tick();
assert.equal(root.querySelector("[data-detail-retry]"),null);
root.dispatch("keydown", {key:"Escape"});
await tick();
assert.equal(lines().length,0);
await click('[data-number="6"]');
await click('[data-toggle="2"]');
assert.equal(lines().length,0);
const {renderNotices} = await load("core/topbar.js");
for (const [ex,count] of [[examples.cycle,5],[examples.pair,2]]) {
  const notices = new Element("aside");
  renderNotices(notices, ex.structure, null, null);
  assert.equal(notices.querySelectorAll('[data-code="DEPENDENCY_CYCLE"]').length,1);
  assert.ok(notices.textContent.includes(`対象 ${count} 件`));
  for (const span of ["all","now","next"]) {
    await show(ex, span);
    await click("[data-expand]");
    assert.equal(root.querySelectorAll('[data-code="DEPENDENCY_CYCLE"]').length,0);
    if (span === "all") assert.match(root.textContent,/DEPENDENCY_CYCLE/);
  }
}
await show(examples.parallel, "all");
await click("[data-expand]");
await click('[data-number="6"]');
await click('[data-toggle="2"]');
assert.equal(lines().length,2);
assert.equal(root.querySelectorAll(".gt-pair").length,0);
assert.equal(root.querySelectorAll(".gt-anchor .gt-hidden").length,1);
assert.equal(new Set(lines().map(el=>el.querySelector("path").getAttribute("d"))).size,2);
const labels = root.querySelectorAll(".gt-bundle").map(el=>el.textContent);
assert.equal(labels.length,2);
assert.ok(labels.some(label=>/入1 別 Epic 継承 待ち/.test(label)));
assert.ok(labels.some(label=>/入1 別 Epic 本人 終了/.test(label)));
await show(examples.fold, "all");
await click("[data-expand]");
await click('[data-number="6"]');
assert.equal(lines().length,3);
assert.ok(lines().some(el=>el.classList.contains("is-done")));
await click('[data-toggle="2"]');
assert.equal(lines().length,3);
assert.deepEqual(lines().map(l=>l.dataset.pairs).sort(),["3→6","4→6","6→7"]);
assert.ok(lines().some(el=>el.classList.contains("is-done")));
assert.equal(root.querySelectorAll(".gt-pair").length,0);
assert.equal(root.querySelectorAll(".gt-hidden").length,0);
await click(".gt-bundle");
assert.ok(root.querySelector('[data-number="2"] .gt-end.gt-traced'));
assert.equal(root.querySelectorAll(".gt-link").length,3);
assert.equal(root.querySelector('[data-highlight="selected"]').dataset.number,"6");
root.dispatch("keydown",{key:"Escape"});
await tick();
assert.equal(root.querySelectorAll(".gt-hidden").length,0);
await click('[data-number="6"] .gt-box');
assert.equal(root.querySelector(".gt-col-shade").dataset.colKey,root.querySelector('[data-number="6"]').dataset.stage);
const pending = requests.length;
await click('[data-number="6"] .gt-name');
assert.ok(root.querySelector(".pn-loading"));
assert.ok(root.querySelector(".gt-col-shade"));
assert.equal(requests.length,pending);
await range("now");
await answer(examples.fold.now);
assert.equal(root.querySelector("[data-shaded]"),null);
assert.equal(root.querySelector(".gt-link"),null);
assert.equal(root.querySelector(".sd-pn"),null);
await click('[data-column="2"]');
root.dispatch("keydown",{key:"Escape"});
await tick();
assert.equal(root.querySelector(".gt-col-shade"),null);
const { fakeOrca } = await import("./fake_dom.mjs");
const reader = ctx.orca = fakeOrca({}, {command:true});
const staffed = structuredClone(examples.join);
const items = [3,4,5,9].map(i=>({path:"/w/"+i,branch:"b"+i}));
staffed.structure.worktrees = {status:"ok", paths:items.map(i=>i.path), items};
for (const s of staffed.structure.scopes) s.worktrees = items.filter(i=>i.branch==="b"+s.number);
const agent = (id,mark,parent) => ({id,mark,parent:parent ? {id:parent} : null,w:28});
const wt = (id,path,branch,agents,project="p") => ({id,path,branch,agents,project:{id:project}});
const summary = {schema:"orca-web.worktree-summary/v1",worktrees:[
  wt("x","/w/3/","b4",[agent("a","working"),agent("b","idle","a")]),
  wt("y","/alias","b4",[agent("c","idle","a"),agent("a","idle")]),
  wt("z","/other","b5",[agent("other","working","b")],"foreign"),
]};
const commands = () => [...new Set(root.querySelectorAll(".gx-cmd [data-id]").map(el=>el.dataset.id))].sort();
const team = structuredClone(examples.large);
const assignments = [
  [4,[agent("p","working")]],
  [58,[{...agent("a","idle","p"),agentType:"Codex"},{...agent("b","idle","p"),name:"山田"}]],
  [218,[agent("c","idle","p")]],
  [59,[agent("d","working")]],
  [219,[agent("e","idle","d")]],
];
const worktrees = assignments.map(([n,agents])=>wt("w"+n,"/w/"+n,"b"+n,agents));
team.structure.worktrees = {status:"ok",paths:worktrees.map(w=>w.path),items:worktrees};
for(const s of team.structure.scopes) s.worktrees=worktrees.filter(w=>w.branch==="b"+s.number);
reader.set({summary:{...summary,worktrees}});
await show(team,"all");
const dots = () => root.querySelectorAll(".gt-dot").map(el=>el.dataset.agentId).sort();
assert.deepEqual(dots(),["a","b","c","d","e","p"]);
assert.equal(root.querySelector(".gt-tray"),null);
await click("[data-expand]");
assert.deepEqual(commands(),[]);
await click('[data-number="58"]');
assert.deepEqual(commands(),["p>a","p>b"]);
await click('[data-number="4"]');
assert.deepEqual(commands(),["p>a","p>b","p>c"]);
// Both children are vertically aligned at the left limit. Each path must bend independently.
hooks.rect = el=>el.classList.contains("gt-dot") ?
  {left:0,top:({p:22,a:44,b:66,c:88})[el.dataset.agentId] ?? 110,width:6,height:6} : null;
reader.news();
await tick();
const curves = root.querySelectorAll(".gx-cmd .cl-glow").map(el=>el.getAttribute("d").match(/-?[0-9.]+/g).map(Number));
assert.equal(curves.length,3);
assert.equal(new Set(curves.map(c=>c[2])).size,3);
for(const [x,y,cx,cy,dx,dy,end] of curves) {
  assert.deepEqual([x,y,cy,dy,end],[3,22,0,0,3]);
  assert.ok(cx>3 && dx===cx);
}
// An Epic center and two Issue ends in its column have different x coordinates.
hooks.rect = el=>el.classList.contains("gt-dot") ?
  {left:el.dataset.agentId==="p"?100:115,top:({p:60,a:82,b:104,c:126})[el.dataset.agentId] ?? 148,width:6,height:6} : null;
reader.news();
await tick();
const fan = root.querySelectorAll(".gx-cmd .cl-glow").map(el=>el.getAttribute("d").match(/-?[0-9.]+/g).map(Number));
assert.equal(new Set(fan.map(c=>c[2])).size,3);
for (const [x,y,cx,cy,dx,dy,end,ey] of fan) {
  assert.deepEqual([x,y,end],[103,60,118]);
  if (ey===82) continue;
  for (let i=1;i<100;i++) {
    const t=i/100, u=1-t;
    const px=u**3*x+3*u*u*t*cx+3*u*t*t*dx+t**3*end;
    const py=u**3*y+3*u*u*t*cy+3*u*t*t*dy+t**3*ey;
    assert.ok(Math.hypot(px-118,py-85)>4,"avoid the nearer child");
  }
}
hooks.rect = null;
const originalRender = reader.marks().renderAgentMarks;
reader.marks().renderAgentMarks = ()=>{throw Error("marks unavailable");};
reader.news();
await tick();
assert.deepEqual(commands(),[]);
assert.deepEqual(dots(),[]);
assert.match(root.textContent,/一部の印を表示できません/);
assert.ok(lines().length);
await click('[data-agents="58"] [data-more]');
assert.equal(root.querySelectorAll(".gt-person").length,2);
assert.match(root.querySelector(".gt-roster").textContent,/経過 不明/);
assert.match(root.querySelector('[data-member="a"]').textContent,/名前不明.*Codex.* a/);
assert.match(root.querySelector('[data-member="b"]').textContent,/山田/);
assert.doesNotMatch(root.querySelector('[data-member="b"]').textContent,/名前不明/);
await click("[data-close-roster]");
reader.marks().renderAgentMarks = originalRender;
reader.news();
await tick();
assert.deepEqual(commands(),["p>a","p>b","p>c"]);
const readCommands = reader.commandSummary;
reader.commandSummary = ()=>{throw Error("unavailable");};
reader.news();
await tick();
assert.deepEqual(commands(),[]);
assert.ok(lines().length);
reader.commandSummary = readCommands;
reader.news();
await tick();
assert.deepEqual(commands(),["p>a","p>b","p>c"]);
await click('[data-toggle="4"]');
assert.deepEqual(root.querySelectorAll('[data-number="4"] .gt-dot').map(el=>el.dataset.agentId).sort(),["a","b","d","p"]);
assert.deepEqual(commands(),["p>a","p>b","p>c"]);
await click('[data-agents="4"] button');
assert.deepEqual(commands(),["p>a","p>b","p>c"]);
await click('[data-number="22"]');
assert.deepEqual(commands(),[]);
assert.equal(root.querySelector(".cr"),null);
const ended = structuredClone(examples.counts);
ended.structure.worktrees = staffed.structure.worktrees;
for (const s of ended.structure.scopes) s.worktrees = items.filter(i=>i.branch==="b"+s.number);
reader.set({summary:{...summary,worktrees:[
  wt("p","/w/4","b4",[agent("parent","idle")]),
  wt("c","/w/5","b5",[agent("child","working","parent")]),
]}});
await show(ended,"all");
await click("[data-expand]");
assert.equal(root.querySelector(".gx-cmd [data-id]"),null);
await click('[data-number="4"]');
assert.ok(root.querySelector(".gx-cmd [data-id]"));
await click('[data-group="epic-00002:done"]');
assert.match(root.textContent,/配置2体・1体稼働/);
assert.equal(root.querySelectorAll(".gt-dot").length,2);
assert.equal(root.querySelector(".gx-cmd [data-id]"),null);
await click('[data-group="epic-00002:done"]');
assert.equal(root.querySelector(".gx-cmd [data-id]"),null);
await click('[data-number="4"]');
assert.ok(root.querySelector(".gx-cmd [data-id]"));
const conflict = structuredClone(staffed);
conflict.structure.scopes.find(s=>s.number===5).worktrees.push(items[0]);
reader.set({summary});
await show(conflict);
await click("[data-expand]");
for (const n of [3,5]) assert.match(root.querySelector(`[data-number="${n}"]`).textContent,/配置不明/);
const placement = n=>root.querySelector(`[data-number="${n}"] .gt-box`).textContent;
assert.match(placement(4),/配置1体・0体稼働/);
assert.deepEqual(dots(),["c"]);
await click('[data-agents="4"] button');
assert.equal(root.querySelectorAll(".gt-person").length,1);
assert.deepEqual(root.querySelectorAll(".gt-marks .orca-mark").map(el=>el.dataset.agentId),["c"]);
assert.equal(root.querySelector(".gx-cmd [data-id]"),null);
const ambiguous=structuredClone(summary);
ambiguous.worktrees[0].path="/w/3";
reader.set({summary:ambiguous});
reader.news();
await tick();
await click('[data-number="3"]');
assert.equal(root.querySelectorAll(".gt-detail .sd-pn .orca-mark").length,0);
await click('[data-number="4"]');
await click('[data-number="4"]');
assert.deepEqual(root.querySelectorAll(".gt-detail .sd-pn .orca-mark").map(el=>el.dataset.agentId),["c"]);
reader.news();
await tick();
assert.deepEqual(root.querySelectorAll(".gt-detail .sd-pn .orca-mark").map(el=>el.dataset.agentId),["c"]);
const damaged = structuredClone(summary);
damaged.worktrees[0].agents = null;
reader.set({summary:damaged});
await show(staffed);
await click("[data-expand]");
assert.match(placement(3),/配置不明/);
assert.match(placement(4),/配置2体・0体稼働/);
assert.match(placement(5),/配置0体・0体稼働/);
assert.equal(root.querySelector(".gx-cmd [data-id]"),null);
await click('[data-agents="4"] button');
assert.equal(root.querySelector(".gx-cmd [data-id]"),null);
await click('[data-number="4"]');
assert.ok(root.querySelector('.gx-cmd [data-id="a>c"]'));
reader.set({summary});
await show(staffed);
const box = id => root.querySelector(`[data-number="${id}"]`).querySelector(".gt-box");
assert.match(box(1).textContent,/配置3体・1体稼働/);
await click('[data-toggle="1"]');
assert.match(box(2).textContent,/配置3体・1体稼働/);
await click('[data-toggle="2"]');
assert.match(box(3).textContent,/配置2体・1体稼働/);
assert.match(box(4).textContent,/配置1体・0体稼働/);
assert.match(box(5).textContent,/配置0体・0体稼働/);
for (const broken of [null, [agent("", "idle")]]) {
  summary.worktrees.push(wt("bad","/w/5","b5",broken));
  reader.news();
  await tick();
  assert.match(box(5).textContent,/配置不明/);
  assert.doesNotMatch(box(5).textContent,/配置0体/);
  assert.match(box(4).textContent,/配置1体/);
  summary.worktrees.pop();
}
const free = wt("free","/w/9","b9",[agent("unlinked","idle")]);
const marks = reader.marks();
const paintMarks = marks.renderAgentMarks;
marks.renderAgentMarks = (slot, worktree, options) => {
  paintMarks(slot,worktree,options);
  slot.dataset.activity = worktree.agents[0].mark;
};
summary.worktrees.push(free);
reader.news();
await tick();
assert.equal(root.querySelector(".gx-band-slot").dataset.activity,"idle");
free.agents[0].mark = "working";
reader.news();
await tick();
assert.equal(root.querySelector(".gx-band-slot").dataset.activity,"working");
summary.worktrees.pop();
reader.news();
await tick();
const beforeNews = requests.filter(r=>r.url.includes("/gantt?")).length;
await click('[data-agents="3"] button');
assert.equal(root.querySelectorAll(".gt-person").length,2);
assert.equal(lines().length,0);
summary.worktrees[0].agents[1].mark="working";
reader.news();
await tick();
assert.match(box(3).textContent,/配置2体・2体稼働/);
assert.equal(requests.filter(r=>r.url.includes("/gantt?")).length,beforeNews);
summary.worktrees.push(wt("more","/w/5","b5",[agent("d","done"),agent("","working")]));
reader.news();
await tick();
assert.match(box(5).textContent,/配置1体・0体稼働/);
assert.match(root.textContent,/一部の配置が不明/);
assert.equal(root.querySelectorAll(".gt-person").length,2);
for (const status of ["off","loading","unreachable","ok"]) {
  reader.setStatus(status);
  reader.news();
  await tick();
  assert.match(box(3).textContent,status==="ok"?/配置2体・2体稼働/:/配置不明/);
}
assert.equal(requests.filter(r=>r.url.includes("/gantt?")).length,beforeNews);
assert.deepEqual(commands(), []);
await click('[data-number="3"]');
assert.deepEqual(commands(), ["a>b","a>c"]);
await click('[data-agents="3"] button');
assert.deepEqual(commands(), ["a>b","a>c"]);
await click('[data-number="4"]');
assert.deepEqual(commands(), ["a>c"]);
root.dispatch("keydown",{key:"Escape"});
await tick();
assert.equal(lines().length,0);
assert.deepEqual(commands(), []);
assert.equal(root.querySelector(".cr"),null);
const {createOrca} = await load("core/orca.js");
let clock=0, expire, feed;
const timed = ctx.orca = createOrca({enabled:true,origin:"http://example.invalid"}, {
  now:()=>clock, setTimer:fn=>{expire=fn;return 1;}, clearTimer:()=>{}, addStylesheet:()=>{},
  importModule:async()=>({...reader.marks(),watchWorktreeSummary:(_,hooks)=>{feed=hooks;return {stop(){}};}}),
});
await tick();
render();
const live = {...summary,connection:{state:"connected"}};
feed.onDocument(live);
await tick();
assert.deepEqual(commands(),[]);
await click('[data-number="4"]');
assert.deepEqual(commands(),["a>c"]);
clock=299999;
feed.onError();
await tick();
assert.match(root.textContent,/前回の観測/);
assert.match(box(3).textContent,/配置不明/);
assert.deepEqual(commands(),["a>c"]);
clock=300000;
expire();
await tick();
assert.deepEqual(commands(),[]);
feed.onDocument(live);
await tick();
assert.deepEqual(commands(),["a>c"]);
assert.equal(requests.filter(r=>r.url.includes("/gantt?")).length,beforeNews);
gantt.dispose();
const disposed = root.innerHTML;
feed.onError();
await tick();
assert.equal(root.innerHTML,disposed);
timed.stop();

const { accept } = await load("views/gantt/data.js");
for (const omitted of [[12],[12,13],[32,33]]) {
  const {structure,now}=structuredClone(examples.progress);
  structure.scopes=structure.scopes.filter(s=>!omitted.includes(s.number));
  // Even a matching truncated children list cannot override the Gantt summary.
  if (omitted[0]===12) structure.scopes.find(s=>s.number===11).children=
    structure.scopes.filter(s=>s.parent_id==="epic-00011").map(s=>s.id);
  assert.throws(()=>accept(now,structure,"now"),/形式/);
  gantt.dispose();
  ctx.data=structure;
  render();
  await answer(now);
  assert.ok(root.querySelector("[data-retry]"));
  assert.equal(root.querySelector(".gt-ring"),null);
  ctx.data=examples.progress.structure;
  await click("[data-retry]");
  await answer(examples.progress.now);
  checkProgress(10,"2/2");
}
assert.doesNotThrow(()=>accept(examples.progress.now,examples.progress.structure,"now"));
for (const change of [
  d=>d.scopes.push(d.scopes[0]), d=>d.scopes[0].kind="other", d=>d.scopes[0].state="bad",
  d=>d.snapshot.fetched_at="earlier", d=>d.repository="other",
]) {
  const data=structuredClone(band.structure);
  change(data);
  assert.throws(()=>accept(band.now,data,"now"),/形式/);
}
// Compare every bundle with the independent wire representation, including folded peers.
const { prepare, visible } = await load("views/gantt/rows.js");
const { indexEdges, selection } = await load("views/gantt/selection.js");
for (const [span,size,total] of [["all",537,985],["now",513,931],["next",420,643]]) {
  const ex = examples.large;
  const chart = accept(structuredClone(ex[span]), ex.structure, span);
  assert.equal(chart.nodes.length,size);
  assert.equal(chart.edges.length,total);
  if (span === "all") assert.equal(chart.edges.filter(e=>!e.inherited).length,626);
  const open = new Set();
  prepare(chart,open);
  indexEdges(chart);
  const wire = ex[span].gantt;
  const stages = leafStages(wire.nodes);
  assert.equal(chart.max,stages.length);
  for (const leaf of wire.nodes.filter(n=>n.id && !wire.nodes.some(child=>child.parent===n.number))) {
    assert.equal(chart.byNumber.get(leaf.number).col,leaf.stage ? stages.indexOf(leaf.stage)+1 : stages.length+1);
  }
  const key = e => [e.from,e.to,e.boundary,e.inherited,e.declaredBy].join("/");
  for (const f of wire.focus) {
    const n = chart.byNumber.get(f.number);
    open.clear();
    for (let p=n.parent;p;p=chart.byNumber.get(p).parent) open.add(chart.byNumber.get(p).id);
    const layout = visible(chart,open);
    const result = selection(chart,layout,n);
    const expected = new Set();
    for (const [end,other] of [["from","to"],["to","from"]]) {
      const seen = new Set([n.number]);
      let previous;
      do {
        previous=seen.size;
        for (const edge of wire.edges) if (seen.has(edge[end])) {
          seen.add(edge[other]);
          expected.add(edge);
        }
      } while (seen.size!==previous);
      assert.deepEqual((end==="from" ? n.outgoing : n.incoming).map(key).sort(),
        wire.edges.filter(e=>e[end]===n.number).map(key).sort());
    }
    assert.deepEqual(result.bundles.flatMap(b=>b.edges.map(key)).sort(),[...expected].map(key).sort());
    for (const b of result.bundles) for (const e of b.edges) {
      assert.equal(b.direct,e.from===n.number || e.to===n.number);
      const source=chart.byNumber.get(e.from);
      assert.equal(b.done,source.state==="done" || source.lifecycle==="closed");
    }
    for (const kind of ["direct","indirect","childrenOfPrerequisites"]) {
      assert.deepEqual([...result.highlights.values()].flatMap(h=>h[kind]).sort(),[...f[kind]].sort());
    }
  }
}

const {layout: nest} = await load("views/graph/layout.js");
for (const ex of [examples.next,examples.parents]) for(const span of ["all","now","next"]) {
  const graph=nest(ex.structure.scopes,ex.structure.cleanup,{mode:"nest",range:span});
  const ids=new Set([...graph.nodes.map(n=>n.id),...graph.groups.flatMap(g=>g.ids)]);
  assert.deepEqual(ids,new Set(ex[span].gantt.nodes.filter(n=>n.id).map(n=>n.id)));
}
ctx.orca=null;
await show(examples.join);
await click("[data-expand]");
await click('[data-number="6"]');
const revision = (data,version)=>({...data,revision:version});
ctx.data=revision(examples.join.structure,"two");
render();
const previous=requests.at(-1);
ctx.data=revision(examples.join.structure,"three");
render();
await answer(revision(examples.join.now,"three"));
previous.reject(Error("late"));
await tick();
assert.equal(lines().length,5);
ctx.data=revision(band.structure,"four");
render();
await answer(revision(band.now,"four"));
assert.equal(lines().length,0);
assert.equal(root.querySelector("[data-highlight]"),null);
gantt.dispose();

// A changed number of stages must not convert an undetermined column into a numbered one.
await show(examples.counts);
const lastTick = () => root.querySelectorAll(".gt-tick").at(-1);
const oldUnknown = lastTick().dataset.column;
await click(`[data-column="${oldUnknown}"]`);
async function refresh(ex, version) {
  ctx.data=revision(ex.structure,version);
  render();
  await answer(revision(ex.now,version));
}
await refresh(examples.join,"longer");
assert.equal(lastTick().getAttribute("data-shaded"),"true");
assert.notEqual(lastTick().dataset.column,oldUnknown);
await click(`[data-column="${oldUnknown}"]`);
await refresh(examples.counts,"shorter");
assert.equal(root.querySelector(".gt-col-shade"),null);

await click(`[data-column="${lastTick().dataset.column}"]`);
await refresh({structure:band.structure,now:empty},"empty");
assert.equal(root.querySelector(".gt-tick"),null);
await refresh(examples.progress,"refetched");
await click("[data-expand]");
checkProgress(41,"3/4");
await refresh(examples.join,"repopulated");
await click("[data-expand]");
checkProgress(2,"0/5");
assert.equal(root.querySelector(".gt-col-shade")?.dataset.colKey,undefined);

// Pointer selection follows the original stage through compression. Keys follow the end.
ctx.stageWidth=i=>i%2 ? 48 : 72;
await show(examples.join);
const pressBand=async x=>{
  parentRow(1).querySelector(".gt-band").dispatch("click",{clientX:x, detail:1});
  await tick();
};
const shaded=()=>root.querySelector(".gt-col-shade")?.dataset.colKey;
await pressBand(60);
assert.equal(shaded(),"2");
await click('[data-number="1"] .gt-name');
assert.equal(shaded(),"2");
assert.ok(root.querySelector(".sd-pn.is-open"));
root.dispatch("keydown",{key:"Escape"});
await tick();
assert.equal(shaded(),"2");
const compressed=structuredClone(examples.join);
compressed.now.gantt.nodes.find(n=>n.number===3).stage=2;
await refresh(compressed,"compressed");
assert.equal(shaded(),"1");
await refresh(band,"gone");
assert.equal(shaded(),"1");
root.dispatch("keydown",{key:"Escape"});
await tick();
await show(examples.join);
await pressBand(10);
assert.equal(shaded(),"1");
root.dispatch("keydown",{key:"Escape"});
await tick();
parentRow(1).querySelector(".gt-band").dispatch("keydown",{key:" "});
await tick();
assert.equal(shaded(),parentRow(1).dataset.stage);
delete ctx.stageWidth;

// Discarding a response while navigating must allow a retry on return.
await show(examples.join);
await click("[data-expand]");
await click('[data-number="6"]');
ctx.current=()=>null;
await answer({},503);
ctx.current=()=>ctx;
const interrupted=requests.length;
render();
assert.equal(requests.length,interrupted+1);
await answer({},503);
assert.equal(root.querySelector(".sd-pn"),null);
await click('[data-number="6"] .gt-box');
assert.equal(root.querySelector(".gt-col-shade"),null);
assert.ok(root.querySelector("[data-detail-retry]"));

// A response during a pending navigation must not strand a subsequent return.
await show(band);
await range("all");
ctx.current=()=>null;
await answer(band.all);
assert.match(root.textContent,/読込/);
ctx.current=()=>ctx;
const count=requests.length;
render();
assert.equal(requests.length,count+1);
await answer(band.all);
assert.deepEqual(rows(),[1]);
await range("next");
const oldRepo=requests.at(-1);
ctx.repository="github.com/o/else";
ctx.data={...band.structure,repository:ctx.repository};
render();
await answer({...empty,repository:ctx.repository});
oldRepo.resolve(json(band.next));
await tick();
assert.match(root.textContent,/対象なし/);
assert.equal(rows().length,0);
ctx.data=null;
render();
assert.match(root.textContent,/ページを再読込/);
gantt.dispose();
