import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { Element, hooks, install, json, settle } from "./fake_dom.mjs";

const examples = JSON.parse(readFileSync(0, "utf8"));
const { band } = examples;
const load = path => import(pathToFileURL(process.argv[2] + "/" + path).href);
const requests = [];
// The structure and its revision are answered at once from ctx.data; every other read waits in `requests`.
const page = install({ fetch: (url, { signal } = {}) => {
  if (/\/(structure|revision)(\?|$)/.test(url)) return Promise.resolve(ctx.data ? json(ctx.data) : json({}, 404));
  return new Promise((resolve, reject) => {
    requests.push({ url, resolve, reject });
    signal?.addEventListener("abort", () => reject(signal.reason));
  });
} });
const intervals = [];
globalThis.setInterval = fn => intervals.push(fn);
globalThis.clearInterval = id => { intervals[id-1] = null; };
const { parseRoute } = await load("core/route.js");
const { repository } = band.structure;
const route = parseRoute("/gantt?embed=1");
assert.equal(route.view, "gantt");
assert.equal(route.repository, null);
assert.equal(route.embed, true);
const { gantt } = (await load("views/index.js")).VIEWS;
const root = new Element("main");
const ctx = { href:x=>x, repository, route, data: band.structure, current: () => ctx, only() {},
  get repositories() { return [{ repository:this.repository, parent:null }]; } };
const { forget } = await load("core/store.js");
const reset = await (await import("./shared_state.mjs")).sharedState(process.argv[2]);
const render = async () => {
  gantt.render(root, ctx);
  for (const refresh of intervals) refresh?.();
  await settle(8);
};
const leave = () => { gantt.dispose(); reset("now"); };
reset("now");
const tick = async () => { await settle(8); page.flushFrames(); };
const click = async selector => { root.querySelector(selector).dispatch("click"); await tick(); };
const range = value => click(`[data-range="${value}"]`);
const answer = async (body, status) => { requests.at(-1).resolve(json(body, status)); await tick(); };
await render();
await render();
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
  forget(); // an accepted schedule of the same revision is kept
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
leave();
await render();
requests.at(-2).resolve(json(band.next));
await tick();
assert.match(root.textContent, /読込/);
await answer(band.now);
assert.match(root.textContent, /Scope 1/);
leave();

