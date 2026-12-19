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
async function checkMenu(id, count) {
  const result = await evaluate(`(() => {
    const menu = document.getElementById("${id}");
    const box = menu.getBoundingClientRect();
    const names = [...menu.querySelectorAll("a span")];
    return {
      fits: box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight &&
        document.documentElement.scrollWidth <= innerWidth && menu.scrollWidth <= menu.clientWidth,
      labels: names.slice(1).map(n => n.innerText),
      nested: names[2].getBoundingClientRect().left > names[1].getBoundingClientRect().left,
      wrapped: names.filter(n => n.textContent.length > 80 && n.offsetHeight > names[1].offsetHeight &&
        n.scrollWidth <= n.clientWidth).length,
    };
  })()`);
  assert.ok(result.fits, "menu must fit the viewport");
  const labels = Array.from({ length: count }, (_, i) => "example/repo-" + String(i).padStart(2, "0") +
    ([2, 5, 8].includes(i) ? "x".repeat(90) : ""));
  labels.splice(1, 0, labels.splice(7, 1)[0]);
  assert.deepEqual(result.labels, labels);
  assert.ok(result.nested);
  assert.equal(result.wrapped, 3);
}

try {
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  ({ sessionId } = await send("Target.attachToTarget", { targetId, flatten: true }));
  if (process.argv[5] === "issue821") await checkSettings();
  else if (process.argv[5] === "order") await checkOrder();
  else if (process.argv[5] === "orderTasks") await checkTaskOrder();
  else if (process.argv[5] === "issue819") {
    await checkBands();
    await checkSelection();
    await checkStorage();
  } else if (process.argv[5] === "tasks") await checkTaskSelection();
  else {
    if (count === 14) await checkSwitcher();
    await checkTodos();
  }
} finally {
  sessionId = undefined;
  await send("Browser.close");
  await exited;
  rmSync(profile, { recursive: true, force: true });
}

async function checkSwitcher() {
  await size(1440, 900);
  await send("Page.navigate", { url: base + "/r/github.com/example/repo-00/" });
  await until('!!document.querySelector("#repo-btn")');
  await evaluate('document.querySelector("#repo-btn").click()');
  await checkMenu("repo-menu", 14);
  await size(390, 480);
  await checkMenu("repo-menu", 14);
  await key("Escape");
  assert.equal(await evaluate("document.activeElement.id"), "repo-btn");
  await key("ArrowUp");
  const last = 'document.querySelector("#repo-menu li:last-child a")';
  await until('document.activeElement === ' + last);
  const top = await evaluate('document.querySelector("#repo-menu").scrollTop');
  assert.ok(top > 0);
  await evaluate('window.previousMenu = document.querySelector("#repo-menu"); void 0');
  await until('!window.previousMenu.isConnected');
  assert.ok(await evaluate('document.activeElement === ' + last + ' && document.querySelector("#repo-menu").scrollTop === ' + top));
  await key("Enter");
  await until('location.pathname === "/r/github.com/example/repo-13/" && document.querySelector("#repo-btn")?.innerText.includes("13")');
  await send("Page.navigate", { url: base + "/" });
  await until('!!document.querySelector("#repo-filter")');
  await evaluate(`document.querySelector("#repo-filter").click();
    [...document.querySelectorAll("#repo-choices input")].slice(-5).forEach(box => box.click());
    document.querySelector("#repo-btn").click()`);
  await checkMenu("repo-menu", 14);
  assert.deepEqual(await evaluate(`(() => {
    const links = [...document.querySelectorAll("#repo-menu a")];
    return links.slice(10).map(a => [getComputedStyle(a).color !== getComputedStyle(links[9]).color, a.pathname, a.textContent]);
  })()`), Array.from({ length: 5 }, (_, i) => {
    const name = "example/repo-" + String(i + 9).padStart(2, "0");
    return [true, "/r/github.com/" + name + "/", name];
  }));
  await evaluate('document.querySelector("#repo-reset").click()');
  await send("Page.navigate", { url: base + "/r/github.com/example/repo-00/board" });
  await until('!!document.querySelector(".sd-board-page a.sd-card")');
  await evaluate('document.querySelector(".sd-board-page a.sd-card").click()');
  await until('document.querySelector(".sd-pn.is-open")?.getBoundingClientRect().top < 215');
  await evaluate('document.querySelector("#repo-btn").focus()');
  await key("ArrowUp");
  assert.ok(await evaluate(`(() => {
    const link = ${last};
    const r = link.getBoundingClientRect();
    return link.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
  })()`), "the open detail sheet must not cover the last repository");
  await key("Tab");
  assert.equal(await evaluate('document.querySelector("#repo-btn").ariaExpanded'), "false");
  await send("Page.navigate", { url: base + "/?embed=1" });
  await until('location.search === "?embed=1" && !!document.querySelector("#repo-btn")');
  assert.ok(await evaluate('!document.querySelector("#repo-btn").offsetWidth'));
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
async function checkTodos() {
  const filters = "?kind=todo&tag=nav&closed=1";
  const selected = "github.com/example/repo-08" + "x".repeat(90);
  await size(1440, 900);
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });
  await send("Page.navigate", { url: base + "/todos" + filters });
  await until('!!document.querySelector(".td-card")');
  const button = 'document.querySelector("#td-repo-btn")';
  assert.equal(await evaluate(button + "?.innerText"), "リポジトリ：すべて（" + count + "件）");
  await evaluate(button + ".click()");
  await checkMenu("td-repo-menu", count);
  await evaluate('document.querySelector("h1").click()');
  assert.equal(await evaluate(button + ".ariaExpanded"), "false");
  await evaluate(button + ".click()");
  await key("Escape");
  assert.equal(await evaluate("document.activeElement.id"), "td-repo-btn");
  await key("ArrowUp");
  assert.ok(await evaluate('document.activeElement === document.querySelector("#td-repo-menu li:last-child a")'));
  await key("Escape");
  await key("ArrowUp");
  await key("Tab");
  assert.equal(await evaluate(button + ".ariaExpanded"), "false");
  await size(390, 844);
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "dark" }] });
  await send("Emulation.setTouchEmulationEnabled", { enabled: true });
  await tap("#td-repo-btn");
  await until(button + '.ariaExpanded === "true"');
  await checkMenu("td-repo-menu", count);
  assert.ok(await evaluate('document.querySelector("#td-repo-menu").getBoundingClientRect().bottom >= innerHeight - 16'));
  await tap("#td-repo-menu li:nth-child(10) a");
  await until('document.querySelectorAll(".td-card").length === 1');
  assert.equal(await evaluate('new URLSearchParams(location.search).get("repo")'), selected);
  await evaluate('document.querySelector(".td-card").click()');
  await until('!!document.querySelector("textarea#td-answer")');
  assert.equal(await evaluate("location.pathname"), "/r/" + selected + "/todos/t-0001");
  await evaluate('document.querySelector(".sd-back").click()');
  await until('location.pathname === "/todos" && !!document.querySelector("#td-repo-btn")');
  assert.ok(await evaluate(button + '.textContent.includes("repo-08")'));
  assert.deepEqual(await evaluate('Object.fromEntries(new URLSearchParams(location.search))'),
    { repo: selected, kind: "todo", tag: "nav", closed: "1" });
  assert.equal(await evaluate(button + ".ariaExpanded"), "false");
  await evaluate(button + ".focus()");
  await key("ArrowDown");
  await key("Enter");
  await until('document.querySelectorAll(".td-card").length === ' + count);
  assert.deepEqual(await evaluate('Object.fromEntries(new URLSearchParams(location.search))'), { kind: "todo", tag: "nav", closed: "1" });
  await send("Page.navigate", { url: base + "/todos?embed=1&repo=missing" });
  await until('location.search.includes("missing") && !!document.querySelector("#td-repo-btn")');
  assert.equal(await evaluate('document.querySelectorAll(".td-card").length'), 0);
  await evaluate(button + ".click()");
  await key("Enter");
  await until('location.search === "?embed=1" && !!document.querySelector(".td-card")');
  await send("Page.navigate", { url: base + "/r/github.com/example/repo-00/todos" });
  await until('location.pathname.startsWith("/r/") && !!document.querySelector(".td-card")');
  assert.ok(await evaluate('!document.querySelector("#td-repo-btn")'));
}

