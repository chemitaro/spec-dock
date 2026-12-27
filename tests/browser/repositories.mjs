import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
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
  const checks = { settings: checkSettings, screens: checkScreens, order: checkOrder, storage: checkStorage, tasks: checkTasks, pages: checkPages, whole: checkWhole };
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

// The first page, the shared selection, the structure of every chosen repository, the range and the links of earlier versions.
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

  // every chosen repository is read once and drawn, with nothing to unfold
  await tab("/graph");
  const drawn = 'document.querySelectorAll(".ax-repo[data-kind=graph] .ax-body").length';
  await until(drawn + " === 13");
  assert.equal(structures(), 13);
  assert.ok(await evaluate('!document.querySelector(".ax-repo [aria-expanded]")'));
  await until('!!document.querySelector(".sd-search")'); // the search covers what was read

  // "all" ends with the screen; the read structure is used again
  const range = 'document.querySelector(".gx-world")?.dataset.range';
  assert.equal(await evaluate(range), "now");
  await evaluate('document.querySelector("[data-act=range][data-range=all]").click()');
  await until(range + ' === "all"');
  await tab("/todos");
  await until('!!document.querySelector(".td-card")');
  await tab("/graph");
  await until(drawn + " === 13");
  assert.equal(await evaluate(range), "now");
  assert.equal(structures(), 13, "a structure already read is not read again");
  await evaluate('document.querySelector("[data-act=range][data-range=next]").click()');
  await send("Page.reload");
  await until(range + ' === "next"');
  await evaluate('document.querySelector("[data-act=range][data-range=now]").click()');
  await until(drawn + " === 13");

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
  const { repos, ...query } = await evaluate("Object.fromEntries(new URLSearchParams(location.search))");
  assert.deepEqual(query, { focus: "epic-00001", at: "github.com/example/repo-00" });
  assert.match(repos, /^all-example\/repo-01,/);
  assert.equal(await evaluate(FILTER), "表示中 2 / 14 リポジトリ");
  assert.ok(await evaluate('!!document.querySelector("[data-unfocus$=repo-00]")'));
  await go("/r/github.com/example/repo-01/todos");
  await until('location.pathname === "/todos" && document.querySelectorAll(".td-card").length === 3');
  // the parts of the schedule are open, below one axis, and the range is the structure's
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
  await until('location.search === "?embed=1&repos=all" && document.querySelectorAll(".sd-ov").length === 14');
}

