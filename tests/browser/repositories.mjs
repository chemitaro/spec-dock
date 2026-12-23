import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";

const [chrome, base, input] = process.argv.slice(2);
const count = Number(input);
const profile = mkdtempSync(process.env.HOME + "/chrome-");
const child = spawn(
  chrome,
  [
    "--headless=new",
    "--disable-features=MacAppCodeSignClone",
    "--no-first-run",
    "--disable-gpu",
    "--use-mock-keychain",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-sync",
    "--disable-extensions",
    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
    "--user-data-dir=" + profile,
    "--remote-debugging-port=0",
    "about:blank",
  ],
  { stdio: "ignore" }
);
let endpoint;
for (let i = 0; i < 600 && !endpoint; i++) { // a loaded CI runner can take over 10 seconds to start Chrome
  await sleep(50);
  try {
    const [port, path] = readFileSync(profile + "/DevToolsActivePort", "utf8").split("\n");
    endpoint = new WebSocket("ws://127.0.0.1:" + port + path);
  } catch {}
}
assert.ok(endpoint, "Chrome did not report its DevTools port");
await once(endpoint, "open");
const exited = once(child, "exit");
let serial = 0, sessionId;
const pending = new Map();
const requests = [];
endpoint.onmessage = ({data}) => {
  const { id, result, error, method, params } = JSON.parse(data);
  if (method === "Network.requestWillBeSent") requests.push(params.request);
  if (!id) return;
  const call = pending.get(id);
  pending.delete(id);
  if (error) call.reject(Error(error.message));
  else call.resolve(result);
};
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++serial;
    pending.set(id, { resolve, reject });
    endpoint.send(JSON.stringify({ id, method, params, sessionId }));
  });
}
async function evaluate(expression) {
  const result = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  assert.ok(!result.exceptionDetails, result.exceptionDetails?.exception?.description);
  return result.result.value;
}
async function until(expression) {
  for (let i = 0; i < 150; i++) {
    await sleep(80);
    if (await evaluate(expression)) return;
  }
  assert.fail(expression);
}
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
async function key(key) {
  await send("Input.dispatchKeyEvent", { type: "rawKeyDown", key, windowsVirtualKeyCode: { Tab: 9, Enter: 13, Escape: 27, ArrowUp: 38, ArrowDown: 40 }[key] });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key });
}
const FILTER = 'document.querySelector("#repo-filter").textContent';
const structures = () => requests.filter((request) => /\/structure(\?|$)/.test(request.url)).length;
const go = (path) => send("Page.navigate", { url: base + path });
// A tab of the top band: a move inside the page, without loading it again.
const tab = (path) => evaluate(`document.querySelector('.tabs a[href="${path}"]').click()`);
const fits = () => evaluate("document.documentElement.scrollWidth <= innerWidth && document.querySelector('#view').scrollWidth <= document.querySelector('#view').clientWidth");

try {
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  ({ sessionId } = await send("Target.attachToTarget", { targetId, flatten: true }));
  const checks = { settings: checkSettings, screens: checkScreens, order: checkOrder, storage: checkStorage, tasks: checkTasks };
  await checks[process.argv[5]]();
} finally {
  sessionId = undefined;
  await send("Browser.close");
  await exited;
  rmSync(profile, { recursive: true, force: true });
}

async function tap(selector) {
  const point = await evaluate(`(() => {
    const el = document.querySelector('${selector}');
    el.scrollIntoView({ block: "nearest" });
    const r = el.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  })()`);
  await send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [point] });
  await send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
}
async function openTab(url, browserContextId) {
  sessionId = undefined;
  const { targetId } = await send("Target.createTarget", { url, browserContextId });
  ({ sessionId } = await send("Target.attachToTarget", { targetId, flatten: true }));
  await until('!!document.querySelector("#repo-filter")');
  return sessionId;
}