async function checkBands() {
  await size(390, 844);
  for (const path of ["/", "/graph", "/todos"]) {
    await send("Page.navigate", { url: base + path });
    await until(`location.pathname === "${path}" && document.querySelectorAll("#repo-choices input").length === 14`);
    await evaluate('document.querySelector("#repo-filter").click()');
    await until('document.querySelector("#repo-panel").getBoundingClientRect().bottom === innerHeight');
    assert.ok(await evaluate('document.querySelector("#repo-panel").scrollWidth <= innerWidth'));
    await evaluate('[...document.querySelectorAll("#repo-choices input")].slice(-5).forEach(box => box.click())');
    const checkBand = async (n) => {
      assert.equal(await evaluate('document.querySelector("#repo-filter").innerText.trim()'), n + "/14");
      assert.equal(await evaluate('document.querySelector(".repo-band span").textContent'),
        "絞り込み中：14件のうち " + n + "件を表示 · 名前順 · このブラウザーのみ");
      assert.ok(await evaluate('document.documentElement.scrollWidth <= innerWidth'));
    };
    await checkBand(9);
    await evaluate('document.querySelector("#repo-none").click()');
    await checkBand(0);
    assert.equal(await evaluate('document.querySelector(".repo-empty").innerText'), "表示するリポジトリを選んでいません");
    await evaluate('document.querySelector("#repo-filter").click()');
    assert.ok(await evaluate('document.querySelector("#repo-panel").hidden'));
    await evaluate('document.querySelector("#repo-edit").click()');
    assert.ok(await evaluate('!document.querySelector("#repo-panel").hidden'));
    await evaluate('document.querySelector("#repo-choices input").click()');
    await checkBand(1);
    await evaluate('document.querySelector("#repo-reset").click()');
    assert.ok(await evaluate('!document.querySelector(".repo-band, .repo-empty") && !document.querySelector("#repo-filter").innerText.includes("/14")'));
  }
}