// Every chosen repository in the structure and the schedule at once: eight of different sizes, one unreadable. What the
// reader looks at keeps its place while others arrive; a folded part of the schedule shows one bar over its Issues.
async function checkWhole() {
  const all = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"];
  const query = (names) => "?repos=all" + all.filter((n) => !names.includes(n)).map((n, i) => (i ? "," : "-") + "example/" + n).join("");
  await size(1500, 1000);
  await send("Network.enable");
  await send("Page.enable");
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `
    const real = window.fetch, held = JSON.parse(sessionStorage.held || "[]");
    window.release = {};
    window.reads = { now: 0, most: 0, ended: 0 };
    window.fetch = async (url, init) => {
      const [, name] = /example\\/([a-z]+)\\/(?:structure|gantt)/.exec(url) || [];
      if (!name) return real(url, init);
      reads.most = Math.max(reads.most, ++reads.now);
      try {
        if (held.includes(name)) await new Promise((resolve, reject) => {
          release[name] = () => { held.splice(held.indexOf(name), 1); resolve(); };
          init?.signal?.addEventListener("abort", () => { reads.ended++; reject(init.signal.reason); }, { once: true });
        });
        return await real(url, init);
      } finally { reads.now--; }
    };
    window.spot = (selector) => {
      const r = document.querySelector(selector).getBoundingClientRect();
      const world = document.querySelector(".gx-world")?.style.transform.split("scale")[1] ?? "";
      return [Math.round(r.left), Math.round(r.top), world].join(" ");
    };
    // every place an element had, frame by frame, until the returned function is called
    window.follow = (selector) => {
      const seen = new Set();
      let on = true;
      const look = () => { seen.add(document.querySelector(selector) ? spot(selector) : "missing"); if (on) requestAnimationFrame(look); };
      look();
      window.followed = () => { on = false; return [...seen]; };
    };` });
  const hold = (...names) => evaluate(`sessionStorage.held = JSON.stringify(${JSON.stringify(names)})`);
  const kinds = 'Object.fromEntries([...document.querySelectorAll(".ax-repo")].map(el => [el.dataset.repo.split("/").pop(), el.dataset.kind]))';
  const settled = 'reads.now === 0 && !document.querySelector("#view [aria-busy=true]")';
  const whole = async (names) => {
    await until(`document.querySelectorAll(".ax-repo").length === ${names.length} && ${settled}`);
    assert.deepEqual(await evaluate(kinds), Object.fromEntries(names.map((n) => [n, n === "foxtrot" ? "failed" : "graph"])));
  };

  // one, three, all, and all again after a reload and another tab
  await go("/");
  await until('!!document.querySelector(".sd-ov")');
  for (const names of [["delta"], ["alpha", "bravo", "charlie"], all]) {
    await go("/graph" + query(names));
    await until(`document.querySelector("#repo-filter")?.textContent.includes("${names.length} / 8")`);
    await whole(names);
  }
  assert.ok(await evaluate("reads.most") <= 3);
  assert.ok(await evaluate('document.querySelectorAll("[data-repo$=delta] .gx-box").length') > 200);
  await send("Page.reload");
  await sleep(300);
  await whole(all);

  // a zoom of the reader's own; another choice, the range's tab and back keep the place
  const box = "[data-repo$=bravo] .gx-box";
  await evaluate('document.querySelector("[data-act=zout]").click()');
  const place = await evaluate(`spot("${box}")`);
  await evaluate(`follow("${box}"); document.querySelector('#repo-choices [data-repo$="/alpha"] input').click()`);
  await whole(all.slice(1));
  await evaluate(`document.querySelector('#repo-choices [data-repo$="/alpha"] input').click()`);
  await whole(all);
  assert.deepEqual(await evaluate("followed()"), [place]);
  await tab("/board");
  await until('!!document.querySelector(".sd-card")');
  await tab("/graph");
  await until("!!document.querySelector('.ax-repo')");
  await whole(all);
  assert.equal(await evaluate(`spot("${box}")`), place);

  // the first one is slow: what came before it stays where it is
  await hold("alpha", "charlie");
  await go("/graph" + query(["alpha", "bravo", "charlie"]));
  await until(`!!document.querySelector("${box}")`);
  assert.equal((await evaluate(kinds)).alpha, "loading");
  await evaluate(`follow("${box}"); release.charlie(); release.alpha()`);
  await whole(["alpha", "bravo", "charlie"]);
  await sleep(300);
  assert.equal((await evaluate("followed()")).length, 1);

  // leaving ends the reads that are left
  await hold("alpha", "bravo", "charlie");
  await go("/graph?repos=all");
  await until("reads.now === 3");
  await tab("/todos");
  await until("reads.now === 0 && reads.ended === 3");

  // the schedule: every part is open; a slow part above does not push away the row that is read
  await hold("alpha");
  await go("/gantt?repos=all");
  const part = (name) => `document.querySelector('.gt-repo[data-repo$="/${name}"]')`;
  await until(`["bravo", "delta", "hotel"].every(n => document.querySelector('.gt-repo[data-repo$="/' + n + '"] .gt-unit'))`);
  assert.ok(await evaluate(`!${part("alpha")}.querySelector(".gt-unit")`));
  assert.ok(await evaluate('reads.most <= 3 && !document.querySelector(".gt-row[data-kind=issue], .gt-row[data-kind=epic]")'));
  await evaluate(`${part("alpha")}.querySelector("[data-fold]").click()`);
  assert.ok(await evaluate(`!!${part("alpha")}.querySelector(".gt-total-note[aria-busy=true]")`));
  await evaluate(`${part("alpha")}.querySelector("[data-fold]").click()`);
  await evaluate('document.querySelector("[data-expand]").click()');
  await until('document.querySelectorAll(".gt-unit").length > 300');
  const row = await evaluate(`(() => {
    ${part("delta")}.querySelectorAll('.gt-row[data-kind="issue"]')[20].scrollIntoView({ block: "center" });
    return '[data-repo$=delta] [data-row="' + ${part("delta")}.querySelectorAll('.gt-row[data-kind="issue"]')[20].dataset.row + '"]';
  })()`);
  await sleep(100);
  const before = await evaluate(`spot('${row}')`);
  await evaluate("release.alpha()");
  await until(`!!${part("alpha")}.querySelector(".gt-unit") && ${settled}`);
  await sleep(100);
  assert.equal(await evaluate(`spot('${row}')`), before);

  // folded: one bar from the first to the last Issue, as the open rows show them
  const extent = `(() => {
    const cells = [...${part("delta")}.querySelectorAll('.gt-row[data-kind="issue"] .gt-cell')].map(el => el.getBoundingClientRect());
    return [cells.length, Math.min(...cells.map(r => r.left)), Math.max(...cells.map(r => r.right))];
  })()`;
  const [count, left, right] = await evaluate(extent);
  assert.ok(count > 200);
  await evaluate(`${part("delta")}.querySelector("[data-fold]").click()`);
  const bar = await evaluate(`(() => {
    const el = ${part("delta")}.querySelector(".gt-total"), r = el.getBoundingClientRect();
    return { left: r.left - 3, right: r.right + 3, label: el.getAttribute("aria-label"), top: r.top, rows: ${part("delta")}.querySelectorAll(".gt-unit").length };
  })()`);
  assert.deepEqual([bar.left, bar.right, bar.rows], [left, right, 0]);
  assert.ok(bar.label.startsWith(`Issue ${count}件`), bar.label);
  assert.ok(bar.top > 0 && bar.top < 1000, "the folded heading stays in view");
  await evaluate(`${part("foxtrot")}.querySelector("[data-fold]").click()`);
  assert.ok(await evaluate(`!!${part("foxtrot")}.querySelector('.gt-total-note[role="alert"]')`));
  await evaluate(`${part("delta")}.querySelector("[data-fold]").click()`);
  await until(`${part("delta")}.querySelectorAll(".gt-unit").length > 200`);
  await evaluate(`${part("delta")}.querySelector("[data-fold]").click()`);
  await hold();
  await send("Page.reload");
  await until(`!!${part("delta")}?.querySelector(".gt-unit")`);
  await size(390, 844);
  for (const path of ["/graph?repos=all", "/gantt?repos=all"]) {
    await hold();
    await go(path);
    await until(`location.pathname === "${path.split("?")[0]}" && !!document.querySelector(".ax-repo, .gt-repo") && ${settled}`);
    assert.ok(await fits(), path);
  }
  // The count and the bar are both readable at the initial horizontal position.
  await until(`!!${part("delta")}?.querySelector(".gt-unit")`);
  await evaluate(`${part("delta")}.querySelector("[data-fold]").click()`);
  assert.ok(await evaluate(`(() => {
    const head = ${part("delta")}.querySelector(".gt-repo-head");
    const bar = head.querySelector(".gt-total").getBoundingClientRect();
    const number = [...head.querySelectorAll("span")].find(el => el.textContent === "${count}件");
    const r = number.getBoundingClientRect();
    return r.width > 0 && r.left >= 0 && r.right <= innerWidth && (r.right <= bar.left || r.left >= bar.right);
  })()`), "the count fits beside the bar");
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
    const {project,moveSibling} = await import("/assets/core/repositories.js");
    const rows = ["A","B","C"].map(repository=>({repository,parent:null}));
    const prefs = {excluded:[],order:[{parent:null,keys:["A","B","C","A"]},{parent:null,keys:["C"]}]};
    const absent = project([rows[0],rows[2]],prefs);
    const order = moveSibling(absent,null,"C","A");
    const names = () => project(rows,{excluded:[],order}).all.map(row=>row.repository);
    const restored = names();
    rows[1].parent="A";
    return [restored,names()];
  })()`),[["C","B","A"],["C","A","B"]]);
  const first = () => evaluate('names("#repo-choices [data-repo]").slice(0,5)');
  assert.deepEqual(await first(), ["a","billing","devices","keyboard","notify"]);
  const drag = async (from, to, cancel = "") => {
    const [start,end] = await evaluate(`[row("${from}").querySelector(".grip"),row("${to}")].map(el=>{
      const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}
    })`);
    await send("Input.dispatchMouseEvent",{type:"mousePressed",button:"left",buttons:1,clickCount:1,...start});
    await send("Input.dispatchMouseEvent",{type:"mouseMoved",button:"left",buttons:1,...end});
    if (cancel === "escape") await key("Escape");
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
  await evaluate('row("a").querySelector(".grip").focus()');
  await key("ArrowDown");
  assert.deepEqual(await first(), ["repo-06","a","devices","keyboard","notify"]);
  assert.ok(await evaluate('row("a").contains(document.activeElement)'));
  await key("ArrowUp");
  const expected = ["a","devices","keyboard","notify","billing"];
  assert.deepEqual(await first(), expected);

  // every screen uses it, a page opened later starts with it, and so does the grouping of the tasks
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
  await sleep(300); // the page already open keeps its own order
  assert.deepEqual(await evaluate('[...document.querySelectorAll(".ax-repo")].slice(0,5).map(el=>el.dataset.repo.split("/").pop())'), expected);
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
  assert.ok(await evaluate('new URLSearchParams(location.search).get("repos_order").split(";").find(group => !group.includes(":")).endsWith(",aa")'));
  assert.ok(!(await evaluate("saved()")).includes("/aa"), "only a person's change is where the next page starts");
}

async function checkStorage() {
  const chosen = (n) => until(`document.querySelectorAll(".sd-ov[data-chosen='true']").length === ${n}`);
  const first = sessionId;
  await size(1440, 900);
  await go("/");
  await chosen(14);
  // an open page never follows another one, and another profile and another server share nothing
  const second = await openTab(base + "/graph");
  await until('document.querySelectorAll(".ax-repo").length === 14');
  sessionId = first;
  await evaluate('document.querySelector("#repo-choices input").click()');
  await chosen(13);
  sessionId = second;
  await sleep(300);
  assert.equal(await evaluate('document.querySelectorAll(".ax-repo").length'), 14);
  await openTab(process.argv[6] + "/");
  await chosen(14);
  sessionId = undefined;
  const { browserContextId } = await send("Target.createBrowserContext");
  await openTab(base + "/", browserContextId);
  await chosen(14);
  sessionId = first;
  await evaluate('localStorage.setItem("specdock.repositories.v1", "{"); sessionStorage.setItem("specdock.repositories.v1", "{"); history.replaceState(null, "", "/?repos=x&repos_order=%E0")');
  await send("Page.reload");
  await chosen(14);
  // without storage the choice lasts in the address, the page says so, and it is written once it can be
  await evaluate(`localStorage.clear(); sessionStorage.clear();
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
  await evaluate('document.querySelector("#repo-choices input").click()');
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
  await evaluate(`document.querySelector('#repo-choices input[value$="repo-03"]').click()`);
  const expected = "/r/github.com/example/repo-04/todos/t-0007";
  await until(nextPath + ' === "' + expected + '"');
  await evaluate("finishOld(); void 0");
  await sleep(300);
  assert.equal(await evaluate(nextPath), expected);
  assert.ok(await evaluate('draft === document.querySelector("#td-answer") && draft.value === "入力中"'));
}

