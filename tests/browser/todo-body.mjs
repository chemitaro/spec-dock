import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFileSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";

const [chrome, base, scenario] = process.argv.slice(2);
const data = JSON.parse(readFileSync(0, "utf8"));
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
    "--user-data-dir=" + process.env.HOME + "/chrome-" + process.pid,
    "--remote-debugging-port=0",
    "about:blank",
  ],
  { stdio: "ignore" }
);
let endpoint;
for (let i = 0; i < 200 && !endpoint; i++) {
  await sleep(50);
  try {
    const [port, path] = readFileSync(
      process.env.HOME + "/chrome-" + process.pid + "/DevToolsActivePort",
      "utf8"
    ).split("\n");
    endpoint = new WebSocket("ws://127.0.0.1:" + port + path);
  } catch {}
}
await once(endpoint, "open");
let serial = 0,
  page,
  frame,
  target;
const pending = new Map(),
  errors = [],
  requests = [],
  violations = [];
function send(method, params = {}, sessionId = page) {
  return new Promise((resolve, reject) => {
    const id = ++serial;
    pending.set(id, { resolve, reject });
    setTimeout(() => {
      if (pending.has(id)) reject(Error(method + " timeout"));
    }, 25000).unref();
    endpoint.send(JSON.stringify({ id, method, params, sessionId: sessionId || undefined }));
  });
}
endpoint.onmessage = ({ data: line }) => {
  const { id, result, error, method, params: p, sessionId: s } = JSON.parse(line);
  if (id) {
    const call = pending.get(id);
    pending.delete(id);
    if (error) call.reject(Error(error.message));
    else call.resolve(result);
  } else if (method === "Target.attachedToTarget") {
    if (p.targetInfo.targetId !== target) setup(p.sessionId, p.targetInfo).catch((e) => errors.push(String(e)));
  } else if (
    method === "Runtime.executionContextCreated" &&
    p.context.auxData?.isDefault &&
    p.context.auxData.frameId !== target
  ) {
    frame = { s, id: p.context.id };
  } else if (method === "Runtime.exceptionThrown")
    errors.push(p.exceptionDetails.exception?.description || p.exceptionDetails.text);
  else if (method === "Runtime.bindingCalled") violations.push(JSON.parse(p.payload));
  else if (method === "Fetch.requestPaused") intercept(p, s);
};
const auto = { autoAttach: true, waitForDebuggerOnStart: true, flatten: true };
async function setup(s, info) {
  if (!["page", "iframe"].includes(info.type)) return send("Runtime.runIfWaitingForDebugger", {}, s);
  await send("Fetch.enable", {}, s);
  await send("Runtime.addBinding", { name: "recordCsp" }, s);
  await send(
    "Page.addScriptToEvaluateOnNewDocument",
    {
      source: `addEventListener("securitypolicyviolation",e=>recordCsp(JSON.stringify([e.effectiveDirective,e.blockedURI,e.sourceFile])))`,
    },
    s
  );
  await send("Runtime.enable", {}, s);
  await send("Target.setAutoAttach", { ...auto, filter: [{ type: "iframe" }, { exclude: true }] }, s);
  await send("Runtime.runIfWaitingForDebugger", {}, s);
  if (info.targetId === target) page = s;
}
function intercept(p, s) {
  const { url, method } = p.request;
  requests.push([method, url]);
  if (!url.startsWith(base + "/") || (method !== "GET" && !url.endsWith("/seen"))) {
    errors.push(url);
    return send("Fetch.failRequest", { requestId: p.requestId, errorReason: "BlockedByClient" }, s);
  }
  return send("Fetch.continueRequest", { requestId: p.requestId }, s).catch(() => {});
}
async function evaluate(expression, ctx) {
  const r = await send(
    "Runtime.evaluate",
    { expression, contextId: ctx?.id, returnByValue: true, awaitPromise: true, userGesture: true },
    ctx?.s
  );
  if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || expression);
  return r.result.value;
}
async function until(expression, inside = false) {
  const end = Date.now() + 14000;
  while (Date.now() < end) {
    try {
      if ((!inside || frame) && (await evaluate(expression, inside ? frame : null))) return;
    } catch {}
    await sleep(50);
  }
  throw Error(
    JSON.stringify({
      expression,
      errors,
      violations,
      frame,
      body: await evaluate("document.body.innerText"),
      requests: requests.slice(-6),
    })
  );
}
const path = "/r/github.com/example/repo/todos";
async function go(url) {
  frame = null;
  await send("Page.navigate", { url: base + url });
  await until("document.readyState==='complete' && location.href===" + JSON.stringify(base + url));
}
try {
  target = (await send("Target.createTarget", { url: "about:blank" })).targetId;
  const { sessionId } = await send("Target.attachToTarget", { targetId: target, flatten: true });
  await setup(sessionId, { targetId: target, type: "page" });
  if (scenario === "old") {
    for (const url of ["/todos", path]) {
      await go(url);
      await until(`document.querySelector('.td-card')?.innerText.includes('開いている')`);
      await evaluate("document.querySelector('.td-card').click()");
      await until("document.querySelector('h1')?.textContent==='<b>題だけ'");
      assert(
        await evaluate(
          `document.querySelector('.td-cover').innerText.includes('開いている')&&!document.querySelector('.td-body,iframe,.td-options,form')`
        )
      );
    }
    await go(path + "?closed=1");
    await until("document.querySelector('[data-id=t-0002]')?.innerText.includes('完了')");
  }
  if (scenario === "old") {
    await go("/todo-body");
    assert.equal(await evaluate("document.querySelector('main').textContent"), "");
    await go(path);
    await until("document.querySelector('.td-card')");
    assert(
      await evaluate(`(async()=>{
      const view=(await import("/assets/views/todos.js")).default;
      const root=document.querySelector("#view");
      const jobs=[];
      const native=fetch;
      window.fetch=url=>url.includes("/todos/t-")?new Promise(resolve=>jobs.push(resolve)):native(url);
      const show=(repository,revision)=>view.render(root,{repository,data:{revision},route:{params:new URLSearchParams(),todo:"t-0001",path:"/todos"},href:x=>x});
      const finish=async(i,body)=>{
        jobs[i](Response.json({todo:{title:body,id:"t-0001",status:"open",body}}));
        await new Promise(r=>setTimeout(r,10));
      };
      const a="github.com/example/repo",b="github.com/example/other";
      show(a,1); show(b,1); show(a,2);
      await finish(2,"新");
      const current=root.querySelector("iframe");
      for(let i=0;i<200&&!current.height;i++) await new Promise(r=>setTimeout(r,20));
      if(!current.height) throw Error("frame was not mounted");
      await finish(0,"旧"); await finish(1,"別");
      show(a,3); await finish(3,"新");
      const kept=current&&current===root.querySelector("iframe")&&root.querySelector("pre").textContent==="新";
      show(b,4); view.dispose(); await finish(4,"破棄");
      return kept&&!root.querySelector("iframe");
    })()`)
    );
  }
  if (scenario === "materials") {
    const [good, tail] = data;
    await go(path + "/t-0001");
    await until("document.querySelector('main')?.innerText.includes('開く')", true);
    const hrefs = (selector) =>
      `[...document.querySelectorAll("${selector}")].map(a=>a.target==="_blank"&&a.rel==="noopener noreferrer"&&a.referrerPolicy==="no-referrer"&&a.href)`;
    assert.deepEqual(await evaluate(hrefs(".td-links a")), [good, tail]);
    assert.deepEqual(await evaluate(hrefs("main a"), frame), [good, tail, good, good]);
    assert(!requests.some(([, url]) => url === good));
    await evaluate("document.querySelector('main a').click()", frame);
    let tab;
    for (let i = 0; i < 100 && !tab; i++) {
      tab = (await send("Target.getTargets", {}, null)).targetInfos.find((t) => t.url === good);
      if (!tab) await sleep(50);
    }
    assert(tab);
    const { sessionId: s } = await send("Target.attachToTarget", { targetId: tab.targetId, flatten: true }, null);
    assert(await evaluate('window.opener===null&&document.referrer===""', { s }));
  }
  if (scenario === "components") {
    await go(path + "/t-0001");
    await until("document.querySelector('main')?.textContent.includes('末尾')", true);
    assert.equal(await evaluate("document.querySelector('main>ol:nth-of-type(2)').start", frame), 2);
    assert.equal(
      await evaluate("document.querySelector('main>pre').textContent.trim()", frame),
      "---\ntitle: 前付け\n---"
    );
    const expected = {
      ".ds-summary ol li": "一",
      ".ds-details[open] .ds-callout pre": ":::",
      ".ds-compare th.is-rec": "乙推奨",
      ".ds-compare__card.is-rec": "額",
      ".ds-pair__box[data-kind=cons]": "高い",
      ".ds-decision__rows dd": "安い",
      ".ds-decision__head": "採用今日",
      ".ds-steps[data-layout=horizontal] .ds-step__body": "着手",
      ".ds-flow-chain__desc": "ここ",
      ".ds-cards[data-cols='2'] .ds-card:nth-child(2)": "乙",
      ".ds-sources li": "資料",
      "blockquote strong": "強調",
      "blockquote em": "斜体",
      "blockquote code": "コード",
      main: ":::unknown\n**変えない**",
      "main>pre:last-child": ":::danger 未閉鎖",
    };
    for (const tone of ["note", "tip", "warning", "danger", "success"])
      expected[".ds-callout[data-tone=" + tone + "]"] = "題" + tone;
    for (const [selector, text] of Object.entries(expected)) {
      assert(
        await evaluate(
          `document.querySelector(${JSON.stringify(selector)})?.textContent.includes(${JSON.stringify(text)})`,
          frame
        ),
        selector
      );
    }
    assert(
      await evaluate(
        `[...document.querySelectorAll("main>.ds-callout")].every(x=>getComputedStyle(x).borderRadius!=="0px")`,
        frame
      )
    );
    assert(await evaluate(`document.querySelector("summary").click(),!document.querySelector("details").open`, frame));
  }
  if (scenario === "decision") {
    for (const numbered of [false, true]) {
      await go(path + (numbered ? "/t-0002" : "/t-0001"));
      await until("document.querySelector('main')?.textContent.includes('期限')", true);
      const selector = numbered ? "main>ol>li" : "main>h2";
      assert.deepEqual(
        await evaluate(
          `[...document.querySelectorAll("${selector}")].map(x=>x.innerText.trim().split("\\n")[0])`,
          frame
        ),
        data
      );
      assert.equal(
        await evaluate(
          numbered
            ? "document.querySelectorAll('ol>li:nth-child(3) ul>li').length"
            : "document.querySelectorAll('main>ul>li').length",
          frame
        ),
        2
      );
      assert(
        await evaluate(`(()=>{
        const group=document.querySelector(".td-decision"), list=group.querySelector("ul");
        return group.querySelector(".td-body").compareDocumentPosition(list)&4 &&
          list.firstChild.innerText.includes("案乙") && list.lastChild.innerText.includes("推奨") &&
          getComputedStyle(list.firstChild).backgroundColor!==getComputedStyle(list.lastChild).backgroundColor &&
          list.nextElementSibling.textContent.includes("<b>安全") && group.lastChild.nodeType===8 &&
          group.nextElementSibling.matches(".td-kv");
      })()`)
      );
    }
  }
  if (scenario === "plain") {
    const [id, text, embed] = data;
    await go(path + "/" + id + (embed ? "?embed=1" : ""));
    await until("document.querySelector('.td-body pre')?.textContent===" + JSON.stringify(text));
    await until(
      "document.querySelector('main')?.innerText.includes('空行')||document.querySelector('main')?.innerText.includes('記号')",
      true
    );
    assert.equal(
      await evaluate("document.querySelector('iframe').sandbox.value"),
      "allow-scripts allow-popups allow-popups-to-escape-sandbox"
    );
    assert(!(await evaluate("document.querySelector('main b')!==null", frame)));
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(violations, []);
  assert(!requests.some(([, url]) => url.includes("/vendor/plantuml")));
} catch (e) {
  console.error(e, requests.slice(-8), errors);
  throw e;
} finally {
  const exit = once(child, "exit");

  await send("Browser.close", {}, null).catch(() => {});
  endpoint.close();
  await exit;
}