async function checkSelection() {
  await size(1440, 900);
  await send("Page.navigate", { url: base + "/" });
  await until('document.querySelectorAll(".sd-ov").length === 14');
  assert.ok(await evaluate('!!document.querySelector("#repo-filter")'), "cross repository filter");
  await evaluate(`document.querySelector("#repo-filter").click();
    [...document.querySelectorAll("#repo-choices input[type=checkbox]")].slice(-5).forEach(box => box.click())`);
  await until('document.querySelectorAll(".sd-ov").length === 9');
  assert.equal(await evaluate('document.querySelector("#repo-filter").innerText.trim()'), "9/14");
  await evaluate(`const search = document.querySelector("#repo-search"); search.value = "repo-07";
    search.dispatchEvent(new Event("input")); document.querySelector("#repo-none").click()`);
  assert.ok(await evaluate('document.body.innerText.includes("表示するリポジトリを選んでいません")'));
  await evaluate('document.querySelector("#repo-choices label:not([hidden]) input").click()');
  assert.equal(await evaluate('document.querySelector(".sd-ov").dataset.repo'), "github.com/example/repo-07");
  await send("Page.navigate", { url: base + "/?embed=1" });
  await until('location.search && document.querySelectorAll(".sd-ov").length === 1');
  await evaluate('document.querySelector("#repo-reset").click()');
  await until('document.querySelectorAll(".sd-ov").length === 14 && !document.querySelector("#repo-reset")');
  assert.deepEqual(await evaluate(`(async () => {
    const { project } = await import("/assets/core/repositories.js");
    const rows = ["A","B","C","D"].map((repository,i) => ({repository,parent:"ABC"[i-1]}));
    const parent = excluded => project(rows,{excluded}).selected.at(-1).parent;
    const result = [parent(["B","C"]),parent(["A","B","C"])];
    rows[0].parent = "D";
    return [...result, parent(["B","C"])];
  })()`), ["A",null,null]);
}

async function openTab(url, browserContextId) {
  sessionId = undefined;
  const { targetId } = await send("Target.createTarget", { url, browserContextId });
  ({ sessionId } = await send("Target.attachToTarget", { targetId, flatten: true }));
  await until('!!document.querySelector("#repo-filter")');
  return sessionId;
}