const revision = (data,version)=>({...data,revision:version});
async function show(example, span = "now") {
  leave();
  ctx.data = example.structure;
  await render();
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
  [58,[{...agent("a","idle","p"),agentType:"Codex"},{...agent("b","idle","p"),name:"山田",subtitle:"別の会話"}]],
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
assert.match(root.querySelector('[data-member="b"]').textContent,/山田\s*別の会話/);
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
// The work places tied to no Scope are one folded line with their number.
assert.equal(root.querySelector(".gx-band-slot"),null);
assert.match(root.querySelector("[data-places]").textContent,/作業場所（どの仕事にも結び付かないもの） ?1/);
await click("[data-places]");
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
await render();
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
leave();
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
  leave();
  ctx.data=structure;
  await render();
  await answer(now);
  assert.ok(root.querySelector("[data-retry]"));
  assert.equal(root.querySelector(".gt-ring"),null);
  ctx.data=revision(examples.progress.structure,"whole");
  await render();
  await answer(revision(examples.progress.now,"whole"));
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
ctx.data=revision(examples.join.structure,"two");
await render();
const previous=requests.at(-1);
ctx.data=revision(examples.join.structure,"three");
await render();
await answer(revision(examples.join.now,"three"));
previous.reject(Error("late"));
await tick();
assert.equal(lines().length,5);
ctx.data=revision(band.structure,"four");
await render();
await answer(revision(band.now,"four"));
assert.equal(lines().length,0);
assert.equal(root.querySelector("[data-highlight]"),null);
leave();

// A changed number of stages must not convert an undetermined column into a numbered one.
await show(examples.counts);
const lastTick = () => root.querySelectorAll(".gt-tick").at(-1);
const oldUnknown = lastTick().dataset.column;
await click(`[data-column="${oldUnknown}"]`);
async function refresh(ex, version) {
  ctx.data=revision(ex.structure,version);
  await render();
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
await render();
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
await render();
assert.equal(requests.length,count); // the answer was kept
await tick();
assert.deepEqual(rows(),[1]);
await range("next");
const oldRepo=requests.at(-1);
ctx.repository="github.com/o/else";
ctx.data={...band.structure,repository:ctx.repository};
await render();
await answer({...empty,repository:ctx.repository,gantt:{...empty.gantt,range:"next"}});
oldRepo.resolve(json(band.next));
await tick();
assert.match(root.textContent,/対象なし/);
assert.equal(rows().length,0);
// A structure that cannot be read again keeps the last drawing and says so.
ctx.data=null;
await render();
assert.match(root.querySelector(".gt-state").textContent,/更新できません/);
leave();
await render();
assert.match(root.querySelector(".gt-part [role=\"alert\"]").textContent,/読めませんでした/);
leave();

// Several repositories: one axis, one foldable part each, and what fails stays in its own part.
const names = ["a","b","c","d"].map(name=>`github.com/o/${name}`);
const own = (doc,key)=>({...doc,repository:key});
const docs = {[names[0]]:examples.join,[names[1]]:band,[names[2]]:band};
const only = [];
const reads = [];
const several = { href:x=>x, repository:null, route, data:null, current:()=>several, only:key=>only.push(key),
  repositories:names.map(repository=>({repository,parent:null})) };
const answered = globalThis.fetch;
globalThis.fetch = async url => {
  const [,key,what] = /\/r\/([^/]+\/[^/]+\/[^/?]+)\/(\w+)/.exec(url);
  reads.push(`${key.split("/").at(-1)} ${what}`);
  if (!docs[key]) return json({},404);
  return json(own(what==="gantt" ? docs[key][new URL(url,"http://x").searchParams.get("range")] : docs[key].structure,key));
};
const draw = async () => { gantt.render(root,several); await settle(12); page.flushFrames(); await settle(2); };
const section = i => root.querySelector(`[data-repo="${names[i]}"]`);
const fold = async i => { section(i).querySelector("[data-fold]").dispatch("click"); await settle(12); page.flushFrames(); await settle(2); };
await draw();
// Four are chosen: every part starts open and is read.
assert.deepEqual(reads.sort(),["a gantt","a structure","b gantt","b structure","c gantt","c structure","d structure"]);
assert.ok([0,1,2].every(i=>section(i).querySelector(".gt-unit")));
assert.equal(root.querySelectorAll(".gt-axis").length,1);
assert.equal(root.querySelectorAll(".gt-total").length,0);
assert.match(section(3).querySelector(".gt-part").textContent,/読めませんでした/);
assert.equal(root.querySelectorAll("[role=\"alert\"]").length,1);
// The shared axis is as long as the longest part; each part keeps its own undetermined column.
const numbers = () => root.querySelector(".gt-axis").querySelectorAll(".gt-tick").map(el=>el.textContent);
assert.deepEqual(numbers(),["1","2","3","4"]);
assert.deepEqual([0,1].map(i=>section(i).querySelector(".gt-repo-head .gt-tick").dataset.column),["5","2"]);
// One selection for the whole table, and no line leaves its part.
section(0).querySelector("[data-toggle]").dispatch("click");
await settle(2); page.flushFrames();
section(0).querySelector(".gt-unit [data-number]").dispatch("click");
await settle(2); page.flushFrames();
assert.equal(root.querySelectorAll(".gt-row-shade").length,1);
section(1).querySelector(".gt-unit [data-number]").dispatch("click");
await settle(2); page.flushFrames();
assert.equal(root.querySelectorAll(".gt-row-shade").length,1);
assert.ok(section(1).querySelector(".gt-row-shade"));
root.querySelector(".gt-axis [data-column=\"1\"]").dispatch("click");
await settle(2); page.flushFrames();
assert.equal(root.querySelectorAll(".gt-row-shade").length,0);
assert.equal(root.querySelectorAll(".gt-col-shade").length,3);
// The range is one for every part, and a part already read in it is not read again.
root.querySelector("[data-range=\"next\"]").dispatch("click");
await settle(12);
reads.length=0;
root.querySelector("[data-range=\"now\"]").dispatch("click");
await settle(12);
assert.deepEqual(reads.filter(r=>r.endsWith("gantt")),[]);
section(1).querySelector("[data-only]").dispatch("click");
assert.deepEqual(only,[names[1]]);
// A folded part shows one bar over all its Issues, the rows unfolded or not, on the axis its rows use.
const bar = i => section(i).querySelector(".gt-repo-head .gt-total");
const issues = i => docs[names[i]].now.gantt.nodes.filter(n=>n.kind==="issue");
const extent = i => { // from the drawn boxes of the unfolded rows
  const spans = section(i).querySelectorAll('.gt-row[data-kind="issue"] .gt-cell').map(el=>{
    const [,left,width] = /left:([\d.]+)px;width:([\d.]+)px/.exec(el.getAttribute("style")).map(Number);
    return [left,left+width];
  });
  return { count:spans.length, left:Math.min(...spans.map(s=>s[0])), right:Math.max(...spans.map(s=>s[1])) };
};
root.querySelector("[data-expand]").dispatch("click");
await settle(4);
const all = extent(0);
assert.equal(all.count,issues(0).length);
root.querySelector("[data-collapse]").dispatch("click");
await settle(4);
const ticks = numbers();
reads.length=0;
await fold(0);
assert.equal(section(0).querySelector(".gt-unit"),null);
assert.deepEqual(numbers(),ticks); // the shared axis still counts the folded part's columns
assert.ok(section(1).querySelector(".gt-unit") && !bar(1));
const [,left,width] = /left:([\d.]+)px;width:([\d.]+)px/.exec(bar(0).getAttribute("style")).map(Number);
assert.deepEqual([left-3,left+width+3],[all.left,all.right]);
assert.match(bar(0).getAttribute("aria-label"),new RegExp(`^Issue ${issues(0).length}件`));
assert.match(section(0).querySelector(".gt-issues").textContent,new RegExp(`^${issues(0).length}件`));
assert.deepEqual(reads,[]);
// Another range and a new revision are counted while folded.
root.querySelector("[data-range=\"next\"]").dispatch("click");
await settle(12);
const later = docs[names[0]].next.gantt.nodes.filter(n=>n.kind==="issue").length;
assert.match(section(0).querySelector(later ? ".gt-issues" : ".gt-total-note").textContent,later ? new RegExp(`^${later}件`) : /対象の Issue なし/);
root.querySelector("[data-range=\"now\"]").dispatch("click");
await settle(12);
// Failed, and nothing in the range, are told apart; neither has a bar.
await fold(3);
assert.match(section(3).querySelector(".gt-total-note[role=\"alert\"]").textContent,/読めませんでした/);
assert.equal(bar(3),null);
const kept = docs[names[2]];
docs[names[2]] = {...band, structure:{...band.structure,revision:"z"},
  now:{...empty,revision:"z",gantt:{...empty.gantt,range:"now"}}};
await fold(2);
for (const refresh of intervals) refresh?.();
await settle(12);
assert.match(section(2).querySelector(".gt-total-note").textContent,/対象の Issue なし/);
docs[names[2]] = kept;
await fold(0);
assert.ok(section(0).querySelector(".gt-unit") && !bar(0));
await fold(0);
// Coming back to the tab reads only the revisions, and the press is kept.
gantt.dispose();
reads.length=0;
await draw();
assert.ok(bar(0) && section(1).querySelector(".gt-unit"));
assert.deepEqual(reads.filter(r=>r.startsWith("a")),["a revision"]);
// "全展開" opens every part, and the page starts with every part open again.
root.querySelector("[data-expand]").dispatch("click");
await settle(4);
assert.ok(section(0).querySelector('.gt-row[data-kind="issue"]'));
await fold(2);
gantt.dispose();
// An address with ?at= opens that repository, folded or not.
reset("now");
several.route = parseRoute(`/gantt?at=${encodeURIComponent(names[2])}`);
await draw();
assert.ok([0,1,2].every(i=>section(i).querySelector(".gt-unit")));
globalThis.fetch = answered;
gantt.dispose();