// The first page, the shared selection, the folded structure, the range and the links of earlier versions.
async function checkScreens() {
  await size(1500, 1000);
  await send("Network.enable");
  await go("/");
  await until('document.querySelectorAll(".sd-ov .sd-ov__counts").length === 14');
  assert.equal(structures(), 0, "the first page reads no structure");
  assert.equal(await evaluate(FILTER), "表示中 14 / 14 リポジトリ");
  await evaluate('document.querySelector(".sd-ov input").click()');
  await until(FILTER + '.includes("13 / 14")');
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov").length'), 14, "the cards show every repository");
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov[data-chosen=\'true\']").length'), 13);

  // four or more: every frame starts folded and only the unfolded one is read
  await tab("/graph");
  await until('document.querySelectorAll(".ax-repo[data-kind=folded]").length === 13');
  assert.equal(structures(), 0);
  await evaluate('document.querySelector("[data-fold$=repo-04]").click()');
  await until('!!document.querySelector(".ax-repo[data-repo$=repo-04][data-kind=graph] .gx-box")');
  assert.equal(structures(), 1);
  await until('!!document.querySelector(".sd-search")'); // the search covers what was read

  // "all" ends with the screen; the read structure is used again
  const range = 'document.querySelector(".gx-world")?.dataset.range';
  assert.equal(await evaluate(range), "now");
  await evaluate('document.querySelector("[data-act=range][data-range=all]").click()');
  await until(range + ' === "all"');
  await tab("/todos");
  await until('!!document.querySelector(".td-card")');
  await tab("/graph");
  await until('!!document.querySelector(".ax-repo[data-repo$=repo-04][data-kind=graph] .gx-box")');
  assert.equal(await evaluate(range), "now");
  assert.equal(structures(), 1, "a structure already read is not read again");
  await evaluate('document.querySelector("[data-act=range][data-range=next]").click()');
  await send("Page.reload");
  await until(range + ' === "next"');
  await evaluate('document.querySelector("[data-act=range][data-range=now]").click()');

  // a card's name selects only that repository and opens its structure; one press goes back
  await go("/");
  await until('document.querySelectorAll(".sd-ov .sd-ov__counts").length === 14');
  await evaluate('document.querySelector(".sd-ov[data-repo$=repo-03] [data-only]").click()');
  await until('location.pathname === "/graph" && !!document.querySelector(".ax-repo[data-repo$=repo-03][data-kind=graph]")');
  assert.equal(await evaluate(FILTER), "表示中 1 / 14 リポジトリ");
  await evaluate('document.querySelector("#repo-filter").click(); document.querySelector("#repo-back").click()');
  await until(FILTER + '.includes("13 / 14")');
  await evaluate(`const search = document.querySelector("#repo-search"); search.value = "repo-07"; search.dispatchEvent(new Event("input"))`);
  assert.equal(await evaluate('[...document.querySelectorAll("#repo-choices [data-repo]")].filter(row => row.offsetHeight).length'), 1);
  await evaluate('document.querySelector("#repo-choices [data-only$=repo-07]").click()');
  await until(FILTER + '.includes("1 / 14") && document.querySelectorAll(".ax-repo").length === 1');

  // links of earlier versions add their repository to the selection
  await go("/r/github.com/example/repo-00/?focus=epic-00001");
  await until('location.pathname === "/graph" && !!document.querySelector(".ax-repo[data-repo$=repo-00][data-kind=graph]")');
  assert.deepEqual(await evaluate("Object.fromEntries(new URLSearchParams(location.search))"), { focus: "epic-00001", at: "github.com/example/repo-00" });
  assert.equal(await evaluate(FILTER), "表示中 2 / 14 リポジトリ");
  assert.ok(await evaluate('!!document.querySelector("[data-unfocus$=repo-00]")'));
  await go("/r/github.com/example/repo-01/todos");
  await until('location.pathname === "/todos" && document.querySelectorAll(".td-card").length === 3');
  // two are chosen: both parts of the schedule are open, below one axis, and the range is the structure's
  const part = (repo) => `document.querySelector('.gt-repo[data-repo$="${repo}"]')`;
  await go("/r/github.com/example/repo-04/gantt");
  await until(`location.pathname === "/gantt" && !!${part("repo-04")}?.querySelector(".gt-unit")`);
  assert.equal(await evaluate(FILTER), "表示中 4 / 14 リポジトリ");
  assert.equal(await evaluate("new URLSearchParams(location.search).get('at')"), "github.com/example/repo-04");
  assert.equal(await evaluate('document.querySelectorAll(".gt-axis").length'), 1);
  assert.equal(await evaluate('document.querySelectorAll(".gt-repo").length'), 4);
  await evaluate('document.querySelector("[data-range=next]").click()');
  await tab("/graph");
  await until(range + ' === "next"');
  await evaluate('document.querySelector("[data-act=range][data-range=now]").click()');
  await go("/r/github.com/example/repo-00/board");
  await until('location.pathname === "/board" && new Set([...document.querySelectorAll(".sd-card__repo")].map(el => el.textContent.trim())).size === 4');
  await evaluate('document.querySelector("a.sd-card").click()');
  await until('!!document.querySelector(".sd-pn.is-open")');
  await go("/r/github.com/example/repo-00/timeline");
  await until('location.pathname === "/timeline" && new Set([...document.querySelectorAll(".ev__repo")].map(el => el.textContent.trim())).size === 4');
  await go("/r/github.com/example/repo-00/scopes/iss-00002");
  await until('!!document.querySelector("#view h1") && location.pathname.endsWith("/scopes/iss-00002")');

  // nothing selected, a phone and an embedded page
  await go("/graph");
  await until('!!document.querySelector(".ax-repo")');
  await evaluate('document.querySelector("#repo-filter").click(); document.querySelector("#repo-none").click()');
  await until('document.querySelector(".repo-empty")?.innerText.includes("表示するリポジトリを選んでいません")');
  await evaluate('document.querySelector(".repo-empty button").click()');
  await until(FILTER + '.includes("14 / 14")');
  await size(390, 844);
  await send("Emulation.setTouchEmulationEnabled", { enabled: true });
  for (const [path, ready] of [["/", ".sd-ov__counts"], ["/graph", ".ax-repo"], ["/gantt", ".gt-nums b"], ["/board", ".sd-card"], ["/timeline", ".ev"], ["/todos", ".td-card"]]) {
    await go(path);
    await until(`location.pathname === "${path}" && !!document.querySelector("${ready}")`);
    assert.ok(await fits(), path);
    await tap("#repo-filter");
    await until('Math.abs(document.querySelector("#repo-panel").getBoundingClientRect().bottom - innerHeight) < 1');
    assert.ok(await evaluate('document.querySelector("#repo-panel").scrollWidth <= innerWidth'), path);
  }
  await go("/?embed=1");
  await until('location.search === "?embed=1" && document.querySelectorAll(".sd-ov").length === 14');
}

