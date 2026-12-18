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
for (let i = 0; i < 200 && !endpoint; i++) {
  await sleep(50);
  try {
    const [port, path] = readFileSync(profile + "/DevToolsActivePort", "utf8").split("\n");
    endpoint = new WebSocket("ws://127.0.0.1:" + port + path);
  } catch {}
}
await once(endpoint, "open");
const exited = once(child, "exit");
let serial = 0, sessionId;
const pending = new Map();
endpoint.onmessage = ({data}) => {
  const { id, result, error } = JSON.parse(data);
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
  if (count === 14) await checkSwitcher();
  await checkTodos();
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
  await evaluate(`(async () => {
    const { renderTop } = await import("/assets/core/topbar.js");
    const { repositories } = await (await fetch("/api/v1/repositories")).json();
    renderTop(document.querySelector("#repo-btn").closest(".top"), document.createElement("div"), {
      route: { view: "overview" }, repositories: repositories.slice(0, 9), excludedRepositories: repositories.slice(9),
    });
    document.querySelector("#repo-btn").click();
  })()`);
  await checkMenu("repo-menu", 14);
  assert.deepEqual(await evaluate(`(() => {
    const links = [...document.querySelectorAll("#repo-menu a")];
    return links.slice(10).map(a => [getComputedStyle(a).color !== getComputedStyle(links[9]).color, a.pathname, a.textContent]);
  })()`), Array.from({ length: 5 }, (_, i) => {
    const name = "example/repo-" + String(i + 9).padStart(2, "0");
    return [true, "/r/github.com/" + name + "/", name];
  }));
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