// Two pages side by side in one browser: each keeps its own choice and order through every screen.
async function checkPages() {
  const total = 14;
  const keep = (numbers) => evaluate(`document.querySelector("#repo-none").click();
    for (const n of ${JSON.stringify(numbers)}) [...document.querySelectorAll("#repo-choices input")].find(box => box.value.includes("/repo-" + n)).click()`);
  // The chosen repositories in their order, as the panel (which every screen draws with) has them.
  const view = () => evaluate(`[...document.querySelectorAll("#repo-choices input")].filter(box => box.checked).map(box => box.value.match(/repo-\\d\\d/)[0])`);
  const params = () => evaluate('location.search.slice(location.search.indexOf("repos="))');
  const ready = async (path) => {
    await until(`location.pathname === ${JSON.stringify(path)} && !!document.querySelector("#repo-choices input") && !!document.querySelector("#view").childElementCount`);
  };
  const follow = (selector) => evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
  const moveUp = async (n) => {
    await evaluate(`document.querySelector("#repo-panel").hidden = false; document.querySelector('#repo-choices [data-repo*="/repo-${n}"] .grip').focus()`);
    await key("ArrowUp");
  };
  await size(1440, 900);
  const first = await openTab(base + "/");
  await size(1440, 900);
  const second = await openTab(base + "/");
  await size(1440, 900);
  await ready("/");
  sessionId = first;
  await ready("/");
  const length = await evaluate("history.length");
  await keep(["01", "03", "04"]);
  await moveUp("04");
  sessionId = second;
  assert.equal((await view()).length, total, "the other page does not change");
  await keep(["10", "11"]);
  await moveUp("11");
  const want = { [first]: ["repo-01", "repo-04", "repo-03"], [second]: ["repo-11", "repo-10"] };
  const address = {};
  for (const page of [first, second]) {
    sessionId = page;
    assert.deepEqual(await view(), want[page]);
    address[page] = await params();
    assert.match(address[page], /^repos=all-example\/repo-00,repo-0.*&repos_order=example\/repo-00,/);
  }
  sessionId = first;
  assert.equal(await evaluate("history.length"), length, "a change adds no history entry");
  if (process.env.SPECDOCK_SHOT) {
    await evaluate('document.querySelector("#repo-panel").hidden = false; document.querySelector(".rp-note").scrollIntoView({block: "end"})');
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(process.env.SPECDOCK_SHOT, Buffer.from(data, "base64"));
  }

  const same = async (page, label) => {
    assert.deepEqual(await view(), want[page], label);
    assert.equal(await params(), address[page], label);
  };
  for (const page of [first, second]) {
    sessionId = page;
    await send("Page.bringToFront");
    for (const path of ["/graph", "/gantt", "/board", "/timeline", "/todos", "/"]) {
      await tab(path);
      await ready(path);
      await same(page, path);
      await send("Page.reload");
      await sleep(200);
      await ready(path);
      await same(page, "reload " + path);
    }
    // a detail of one repository, its tabs, and the ways back
    await tab("/board");
    await until('!!document.querySelector("a.sd-card")');
    await follow("a.sd-card");
    await until('!!document.querySelector(".sd-pn.is-open .is-primary")');
    await follow(".sd-pn.is-open .is-primary");
    await until('location.pathname.includes("/scopes/") && !!document.querySelector("a.sd-tab")');
    await same(page, "scope");
    await follow('a.sd-tab[aria-selected="false"]');
    await until('new URLSearchParams(location.search).get("tab") !== "summary"');
    await same(page, "scope tab");
    await follow(".sd-back");
    await ready("/board");
    await same(page, "back link");
    await tab("/todos");
    await until('!!document.querySelector(".td-card")');
    await follow(".td-card");
    await until('location.pathname.includes("/todos/") && !!document.querySelector(".sd-back")');
    await same(page, "task");
    await follow(".sd-back");
    await ready("/todos");
    await same(page, "task list");
    await follow("#settings-link");
    await until('location.pathname === "/settings" && !!document.querySelector(".st-table")');
    assert.equal(await params(), address[page], "settings");
    await follow(".brand__link");
    await ready("/");
    await same(page, "brand");
    // a link of a chat, in the same page: no parameter, so the tab's own choice
    await go("/r/github.com/example/repo-05" + "x".repeat(90) + "/todos/t-0001");
    await until('location.pathname.includes("/todos/") && !!document.querySelector(".sd-back")');
    await same(page, "a link without the parameter");
    await go("/");
    await ready("/");
    await same(page, "a screen without the parameter");
  }

  // the browser's Back after a change on another document: the latest choice of the page, not the old address
  await tab("/board");
  await until('!!document.querySelector("a.sd-card")');
  await go("/r/github.com/example/repo-10/scopes/iss-00002?repos=all");
  await until('!!document.querySelector("a.sd-tab")');
  assert.equal((await view()).length, 14, "a pasted address wins over the tab");
  await keep(["10", "11"]);
  const latest = [await view(), await params()];
  await evaluate("history.back()");
  await ready("/board");
  await until(`location.search.endsWith(${JSON.stringify(latest[1])})`);
  assert.deepEqual(await view(), latest[0], "browser Back");
  // and inside one document
  await tab("/graph");
  await ready("/graph");
  await keep(["12"]);
  const one = await params();
  await evaluate("history.back()");
  await ready("/board");
  await until(`location.search.endsWith(${JSON.stringify(one)})`);
  assert.deepEqual(await view(), ["repo-12"]);

  // the choice changes on a task: the filters the way back leads to stay with the entry, also after a reload
  await go("/todos?tag=nav");
  await until('!!document.querySelector(".td-card")');
  await follow(".td-card");
  await until('location.pathname.includes("/todos/") && !!document.querySelector(".sd-back")');
  await keep(["12", "13"]);
  await send("Page.reload");
  await sleep(200);
  await until('!!document.querySelector(".sd-back")');
  assert.equal(await evaluate('new URLSearchParams(document.querySelector(".sd-back").search).get("tag")'), "nav");

  // the first page is as it was; its address opens the same in a new page, which is independent afterwards
  sessionId = first;
  await same(first, "after all the other page did");
  const copied = await evaluate("location.href");
  const third = await openTab(copied);
  await ready("/");
  await same(first, "the copied address");
  await keep(["06"]);
  sessionId = first;
  await same(first, "independent of the copy");
  // a link opened in a new tab (no opener, so no shared sessionStorage)
  const known = new Set((await targets()).map(({ targetId }) => targetId));
  await send("Page.bringToFront");
  const point = await evaluate(`(() => { const r = document.querySelector('.tabs a[href^="/todos"]').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; })()`);
  for (const type of ["mousePressed", "mouseReleased"]) await send("Input.dispatchMouseEvent", { type, button: "middle", clickCount: 1, ...point });
  let opened;
  for (let i = 0; i < 100 && !opened; i++) {
    await sleep(80);
    opened = (await targets()).find(({ targetId, type }) => type === "page" && !known.has(targetId));
  }
  assert.ok(opened, "the link opened a tab");
  sessionId = undefined;
  ({ sessionId } = await send("Target.attachToTarget", { targetId: opened.targetId, flatten: true }));
  await ready("/todos");
  await same(first, "a link in a new tab");
  // a new page with neither starts from the last change made anywhere
  await openTab(base + "/");
  await ready("/");
  assert.deepEqual(await view(), ["repo-06"]);
  sessionId = third;
  assert.deepEqual(await view(), ["repo-06"]);
}
async function targets() {
  const page = sessionId;
  sessionId = undefined;
  const call = send("Target.getTargets");
  sessionId = page;
  return (await call).targetInfos;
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