async function checkOrder() {
  await size(1440, 900);
  await go("/");
  await until('document.querySelectorAll(".sd-ov").length === 14');
  await evaluate(`window.names = (selector) => [...document.querySelectorAll(selector)].map(el => el.dataset.repo.split("/").pop());
    window.row = name => document.querySelector('#repo-choices [data-repo$="/'+name+'"]');
    window.saved = () => localStorage.getItem("specdock.repositories.v1");
    document.querySelector("#repo-filter").click()`);
  assert.deepEqual(await evaluate(`(async () => {
    const {project,moveSibling,repositoryPreferences} = await import("/assets/core/repositories.js");
    const key = "specdock.repositories.v1";
    localStorage.setItem(key,JSON.stringify({order:[null,{parent:"",keys:["bad"]},{parent:null,keys:[null,""]}]}));
    const invalid = repositoryPreferences().value.order;
    localStorage.removeItem(key);
    const rows = ["A","B","C"].map(repository=>({repository,parent:null}));
    const prefs = {excluded:[],order:[{parent:null,keys:["A","B","C","A"]},{parent:null,keys:["C"]}]};
    const absent = project([rows[0],rows[2]],prefs);
    const order = moveSibling(absent,null,"C","A");
    const names = () => project(rows,{excluded:[],order}).all.map(row=>row.repository);
    const restored = names();
    rows[1].parent="A";
    return [invalid,restored,names()];
  })()`),[null,["C","B","A"],["C","A","B"]]);
  const first = () => evaluate('names("#repo-choices [data-repo]").slice(0,5)');
  assert.deepEqual(await first(), ["a","billing","devices","keyboard","notify"]);
  const drag = async (from, to, cancel = "") => {
    const [start,end] = await evaluate(`[row("${from}").querySelector(".grip"),row("${to}")].map(el=>{
      const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}
    })`);
    await send("Input.dispatchMouseEvent",{type:"mousePressed",button:"left",buttons:1,clickCount:1,...start});
    await send("Input.dispatchMouseEvent",{type:"mouseMoved",button:"left",buttons:1,...end});
    if (cancel === "escape") await key("Escape");
    if (cancel === "storage") await evaluate(`const changed = JSON.parse(saved());
      changed.order[0].keys.reverse();
      localStorage.setItem("specdock.repositories.v1", JSON.stringify(changed))`);
    await send("Input.dispatchMouseEvent",{type:"mouseReleased",button:"left",clickCount:1,...end});
  };
  await drag("billing","notify");
  assert.deepEqual(await first(), ["a","devices","keyboard","notify","billing"]);
  assert.deepEqual(await evaluate('names(".sd-ov").slice(0,5)'), ["a","devices","keyboard","notify","billing"]);
  const original = await evaluate("saved()");
  await drag("devices","keyboard"); // a child is no sibling
  await drag("billing","a");
  await drag("billing","devices","escape");
  assert.equal(await evaluate("saved()"),original);
  await drag("billing","devices","storage"); // another tab changed the order meanwhile
  const changed = JSON.parse(original);
  changed.order[0].keys.reverse();
  assert.deepEqual(await evaluate("JSON.parse(saved())"),changed);
  await evaluate(`localStorage.setItem("specdock.repositories.v1",${JSON.stringify(original)});
    window.dispatchEvent(new StorageEvent("storage",{key:"specdock.repositories.v1"}));
    row("a").querySelector(".grip").focus()`);
  await key("ArrowDown");
  assert.deepEqual(await first(), ["repo-06","a","devices","keyboard","notify"]);
  assert.ok(await evaluate('row("a").contains(document.activeElement)'));
  await key("ArrowUp");
  const expected = ["a","devices","keyboard","notify","billing"];
  assert.deepEqual(await first(), expected);

  // every screen uses it, here and in another tab, and so does the grouping of the tasks
  const main = sessionId;
  const graph = await openTab(base + "/graph?embed=1");
  await until('document.querySelectorAll(".ax-repo").length === 14');
  assert.deepEqual(await evaluate('[...document.querySelectorAll(".ax-repo")].slice(0,5).map(el=>el.dataset.repo.split("/").pop())'), expected);
  await openTab(base + "/todos");
  await until('document.querySelectorAll(".td-card").length === 14');
  await evaluate('document.querySelector("[data-order=repository]").click()');
  const groups = 'names(".td-group[data-repo]").slice(0,5)';
  await evaluate('window.names = (selector) => [...document.querySelectorAll(selector)].map(el => el.dataset.repo.split("/").pop())');
  assert.deepEqual(await evaluate(groups), expected);
  sessionId = main;
  await evaluate('document.querySelector("#repo-name-order").click()');
  assert.deepEqual(await first(), ["a","billing","devices","keyboard","notify"]);
  assert.ok(await evaluate('document.querySelector("#repo-name-order").hidden'));
  sessionId = graph;
  await until('[...document.querySelectorAll(".ax-repo")][1].dataset.repo.endsWith("/billing")');
  sessionId = main;
  await evaluate('row("a").querySelector(".grip").focus()');
  await key("ArrowDown");

  // a new repository joins the end of its siblings and is shown
  await send("Page.bringToFront");
  await evaluate(`window.additions = [];
    const nativeFetch = fetch;
    window.fetch = async (url,...args) => {
      const response = await nativeFetch(url,...args);
      if (url !== "/api/v1/repositories") return response;
      const doc = await response.json();
      for (const name of additions) doc.repositories.unshift({...doc.repositories.at(-1),name,repository:"github.com/example/"+name,parent:null});
      return Response.json(doc);
    }`);
  await evaluate('additions.push("aa"); document.dispatchEvent(new Event("visibilitychange"))');
  await until('document.querySelectorAll(".sd-ov[data-chosen=\'true\']").length === 15');
  assert.equal(await evaluate('JSON.parse(saved()).order.find(row=>!row.parent).keys.at(-1)'),"github.com/example/aa");
}