async function checkStorage() {
  const first = sessionId;
  const gantt = await openTab(base + "/");
  await send("Page.navigate", {url: base + "/r/github.com/example/repo-00/gantt"});
  await until('!!document.querySelector(".gt-stage")');
  await evaluate('window.originalTools = document.querySelector(".gt-tools")');
  sessionId = first;
  await evaluate('document.querySelector("#repo-choices input").click()');
  sessionId = gantt;
  await until('!!document.querySelector(".repo-separator")');
  assert.ok(await evaluate('originalTools.isConnected'), "the individual Gantt panel stays mounted");
  sessionId = first;
  await evaluate('document.querySelector("#repo-reset").click()');
  const graph = await openTab(base + "/graph");
  await send("Network.enable");
  // At this width the ten siblings fit four per row at depth 3 and five at depth 1.
  await size(1120, 900);
  await send("Page.reload");
  const wraps = 'window.specdockArrangeAudit().wraps["github.com/example/repo-04"]';
  const fourth = 'document.querySelector(".ax-repo[data-repo$=repo-04]")';
  await until(fourth + '?.dataset.depth === "3" && !!document.querySelector(".ax-repo[data-repo$=repo-07] .gx-box")');
  await until(wraps);
  const nested = await evaluate(wraps);
  await evaluate(`for (let i = 0; i < 2; i++) {
    document.querySelector(".ax-repo[data-repo$=repo-07] .gx-box")
      .dispatchEvent(new KeyboardEvent("keydown",{key:"Enter",bubbles:true}));
  }`);
  await until('!!document.querySelector(".gx[data-panel=open]")');
  await evaluate(`for (const id of ["07","03"]) document.querySelector('#repo-choices input[value$="repo-' + id + '"]').click()`);
  await until(fourth + '?.dataset.depth === "1" && !document.querySelector(".gx[data-panel=open]")');
  await until(wraps);
  const promoted = await evaluate(wraps);
  assert.notEqual(promoted, nested, "promoted repository uses the wider row");
  await send("Page.reload");
  await until(fourth + '?.dataset.depth === "1" && ' + wraps);
  assert.equal(await evaluate(wraps), promoted, "same wrapping as a fresh visit");
  await evaluate('document.querySelector("#repo-choices input").click()');
  await until(fourth + '?.dataset.depth === "0"');
  await evaluate('document.querySelector("#repo-reset").click()');
  await until(fourth + '?.dataset.depth === "3"');
  const range = 'document.querySelector(".gx-world").dataset.range';
  for (const denied of ["setItem", "getItem"]) {
    await evaluate(`window.testingRange = true;
      const denyStorage = () => { throw new DOMException("", "SecurityError") };
      if ("${denied}" === "setItem") Storage.prototype.setItem = denyStorage;
      document.querySelector('button[data-act="range"][data-range="all"]').click()`);
    if (denied === "getItem") {
      assert.equal(await evaluate('JSON.parse(localStorage.getItem("specdock.allgraph.v1")).range'), "all");
      await evaluate("Storage.prototype.getItem = denyStorage");
    }
    assert.equal(await evaluate(range), "all");
    await evaluate('document.querySelector("#repo-choices input").click()');
    assert.equal(await evaluate(range), "all", denied + " denied after excluding one repository");
    await evaluate('document.querySelector("#repo-none").click(); document.querySelector("#repo-reset").click()');
    assert.equal(await evaluate(range), "all", denied + " denied after restoring all repositories");
    await send("Page.reload");
    await until('!window.testingRange && document.querySelectorAll(".ax-repo").length === 14');
    assert.equal(await evaluate(range), denied === "getItem" ? "all" : "next");
  }
  assert.ok(requests.some(request => request.url.endsWith("/structure")));
  assert.ok(requests.every(request => request.method === "GET" &&
    !/specdock.repositories|excluded|repo-choices/.test(decodeURIComponent(request.url) + (request.postData || ""))));
  await size(390, 844);
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "dark" }] });
  await send("Emulation.setTouchEmulationEnabled", { enabled: true });
  await until('document.querySelectorAll(".ax-repo").length === 14 && matchMedia("(prefers-color-scheme: dark)").matches');
  await tap("#repo-filter");
  await until('document.querySelector("#repo-panel").getBoundingClientRect().bottom === innerHeight');
  assert.ok(await evaluate('document.querySelector("#repo-panel").scrollWidth <= innerWidth'));
  await tap("#repo-choices input");
  await until('document.querySelectorAll(".ax-repo").length === 13');
  assert.ok(await evaluate('!document.querySelector(".ax-repo[data-repo$=repo-00]")'));
  sessionId = first;
  await until('document.querySelectorAll(".sd-ov").length === 13');
  await openTab(process.argv[6] + "/");
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov").length'), 14);
  sessionId = undefined;
  sessionId = undefined;
  const { browserContextId } = await send("Target.createBrowserContext");
  await openTab(base + "/", browserContextId);
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov").length'), 14);
  sessionId = first;
  await evaluate('localStorage.removeItem("specdock.repositories.v1")');
  sessionId = graph;
  await until('!document.querySelector("#repo-reset")');
  await evaluate('document.querySelector("#repo-none").click()');
  await until('!!document.querySelector(".repo-empty")');
  await evaluate('document.querySelector("#repo-reset").click()');
  sessionId = first;
  await evaluate('localStorage.setItem("specdock.repositories.v1", "{")');
  await send("Page.reload");
  await until('document.querySelectorAll(".sd-ov").length === 14');
  assert.deepEqual(await evaluate(`(async () => {
    const { repositoryPreferences, project } = await import("/assets/core/repositories.js");
    const key = "specdock.repositories.v1";
    const store = repositoryPreferences();
    const order = [{parent:null,keys:["missing"]}];
    localStorage.setItem(key, JSON.stringify({order,excluded:["missing","missing"]}));
    store.update(({excluded}) => ({excluded:[...excluded,"A"]}));
    const saved = JSON.parse(localStorage.getItem(key));
    const count = project([{repository:"A"},{repository:"new"}],saved).count;
    return [saved,count];
  })()`), [{excluded:["missing","A"],order:[{parent:null,keys:["missing"]}]},1]);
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
  await evaluate(`localStorage.clear(); window.saveItem = Storage.prototype.setItem; Storage.prototype.setItem = () => { throw new DOMException("", "QuotaExceededError") };
    document.querySelector("#repo-filter").click(); document.querySelector("#repo-none").click()`);
  assert.ok(await evaluate('document.body.innerText.includes("保存できません") && !!document.querySelector(".repo-empty")'));
  await evaluate('document.querySelector("#repo-choices input").click()');
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov").length'), 1);
  await evaluate(`Storage.prototype.setItem = window.saveItem;
    document.querySelectorAll("#repo-choices input")[1].click()`);
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov").length'), 2);
  assert.equal(await evaluate('JSON.parse(localStorage.getItem("specdock.repositories.v1"))?.excluded.length'), 12);
  assert.ok(await evaluate('!document.body.innerText.includes("保存できません")'));
  sessionId = graph;
  await until('document.querySelectorAll(".ax-repo").length === 2');
  sessionId = first;
  await evaluate('document.querySelector("#repo-reset").click()');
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
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `
    Storage.prototype.getItem = () => { throw new Error("denied") };
    const request = window.fetch;
    window.fetch = (url, opts) => {
      if (url === "/api/v1/repositories" && !window.recover) return Promise.reject(Error("unavailable"));
      return request(url, opts);
    };` });
  await send("Page.reload");
  await until('document.body?.innerText.includes("一覧を読めません")');
  assert.ok(await evaluate('!document.querySelector(".repo-empty")'));
  await send("Page.bringToFront");
  await evaluate('window.recover = true; document.dispatchEvent(new Event("visibilitychange"))');
  await until('document.querySelectorAll(".sd-ov").length === 14');
  await evaluate(`window.normalFetch = fetch;
    window.fetch = (url, ...args) => url === "/api/v1/repositories" ?
      new Promise(resolve => { window.late = resolve }) : normalFetch(url, ...args);
    document.dispatchEvent(new Event("visibilitychange"));
    window.fetch = (url, ...args) => url === "/api/v1/repositories" ?
      Promise.resolve(Response.json({repositories:[]})) : normalFetch(url, ...args);
    document.dispatchEvent(new Event("visibilitychange"))`);
  await until('document.querySelector("#repo-filter").disabled && !document.querySelector(".repo-empty")');
  await evaluate(`window.fetch = normalFetch; document.dispatchEvent(new Event("visibilitychange"))`);
  await until('document.querySelectorAll(".sd-ov").length === 14');
  await evaluate('late(Response.json({repositories:[]})); window.recover = false; document.dispatchEvent(new Event("visibilitychange"))');
  await until('document.body.innerText.includes("前回の一覧")');
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov").length'), 14);
}