async function checkStorage() {
  const chosen = (n) => until(`document.querySelectorAll(".sd-ov[data-chosen='true']").length === ${n}`);
  const first = sessionId;
  await size(1440, 900);
  await go("/");
  await chosen(14);
  // another tab of this browser follows; another profile and another server do not
  const second = await openTab(base + "/graph");
  await until('document.querySelectorAll(".ax-repo").length === 14');
  sessionId = first;
  await evaluate('document.querySelector("#repo-choices input").click()');
  sessionId = second;
  await until('document.querySelectorAll(".ax-repo").length === 13');
  await openTab(process.argv[6] + "/");
  await chosen(14);
  sessionId = undefined;
  const { browserContextId } = await send("Target.createBrowserContext");
  await openTab(base + "/", browserContextId);
  await chosen(14);
  sessionId = first;
  await evaluate('localStorage.setItem("specdock.repositories.v1", "{")');
  await send("Page.reload");
  await chosen(14);
  assert.deepEqual(await evaluate(`(async () => {
    const { repositoryPreferences, project } = await import("/assets/core/repositories.js");
    const key = "specdock.repositories.v1";
    const store = repositoryPreferences();
    const order = [{parent:null,keys:["missing"]}];
    localStorage.setItem(key, JSON.stringify({order,excluded:["missing","missing"]}));
    store.update(({excluded}) => ({excluded:[...excluded,"A"]}));
    const saved = JSON.parse(localStorage.getItem(key));
    const rows = ["A","B","C","D"].map((repository,i) => ({repository,parent:"ABC"[i-1]}));
    const parent = excluded => project(rows,{excluded}).selected.at(-1).parent;
    return [saved, project([{repository:"A"},{repository:"new"}],saved).count, parent(["B","C"]), parent(["A","B","C"])];
  })()`), [{excluded:["missing","A"],order:[{parent:null,keys:["missing"]}]},1,"A",null]);
  assert.deepEqual(await evaluate(`(async () => {
    const { repositoryPreferences } = await import("/assets/core/repositories.js");
    const key = "specdock.repositories.v1";
    localStorage.setItem(key, JSON.stringify({excluded:["missing","C"],order:[{parent:null,keys:["C"]}]}));
    const get = Storage.prototype.getItem;
    Storage.prototype.getItem = () => { throw new Error("denied") };
    const store = repositoryPreferences();
    store.update(({excluded}) => ({excluded:[...excluded,"A"]}));
    Storage.prototype.getItem = get;
    store.update(({excluded}) => ({excluded:[...excluded,"B"]}));
    return JSON.parse(localStorage.getItem(key));
  })()`), {excluded:["missing","C","A","B"],order:[{parent:null,keys:["C"]}]});
  // without storage the choice lasts for the page, says so, and is written once it can be
  await evaluate(`localStorage.clear(); window.dispatchEvent(new StorageEvent("storage", {key: null}));
    window.saveItem = Storage.prototype.setItem; Storage.prototype.setItem = () => { throw new DOMException("", "QuotaExceededError") };
    document.querySelector("#repo-none").click()`);
  await chosen(0);
  assert.ok(await evaluate('document.body.innerText.includes("保存できません")'));
  await evaluate(`Storage.prototype.setItem = window.saveItem; document.querySelectorAll("#repo-choices input")[1].click()`);
  await chosen(1);
  assert.equal(await evaluate('JSON.parse(localStorage.getItem("specdock.repositories.v1"))?.excluded.length'), 13);
  assert.ok(await evaluate('!document.body.innerText.includes("保存できません")'));
  await evaluate('document.querySelector("#repo-all").click()');
  assert.ok(requests.every(request => request.method === "GET" &&
    !/specdock.repositories|excluded|repo-choices/.test(decodeURIComponent(request.url) + (request.postData || ""))));

  // a list that cannot be read: an embedded page answers its host only after the first good one
  await send("Page.enable");
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `
    if (window !== parent) {
      const request = window.fetch;
      window.fetch = (url, opts) => url === "/api/v1/repositories" && !window.recovered
        ? Promise.reject(Error("unavailable")) : request(url, opts);
    }` });
  await evaluate(`window.replies = [];
    window.child = document.createElement("iframe");
    child.src = "/?embed=1";
    window.addEventListener("message", e => {
      if (e.source === child.contentWindow && e.data.source === "specdock") replies.push(e.data.type);
    });
    document.body.append(child);
    window.hello = () => child.contentWindow.postMessage({source:"host",v:1,type:"hello"}, location.origin)`);
  await send("Page.bringToFront");
  await until('child.contentDocument.body?.innerText.includes("一覧を読めません")');
  await evaluate("hello()");
  await evaluate("new Promise(resolve => setTimeout(resolve, 100))");
  assert.deepEqual(await evaluate("replies"), []);
  await evaluate('child.contentWindow.recovered = true; child.contentDocument.dispatchEvent(new Event("visibilitychange"))');
  await until('child.contentDocument.querySelectorAll(".sd-ov").length === 14');
  await until('replies.includes("ready") && replies.includes("navigated")');
  // a late answer never replaces a newer one, and a failure keeps the last list
  await evaluate(`window.normalFetch = fetch;
    window.fetch = (url, ...args) => url === "/api/v1/repositories" ?
      new Promise(resolve => { window.late = resolve }) : normalFetch(url, ...args);
    document.dispatchEvent(new Event("visibilitychange"));
    window.fetch = (url, ...args) => url === "/api/v1/repositories" ?
      Promise.resolve(Response.json({repositories:[]})) : normalFetch(url, ...args);
    document.dispatchEvent(new Event("visibilitychange"))`);
  await until('document.querySelector("#repo-filter").disabled && !document.querySelector(".sd-ov")');
  await evaluate(`window.fetch = normalFetch; document.dispatchEvent(new Event("visibilitychange"))`);
  await chosen(14);
  await evaluate(`late(Response.json({repositories:[]}));
    window.fetch = (url, ...args) => url === "/api/v1/repositories" ? Promise.reject(Error("unavailable")) : normalFetch(url, ...args);
    document.dispatchEvent(new Event("visibilitychange"))`);
  await until('document.body.innerText.includes("前回の一覧")');
  await chosen(14);
}

// The person's tasks: the order switch, one task and the way back, the summary, and the next task of the selection.
async function checkTasks() {
  await size(1440, 900);
  const list = sessionId;
  const filters = "?kind=work&tag=nav&closed=1";
  const cards = () => evaluate('[...document.querySelectorAll(".td-card")].map(el => el.pathname.split("/")[4])');
  await go("/todos" + filters);
  await until('document.querySelectorAll(".td-card").length === 14');
  assert.ok(await evaluate('!document.querySelector("#td-repo-btn")'), "no second repository selector");
  const urgent = await cards();
  assert.deepEqual(urgent.slice(0, 2).toSorted(), ["repo-10", "repo-11"], "overdue first");
  await evaluate('document.querySelector("[data-order=repository]").click()');
  assert.deepEqual((await cards()).slice(-4), ["repo-10", "repo-11", "repo-12", "repo-13"]);
  await send("Page.reload");
  await until('document.querySelector("[data-order=repository]")?.ariaPressed === "true"');
  await evaluate('document.querySelector("[data-order=urgency]").click()');
  assert.deepEqual(await cards(), urgent);

  await go("/todos");
  await until('!!document.querySelector(".td-sum")');
  const sum = 'document.querySelector(".td-sum")';
  assert.ok(await evaluate(sum + '.innerText.includes("公開の準備") && ' + sum + '.innerText.includes("残り 2／2")'));
  await evaluate(sum + '.querySelector("summary").click()');
  await sleep(5300); // a refresh keeps it open
  assert.ok(await evaluate(sum + ".open && " + sum + '.querySelectorAll("li a.td-ref").length === 2'));
  await evaluate(sum + '.querySelector("li a.td-ref").click()');
  await until('document.querySelector(".td-member")?.innerText.includes("「公開の準備」の 1番目")');

  // from one task the way back is always the list, with the same selection and filters
  await go("/r/github.com/example/repo-01/todos/t-0001");
  await until('!!document.querySelector(".sd-back")');
  assert.equal(await evaluate('document.querySelector(".sd-back").pathname'), "/todos");
  await go("/todos" + filters);
  await until('document.querySelectorAll(".td-card").length === 14');
  const other = await openTab(base + "/");
  await evaluate('document.querySelector("#repo-choices input").click()');
  sessionId = list;
  await until('document.querySelectorAll(".td-card").length === 13');
  assert.equal(await evaluate('document.querySelector(".td-counts b").innerText'), "13");
  await send("Page.bringToFront");
  await evaluate(`document.querySelector('.td-card[href*="/repo-01/"]').click()`);
  await until('!!document.querySelector("#td-answer") && !!document.querySelector(".td-next")');
  assert.deepEqual(await evaluate('Object.fromEntries(new URLSearchParams(document.querySelector(".sd-back").search))'),
    Object.fromEntries(new URLSearchParams(filters)));
  // Deliver an old list after the selection change, then let the real timer poll.
  await evaluate(`window.draft = document.querySelector("#td-answer");
    draft.value = "入力中"; draft.dispatchEvent(new Event("input",{bubbles:true}));
    const native = fetch;
    const item = (repo, id, status="open", kind="作業", tag="nav", today=true) => ({
      repository:"github.com/example/repo-" + repo, todo:{id,status,tags:[tag]},
      derived:{effective_status:status,answer_state:status === "answered" ? "pending" : "none",
        display_group:kind,list_group:today ? "今日まで・仕事が止まっている" : "急がない"}
    });
    const items = [
      item("01","t-0001"), item("03","t-0001"), item("04","t-0002","open","作業","nav",false),
      item("04","t-0003","answered"), item("04","t-0004","snoozed"),
      item("04","t-0005","open","確認"), item("04","t-0006","open","作業","else"),
      item("04","t-0007")
    ];
    window.reads = 0;
    window.fetch = (url,...args) => {
      if (url !== "/api/v1/todos?status=all") return native(url,...args);
      const response = Response.json({repositories:[],items});
      if (++reads === 2) return new Promise(resolve => { window.finishOld = () => resolve(response) });
      return Promise.resolve(response);
    };
    document.dispatchEvent(new Event("visibilitychange"))`);
  const nextPath = 'document.querySelector(".td-next")?.pathname';
  await until(nextPath + ' === "/r/github.com/example/repo-03/todos/t-0001"');
  await evaluate('document.dispatchEvent(new Event("visibilitychange"))');
  await until('!!window.finishOld');
  sessionId = other;
  await evaluate(`document.querySelector('#repo-choices input[value$="repo-03"]').click()`);
  sessionId = list;
  const expected = "/r/github.com/example/repo-04/todos/t-0007";
  await until(nextPath + ' === "' + expected + '"');
  await evaluate("finishOld(); void 0");
  await sleep(300);
  assert.equal(await evaluate(nextPath), expected);
  assert.ok(await evaluate('draft === document.querySelector("#td-answer") && draft.value === "入力中"'));
}