async function checkTaskSelection() {
  await size(1440, 900);
  const list = sessionId;
  const filters = "?kind=todo&tag=nav&closed=1";
  await send("Page.navigate", {url: base + "/todos" + filters});
  await until('document.querySelectorAll(".td-card").length === 14');
  assert.deepEqual(await evaluate(`(async () => {
    const { selectedTasks, turns } = await import("/assets/views/todos/logic.js");
    const item = (repository, status="open", kind="todo", tag="nav", overdue=false) => ({
      repository, todo:{id:"t-0001",kind,status,tags:[tag]},
      derived:{effective_status:status,answer_state:status === "answered" ? "pending" : "none",overdue}
    });
    const doc = selectedTasks({
      items:[item("A"),item("B"),item("C","open","todo","nav",true),item("A","answered"),
        item("A","snoozed"),item("C","open","check"),item("C","open","todo","else")],
      repositories:[{repository:"B",status:"unreadable"},{repository:"A",status:"unreadable"}]
    },new Set(["A","C"]));
    const result = turns(doc,{kind:"todo",tag:"nav",closed:true});
    return [result.unanswered.map(row=>row.repository),result.counts.overdue,
      result.agent[0].key,result.other[0].key,doc.repositories.map(row=>row.repository)];
  })()`), [["C","A"],1,"pending","snoozed",["A"]]);
  await evaluate('document.querySelector("#td-repo-btn").click()');
  await key("ArrowDown");
  await sleep(5300);
  assert.equal(await evaluate('document.activeElement.closest("ul")?.id'), "td-repo-menu");
  await key("Enter");
  await until('document.querySelectorAll(".td-card").length === 1');
  const other = await openTab(base + "/");
  await evaluate('document.querySelector("#repo-choices input").click()');
  sessionId = list;
  await until('document.querySelectorAll(".td-card").length === 0');
  assert.equal(await evaluate('document.querySelector(".td-counts b").innerText'), "0");
  await evaluate('document.querySelector("#td-repo-btn").click()');
  await key("Enter");
  await until('document.querySelectorAll(".td-card").length === 13');
  assert.equal(await evaluate('document.querySelector(".td-counts b").innerText'), "13");
  await send("Page.bringToFront");
  await evaluate(`document.querySelector('.td-card[href*="/repo-01/"]').click()`);
  await until('!!document.querySelector("#td-answer") && !!document.querySelector(".td-next")');
  // Deliver an old cross-repository list after the selection change, then let the real timer poll.
  await evaluate(`window.draft = document.querySelector("#td-answer");
    draft.value = "入力中"; draft.dispatchEvent(new Event("input",{bubbles:true}));
    const native = fetch;
    const item = (repo, id, status="open", kind="todo", tag="nav", overdue=true) => ({
      repository:"github.com/example/repo-" + repo, todo:{id,kind,status,tags:[tag]},
      derived:{effective_status:status,answer_state:status === "answered" ? "pending" : "none",overdue}
    });
    const items = [
      item("01","t-0001"), item("03","t-0001"), item("04","t-0002","open","todo","nav",false),
      item("04","t-0003","answered"), item("04","t-0004","snoozed"),
      item("04","t-0005","open","check"), item("04","t-0006","open","todo","else"),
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
  const reads = await evaluate('finishOld(); window.reads');
  assert.equal(await evaluate(nextPath), expected);
  await sleep(5200);
  assert.ok(await evaluate("window.reads > " + reads));
  assert.equal(await evaluate(nextPath), expected);
  assert.ok(await evaluate('draft === document.querySelector("#td-answer") && draft.value === "入力中"'));
  assert.deepEqual(await evaluate('Object.fromEntries(new URLSearchParams(document.querySelector(".sd-back").search))'),
    Object.fromEntries(new URLSearchParams(filters)));
  assert.ok(await evaluate('!document.querySelector("#repo-filter")'));
  sessionId = other;
  await send("Page.navigate", {url: base + "/todos?repo=github.com%2Fexample%2Frepo-01&tag=nav"});
  await until('!!document.querySelector(".td-card")');
  await evaluate('document.querySelector("#repo-none").click()');
  await until('!!document.querySelector(".repo-empty")');
  await evaluate('document.querySelector("#view a[data-nav]").click()');
  await until('location.search === "?tag=nav" && !!document.querySelector(".repo-empty")');
  await send("Page.navigate", {url: base + "/r/github.com/example/repo-00/todos"});
  await until('!!document.querySelector(".td-card") && !document.querySelector("#repo-filter")');
}

async function checkOrder() {
  await size(1440, 900);
  await send("Page.navigate", {url:base + "/"});
  await until('document.querySelectorAll(".sd-ov").length === 14');
  assert.ok(await evaluate('!!document.querySelector("#repo-sort")'), "order control");
  await evaluate(`window.names = (selector) => [...document.querySelectorAll(selector)].map(el => el.dataset.repo.split("/").pop());
    window.row = name => document.querySelector('#repo-order [data-repo$="/'+name+'"]');
    window.saved = () => localStorage.getItem("specdock.repositories.v1");
    document.querySelector("#repo-sort").click()`);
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
  const first = () => evaluate('names("#repo-order [data-repo]").slice(0,5)');
  assert.deepEqual(await first(), ["a","billing","devices","keyboard","notify"]);
  assert.ok(await evaluate('row("a").querySelector(".up").disabled && row("notify").querySelector(".down").disabled'));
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
    if (cancel === "update") await evaluate('document.querySelector("#repo-choices input").click()');
    await send("Input.dispatchMouseEvent",{type:"mouseReleased",button:"left",clickCount:1,...end});
  };
  await drag("billing","notify");
  assert.deepEqual(await first(), ["a","devices","keyboard","notify","billing"]);
  const original = await evaluate("saved()");
  await drag("devices","keyboard");
  await drag("billing","a");
  await drag("billing","devices","escape");
  assert.equal(await evaluate("saved()"),original);
  await drag("billing","devices","storage");
  const changed = JSON.parse(original);
  changed.order[0].keys.reverse();
  assert.deepEqual(await evaluate("JSON.parse(saved())"),changed);
  await evaluate(`localStorage.setItem("specdock.repositories.v1",${JSON.stringify(original)});
    window.dispatchEvent(new StorageEvent("storage",{key:"specdock.repositories.v1"}))`);
  await drag("billing","devices","update");
  assert.deepEqual(await evaluate("JSON.parse(saved()).order"),JSON.parse(original).order);
  await evaluate('document.querySelector("#repo-reset").click(); row("a").querySelector(".down").focus()');
  await send("Input.dispatchKeyEvent",{type:"keyDown",key:"Enter",windowsVirtualKeyCode:13,text:"\r"});
  assert.deepEqual(await first(), ["repo-06","a","devices","keyboard","notify"]);
  assert.ok(await evaluate('row("a").contains(document.activeElement)'));
  await evaluate(`row("a").querySelector(".up").click();
    document.querySelector('#repo-choices input[value$="/devices"]').click()`);
  assert.ok(await evaluate('row("devices").textContent.includes("外している")'));
  await evaluate('row("devices").querySelector(".down").click()');
  const promoted = ["a","notify","keyboard","billing"];
  assert.deepEqual(await evaluate('names(".sd-ov").slice(0,4)'),promoted);
  assert.deepEqual(await evaluate('[...document.querySelectorAll("#repo-choices input")].slice(0,5).map(el=>el.value.split("/").pop())'),
    ["a","notify","devices","keyboard","billing"]);
  assert.ok(await evaluate('document.querySelector(".repo-band").textContent.includes("手動順")'));
  const main = sessionId;
  const restored = ["a","notify","devices","keyboard","billing"];
  const tasks = await openTab(base + "/todos");
  const graph = await openTab(base + "/graph?embed=1");
  async function checkSharedOrder(expected, count) {
    sessionId = tasks;
    await until(`document.querySelectorAll("#td-repo-menu a").length === ${count + 1}`);
    for (const id of ["repo-menu","td-repo-menu"]) {
      const choices = await evaluate(`[...document.querySelectorAll("#${id} a span")].slice(1).map(el=>el.textContent.split("/").pop())`);
      assert.deepEqual(choices.slice(0,expected.length),expected);
      if (count === 13) assert.equal(choices.indexOf("devices"),id === "repo-menu" ? 13 : -1);
    }
    assert.deepEqual(await evaluate('[...document.querySelectorAll("#repo-choices input")].slice(0,5).map(el=>el.value.split("/").pop())'),restored);
    sessionId = graph;
    await until(`document.querySelectorAll(".ax-repo").length === ${count} &&
      window.specdockArrangeAudit?.()?.busy === false && !!document.querySelector('[data-act="arrange"]:enabled')`);
    const frames = () => evaluate(`[...document.querySelectorAll(".ax-repo")].slice(0,${expected.length}).map(el=>el.dataset.repo.split("/").pop())`);
    assert.deepEqual(await frames(),expected);
    await evaluate(`window.previousArrange = specdockArrangeAudit().last;
      document.querySelector('[data-act="arrange"]').click()`);
    await until(`(() => {
      const a = specdockArrangeAudit();
      return !a.busy && !a.pending && !a.intent && a.plan?.kind === "fit" &&
        a.last?.kind === "fit" && a.last !== window.previousArrange && a.last.scale > 0;
    })()`);
    assert.deepEqual(await frames(),expected);
    const boxes = await evaluate("specdockArrangeAudit().frames");
    const siblings = expected.slice(1).filter(name=>count === 13 || name !== "keyboard");
    const coords = siblings.map(name=>boxes["github.com/example/"+name]);
    for (let i=1; i<coords.length; i++) {
      const [x,y] = coords[i], [,top,right,bottom] = coords[i-1];
      assert.ok(y >= bottom || (y === top && x >= right), JSON.stringify(coords));
    }
  }
  await checkSharedOrder(promoted,13);
  await evaluate(`document.querySelector('#repo-choices input[value$="/devices"]').click()`);
  await checkSharedOrder(restored,14);
  sessionId = main;
  await send("Page.bringToFront");
  await until('document.querySelectorAll(".sd-ov").length === 14');
  assert.deepEqual(await evaluate('names(".sd-ov").slice(0,5)'),["a","notify","devices","keyboard","billing"]);
  await send("Page.reload");
  await until('document.querySelectorAll(".sd-ov").length === 14');
  assert.equal(await evaluate('document.querySelectorAll(".sd-ov")[1].dataset.repo'),"github.com/example/notify");
  await evaluate(`window.additions = [];
    const nativeFetch = fetch;
    window.fetch = async (url,...args) => {
      const response = await nativeFetch(url,...args);
      if (url !== "/api/v1/repositories") return response;
      const doc = await response.json();
      for (const name of additions) doc.repositories.unshift({...doc.repositories.at(-1),name,repository:"github.com/example/"+name,parent:null});
      return Response.json(doc);
    }`);
  for (const name of ["aa","aaa"]) {
    await evaluate(`additions.push("${name}"); document.dispatchEvent(new Event("visibilitychange"))`);
    await until(`document.querySelectorAll(".sd-ov").length === 14 + additions.length`);
    assert.equal(await evaluate('JSON.parse(localStorage.getItem("specdock.repositories.v1")).order.find(row=>!row.parent).keys.at(-1)'),"github.com/example/"+name);
  }
  await evaluate('document.querySelector("#repo-choices input").click(); document.querySelector("#repo-name-order").click()');
  assert.deepEqual(await evaluate('JSON.parse(localStorage.getItem("specdock.repositories.v1"))'),{excluded:["github.com/example/a"],order:null});
  sessionId = undefined;
  const {browserContextId} = await send("Target.createBrowserContext");
  await openTab(base + "/",browserContextId);
  assert.equal(await evaluate('localStorage.getItem("specdock.repositories.v1")'),null);
  await size(390,844);
  await send("Emulation.setEmulatedMedia",{features:[{name:"prefers-color-scheme",value:"dark"}]});
  await send("Emulation.setTouchEmulationEnabled",{enabled:true});
  // Storage becomes readable again after a move. Keep absent slots and unrelated groups.
  for (const [savedRoots, expectedRoots] of [
    [["a","absent","repo-06"], ["repo-06","absent","a"]],
    [["repo-06","a","repo-07"], ["repo-06","a","repo-07"]],
  ]) {
    await evaluate(`const key = "specdock.repositories.v1", prefix = "github.com/example/";
      localStorage.setItem(key, JSON.stringify({excluded:[],order:[
        {parent:null, keys:${JSON.stringify(savedRoots)}.map(n=>prefix+n)},
        {parent:prefix+"a", keys:["notify","devices","billing"].map(n=>prefix+n)}
      ]}));
      window.get = Storage.prototype.getItem;
      Storage.prototype.getItem = () => {throw Error("denied")};
      document.querySelector("#repo-sort").click();
      document.querySelector("#repo-order .down").click();
      if (!document.querySelector(".sd-ov").dataset.repo.endsWith("/repo-06")) throw Error("move missing");
      Storage.prototype.getItem = window.get;
      document.querySelector("#repo-choices input").click()`);
    assert.deepEqual(await evaluate(`JSON.parse(localStorage.getItem("specdock.repositories.v1")).order.slice(0,2)
      .map(group=>group.keys.slice(0,3).map(k=>k.split("/").pop()))`),
      [expectedRoots,["notify","devices","billing"]]);
    await evaluate('localStorage.clear()');
    await send("Page.reload");
    await until('document.querySelectorAll(".sd-ov").length === 14');
  }
  await evaluate('Storage.prototype.setItem = () => {throw Error("denied")}');
  await tap("#repo-sort");
  await until('document.querySelector("#repo-order").getBoundingClientRect().bottom === innerHeight');
  assert.ok(await evaluate('document.querySelector("#repo-order").scrollWidth <= innerWidth'));
  await tap("#repo-order .down");
  await until('document.querySelector(".sd-ov").dataset.repo.endsWith("/repo-06")');
  await tap("#repo-order .down");
  assert.ok(await evaluate('document.querySelector(".sd-ov").dataset.repo.endsWith("/a") && document.body.innerText.includes("保存できません")'));
}

async function checkTaskOrder() {
  await size(1440,900);
  await send("Page.navigate",{url:base + "/todos"});
  await until('document.querySelectorAll(".td-card").length === 9');
  const tasks = sessionId;
  const summary = () => evaluate(`[
    [...document.querySelectorAll(".td-card")].map(el=>el.pathname),
    document.querySelector(".td-counts").textContent,
    [...document.querySelectorAll(".td-group")].map(el=>el.dataset.group)
  ]`);
  const before = await summary();
  assert.deepEqual(before[2],["overdue","later"]);
  await evaluate('document.querySelector(".td-card").click()');
  await until('!!document.querySelector(".td-next")');
  const next = await evaluate('document.querySelector(".td-next").pathname');
  assert.equal(next,before[0][1]);
  assert.ok(await evaluate('!document.querySelector("#repo-sort")'));
  await openTab(base + "/todos");
  await until('document.querySelectorAll(".td-card").length === 9');
  await evaluate('document.querySelector("#repo-sort").click(); document.querySelector("#repo-order .down").click()');
  assert.deepEqual(await summary(),before);
  for (const id of ["repo-menu","td-repo-menu"]) {
    assert.deepEqual(await evaluate(`[...document.querySelectorAll("#${id} a span")].slice(1,4).map(el=>el.textContent)`),
      ["example/repo-01","example/repo-00","example/repo-07"]);
  }
  sessionId = tasks;
  await until('document.querySelector("#repo-menu a:nth-child(1)") && document.querySelectorAll("#repo-menu a")[1].textContent.includes("repo-01")');
  assert.equal(await evaluate('document.querySelector(".td-next").pathname'),next);
}

// iss-00821 T-03, T-04: the settings screen, two profiles on one server, the embedded shell and failed writes.
function NAME(i) { return "example/repo-" + String(i).padStart(2, "0") + ([2, 5, 8].includes(i) ? "x".repeat(90) : ""); }
function KEY(i) { return "github.com/" + NAME(i); }
function ROW(i) { return `document.querySelector('tr[data-repo="${KEY(i)}"]')`; }
function BOX(i) { return `document.querySelector('input[data-repo="${KEY(i)}"]')`; }

async function hiddenLink() {
  return evaluate('document.querySelector("#repo-menu .repo-hidden")?.textContent ?? null');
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
  await evaluate('document.querySelector("#repo-btn").click(); document.querySelector("#repo-menu .repo-hidden a").click()');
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
  await overviewCards(10);
  await evaluate('document.querySelector("#repo-sort").click(); document.querySelector(\'#repo-order [data-repo$="repo-04"] .up\').click()');
  await until('document.querySelector("#repo-name-order").disabled === false');
  const secondOrder = await evaluate('[...document.querySelectorAll(".sd-ov")].map(card => card.dataset.repo)');
  sessionId = first;
  await toggle(0, true);
  await until(`document.querySelector("#repo-btn") && (document.querySelector("#repo-btn").click(), document.querySelector("#repo-menu .repo-hidden")?.textContent === "表示しない 4件（全体の設定）")`);
  sessionId = second;
  await send("Page.reload");
  await overviewCards(9);
  for (const path of ["/", "/graph", "/todos"]) {
    await send("Page.navigate", { url: base + path });
    await until('!!document.querySelector("#repo-filter") && document.querySelectorAll("#repo-choices input").length === 10');
    const gone = await evaluate(`(() => {
      document.querySelector("#repo-btn").click();
      const menu = [...document.querySelectorAll("#repo-menu a")].map(a => a.getAttribute("href"));
      const choices = [...document.querySelectorAll("#repo-choices input")].map(box => box.value);
      const order = [...document.querySelectorAll("#repo-order [data-repo]")].map(row => row.dataset.repo);
      return [...menu, ...choices, ...order, document.querySelector("#view").innerText].join("\\n");
    })()`);
    assert.ok(!gone.includes("repo-00") && !gone.includes("repo-10") && !gone.includes("repo-09"), path);
  }
  assert.equal((await fetchStatus("/r/github.com/example/repo-00/")), 404);
  sessionId = first;
  await toggle(0, false);
  sessionId = second;
  await send("Page.navigate", { url: base + "/" });
  await overviewCards(10);
  assert.deepEqual(await evaluate('[...document.querySelectorAll(".sd-ov")].map(card => card.dataset.repo)'), secondOrder,
    "the second profile's exclusion and order come back");
  assert.ok(await evaluate('!document.querySelector(\'.sd-ov[data-repo$="repo-03"]\')'));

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
  await evaluate('document.querySelector("#repo-btn").click()');
  assert.equal(await hiddenLink(), "表示しない 1件（全体の設定）");

  // Embedded: neither the gear nor the link nor the settings; another origin cannot write.
  await send("Page.navigate", { url: base + "/?embed=1" });
  await overviewCards(13);
  await evaluate('document.querySelector("#repo-btn").click()');
  assert.ok(await evaluate('!document.querySelector("#settings-link") && !document.querySelector(".repo-hidden")'));
  assert.equal(await fetchStatus("/settings?embed=1"), 404);
  await send("Page.navigate", { url: base + "/" });
  await overviewCards(13);
  await evaluate(`const frame = document.createElement("iframe"); frame.id = "probe"; frame.src = "/"; document.body.append(frame); void 0`);
  await until('!!document.querySelector("#probe").contentDocument?.querySelector("#repo-btn")');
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
  await evaluate('document.querySelector("#repo-btn").click()');
  assert.equal(await hiddenLink(), null, "no link at zero");
  await send("Page.navigate", { url: other + "/settings" });
  await settingsTable(14);
  for (let i = 0; i < 14; i++) await toggle(i, true);
  await send("Page.navigate", { url: other + "/" });
  await until('document.querySelector("#repo-btn") && (document.querySelector("#repo-btn").click(), true)');
  await until('document.querySelector("#repo-menu .repo-hidden")?.textContent === "表示しない 14件（全体の設定）"');
  await evaluate('document.querySelector("#repo-menu .repo-hidden a").click()');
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