// iss-00821 T-03, T-04: the settings screen, two profiles on one server, the embedded shell and failed writes.
function NAME(i) { return "example/repo-" + String(i).padStart(2, "0") + ([2, 5, 8].includes(i) ? "x".repeat(90) : ""); }
function KEY(i) { return "github.com/" + NAME(i); }
function ROW(i) { return `document.querySelector('tr[data-repo="${KEY(i)}"]')`; }
function BOX(i) { return `document.querySelector('input[data-repo="${KEY(i)}"]')`; }

async function hiddenLink() {
  return evaluate('document.querySelector("#repo-hidden:not([hidden])")?.textContent ?? null');
}

async function overviewCards(count) {
  await until(`document.querySelectorAll(".sd-ov").length === ${count}`);
}

async function settingsTable(rows) {
  await until(`document.querySelectorAll(".st-table tbody tr").length === ${rows} && !document.querySelector("[data-sending]")`);
}

async function toggle(i, hidden) {
  await evaluate(`${BOX(i)}.click()`);
  await until(`${ROW(i)}?.dataset.hidden === "${hidden}" && !document.querySelector("[data-sending]") && !${BOX(i)}.disabled`);
}

async function checkSettings() {
  const other = process.argv[6];
  await size(1440, 900);
  const first = sessionId;
  await send("Page.navigate", { url: base + "/" });
  await overviewCards(11);
  assert.equal(await hiddenLink(), "表示しない 3件（全体の設定）");
  assert.ok(await evaluate('!!document.querySelector("#settings-link[aria-label=全体の設定]")'), "gear");
  await evaluate('document.querySelector("#repo-filter").click(); document.querySelector("#repo-hidden").click()');
  await until('location.pathname === "/settings"');
  await settingsTable(14);
  const table = await evaluate(`(() => {
    const rows = [...document.querySelectorAll(".st-table tbody tr")];
    return {
      keys: rows.map(row => row.dataset.repo),
      locked: rows.filter(row => row.dataset.locked === "true").map(row => row.dataset.repo),
      lockedBox: document.querySelector('input[data-repo="${KEY(9)}"]').disabled,
      reason: document.querySelector('tr[data-repo="${KEY(9)}"] .st-reason').textContent,
      lockIcon: !!document.querySelector('tr[data-repo="${KEY(9)}"] .st-icon svg'),
      tags: rows.filter(row => row.querySelector(".st-tag")?.textContent === "表示しない").map(row => row.dataset.repo),
      faded: getComputedStyle(document.querySelector('tr[data-repo="${KEY(10)}"] .st-name')).opacity,
      note: document.querySelector(".st-note").textContent,
      fits: document.documentElement.scrollWidth <= innerWidth,
      wrapped: rows.filter(row => row.dataset.repo.length > 100 && row.querySelector(".st-name span").offsetHeight > 30).length,
    };
  })()`);
  const order = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13].map(KEY).sort();
  assert.deepEqual(table.keys, [...order, KEY(9)], "name order, the settings-hidden row last");
  assert.deepEqual(table.locked, [KEY(9)]);
  assert.ok(table.lockedBox && table.lockIcon && table.reason.includes("画面からは戻せません"));
  assert.deepEqual(table.tags.sort(), [KEY(10), KEY(11), KEY(9)].sort());
  assert.ok(Number(table.faded) < 1, "a hidden row is faded");
  assert.ok(table.note.includes("すべてのブラウザー") && table.note.includes("登録と同期は続きます"));
  assert.ok(table.fits);
  assert.equal(table.wrapped, 3, "long names wrap");

  // A second profile has its own choice and order; the settings reach it on its next listing.
  sessionId = undefined;
  const { browserContextId } = await send("Target.createBrowserContext");
  const second = await openTab(base + "/", browserContextId);
  await size(1440, 900);
  await overviewCards(11);
  await evaluate('document.querySelector("#repo-filter").click(); document.querySelector(\'#repo-choices input[value$="repo-03"]\').click()');
  await until('document.querySelectorAll(".sd-ov[data-chosen=\'true\']").length === 10');
  await evaluate('document.querySelector(\'#repo-choices [data-repo$="repo-04"] .grip\').focus()');
  await key("ArrowUp");
  await until('document.querySelector("#repo-name-order").hidden === false');
  const secondOrder = await evaluate('[...document.querySelectorAll(".sd-ov")].map(card => card.dataset.repo)');
  sessionId = first;
  await toggle(0, true);
  sessionId = second;
  await send("Page.reload");
  await overviewCards(10);
  for (const path of ["/", "/graph", "/todos"]) {
    await send("Page.navigate", { url: base + path });
    await until('!!document.querySelector("#repo-filter") && document.querySelectorAll("#repo-choices input").length === 10');
    const gone = await evaluate(`(() => {
      const choices = [...document.querySelectorAll("#repo-choices input")].map(box => box.value);
      return [...choices, document.querySelector("#view").innerText].join("\\n");
    })()`);
    assert.ok(!gone.includes("repo-00") && !gone.includes("repo-10") && !gone.includes("repo-09"), path);
  }
  assert.equal((await fetchStatus("/r/github.com/example/repo-00/")), 404);
  sessionId = first;
  await toggle(0, false);
  sessionId = second;
  await send("Page.navigate", { url: base + "/" });
  await overviewCards(11);
  assert.deepEqual(await evaluate('[...document.querySelectorAll(".sd-ov")].map(card => card.dataset.repo)'), secondOrder,
    "the second profile's exclusion and order come back");
  assert.ok(await evaluate('document.querySelector(\'.sd-ov[data-repo$="repo-03"]\').dataset.chosen !== "true"'));

  // Narrow, dark, touch and keyboard.
  sessionId = first;
  await size(390, 844);
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "dark" }] });
  await settingsTable(14);
  assert.ok(await evaluate("document.documentElement.scrollWidth <= innerWidth"), "narrow settings fit");
  await tap(`input[data-repo="${KEY(10)}"]`);
  await until(`${ROW(10)}?.dataset.hidden === "false" && !document.querySelector("[data-sending]")`);
  await evaluate(`${BOX(11)}.focus()`);
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: " ", code: "Space", windowsVirtualKeyCode: 32, text: " " });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: " ", code: "Space", windowsVirtualKeyCode: 32 });
  await until(`${ROW(11)}?.dataset.hidden === "false" && !document.querySelector("[data-sending]")`);
  assert.equal(await evaluate("document.activeElement.dataset.repo"), KEY(11), "focus stays on the row");
  await send("Emulation.setEmulatedMedia", { features: [] });
  await size(1440, 900);
  await send("Page.navigate", { url: base + "/" });
  await overviewCards(13);
  assert.equal(await hiddenLink(), "表示しない 1件（全体の設定）");

  // Embedded: neither the gear nor the link nor the settings; another origin cannot write.
  await send("Page.navigate", { url: base + "/?embed=1" });
  await overviewCards(13);
  assert.ok(await evaluate('!document.querySelector("#settings-link") && document.querySelector("#repo-hidden").hidden'));
  assert.equal(await fetchStatus("/settings?embed=1"), 404);
  await send("Page.navigate", { url: base + "/" });
  await overviewCards(13);
  await evaluate(`const frame = document.createElement("iframe"); frame.id = "probe"; frame.src = "/"; document.body.append(frame); void 0`);
  await until('!!document.querySelector("#probe").contentDocument?.querySelector("#repo-filter")');
  assert.ok(await evaluate('!document.querySelector("#probe").contentDocument.querySelector("#settings-link")'), "framed shell");
  assert.equal(await evaluate(`fetch("${other}/api/v1/settings/repositories", {method: "POST", headers: {"Content-Type": "application/json", "X-SpecDock-Dashboard": "1"}, body: "{}"}).then(() => "sent", () => "refused")`), "refused");
  assert.equal(await evaluate(`fetch("${other}/api/v1/settings/repositories", {headers: {"X-SpecDock-Dashboard": "1"}}).then(() => "read", () => "refused")`), "refused");

  // Twice pressed, a lost answer and a failed reread: never sent again by itself.
  await send("Page.navigate", { url: base + "/settings" });
  await settingsTable(14);
  await evaluate(`window.posts = 0; const real = window.fetch; window.realFetch = real;
    window.fetch = (url, init) => { if (init?.method === "POST") window.posts += 1; return real(url, init); }; void 0`);
  await evaluate(`${BOX(1)}.click(); ${BOX(1)}.click(); void 0`);
  await until(`${ROW(1)}?.dataset.hidden === "true" && !document.querySelector("[data-sending]")`);
  assert.equal(await evaluate("window.posts"), 1, "a second press while sending sends nothing");
  await evaluate(`window.fetch = (url, init) => { if (init?.method === "POST") { window.posts += 1;
      return window.realFetch(url, init).then(() => { throw new TypeError("lost"); }); } return window.realFetch(url, init); }; void 0`);
  await evaluate(`${BOX(1)}.click(); void 0`);
  await until('document.querySelector(".st-warning")?.textContent.includes("反映されたかどうかは分かりません")');
  assert.ok(await evaluate('[...document.querySelectorAll(".st-table input")].every(box => box.disabled)'), "stopped until reread");
  assert.equal(await evaluate(`${ROW(1)}.dataset.hidden`), "true", "no success shown");
  await evaluate(`window.fetch = (url, init) => (String(url).includes("settings") ? Promise.reject(new TypeError("down")) : window.realFetch(url, init)); void 0`);
  await evaluate('document.querySelector(".st-reread").click(); void 0');
  await until('document.querySelector(".st-warning")?.textContent.includes("読み直せません")');
  assert.ok(await evaluate('[...document.querySelectorAll(".st-table input")].every(box => box.disabled)'), "still stopped");
  await sleep(5500);
  assert.equal(await evaluate("window.posts"), 2, "never resent");
  await evaluate(`window.fetch = window.realFetch; document.querySelector(".st-reread").click(); void 0`);
  await until(`!document.querySelector(".st-warning") && ${ROW(1)}?.dataset.hidden === "false" && !${BOX(1)}.disabled`);

  // A stale row (changed in another tab) is refused with 409 and stops until reread.
  // Pause this tab's rereads first, so its row stays the one read before the other tab writes.
  await evaluate(`window.fetch = (url, init) => (init?.method ? window.realFetch(url, init) : Promise.reject(new TypeError("paused"))); void 0`);
  const stale = await openTab(base + "/");
  await send("Page.navigate", { url: base + "/settings" });
  await settingsTable(14);
  await toggle(2, true);
  sessionId = first;
  assert.equal(await evaluate(`${ROW(2)}.dataset.hidden`), "false", "this tab still shows the old row");
  await evaluate(`window.fetch = window.realFetch; ${BOX(2)}.click(); void 0`);
  await until('document.querySelector(".st-warning")?.textContent.includes("ほかの場所で状態が変わった")');
  await evaluate('document.querySelector(".st-reread").click(); void 0');
  await until(`!document.querySelector(".st-warning") && ${ROW(2)}?.dataset.hidden === "true"`);
  await toggle(2, false);
  sessionId = stale;
  await send("Page.close");
  await sleep(200);

  // The other server has no settings file: zero hides the link, and every repository can come back.
  sessionId = first;
  await send("Page.navigate", { url: other + "/settings" });
  await settingsTable(14);
  await toggle(10, false);
  await toggle(11, false);
  await send("Page.navigate", { url: other + "/" });
  await overviewCards(14);
  assert.equal(await hiddenLink(), null, "no link at zero");
  await send("Page.navigate", { url: other + "/settings" });
  await settingsTable(14);
  for (let i = 0; i < 14; i++) await toggle(i, true);
  await send("Page.navigate", { url: other + "/" });
  await until('document.querySelector("#repo-hidden")?.textContent === "表示しない 14件（全体の設定）"');
  await evaluate('document.querySelector("#repo-filter").click(); document.querySelector("#repo-hidden").click()');
  await until('location.pathname === "/settings"');
  await settingsTable(14);
  await toggle(4, false);
  await send("Page.navigate", { url: other + "/" });
  await overviewCards(1);
  sessionId = undefined;
  await send("Target.disposeBrowserContext", { browserContextId });
}

async function fetchStatus(path) {
  return evaluate(`fetch("${base}${path}").then(response => response.status)`);
}
