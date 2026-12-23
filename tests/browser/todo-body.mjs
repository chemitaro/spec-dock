import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { once } from "node:events";
import { mkdtempSync, readFileSync, rmSync, writeFileSync, writeSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";

const [chrome, base, scenario] = process.argv.slice(2);
const data = JSON.parse(readFileSync(0, "utf8"));
const embedded = scenario === "framed" || (scenario === "plain" && data[2]) || (scenario === "untrusted" && data);
let host, outer;
let dashboard;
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
    "--remote-debugging-pipe",
    "about:blank",
  ],
  { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] }
);
// CDP pipes are available from spawn, including while the first command is stalled.
const [, , , commands, replies] = child.stdio;
let closed = false;
const finished = new Promise((resolve) => {
  child.once("error", (error) => console.error(error));
  child.once("close", () => {
    closed = true;
    resolve();
  });
});
let closing;
async function cleanup() {
  outer?.close();
  if (!closed && commands.writable) {
    commands.end(JSON.stringify({ id: ++serial, method: "Browser.close" }) + "\0");
  }
  // The scenario deadline may already have fired. Never signal Chrome or remove a live profile.
  const closeDeadline = setTimeout(() => {
    writeSync(2, `Browser.close timeout pid=${child.pid} profile=${profile}\n`);
    process.exit(3);
  }, Number(process.env.TODO_CLOSE_MS || 15000));
  await finished;
  clearTimeout(closeDeadline);
  rmSync(profile, { recursive: true, force: true, maxRetries: 3 });
}
function stop() {
  closing ??= cleanup();
  return closing;
}
async function abortRun() {
  console.error("Browser scenario interrupted or timed out");
  await stop();
  process.exit(1);
}
const deadline = setTimeout(abortRun, Number(process.env.TODO_TIMEOUT_MS || 100000));
process.once("SIGTERM", abortRun);
let serial = 0,
  page,
  frame,
  target;
const popups = new Map();
let allowedMaterial;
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
    if (closed || closing || !commands.writable) return reject(Error("Browser disconnected"));
    commands.write(JSON.stringify({ id, method, params, sessionId: sessionId || undefined }) + "\0");
  });
}
function disconnected() {
  for (const call of pending.values()) call.reject(Error("Browser disconnected"));
  pending.clear();
}
commands.on("error", disconnected);
replies.on("error", disconnected);
replies.on("end", disconnected);
finished.then(disconnected);
let buffer = "";
replies.setEncoding("utf8");
replies.on("data", (chunk) => {
  const messages = (buffer + chunk).split("\0");
  buffer = messages.pop();
  for (const message of messages) receive(message);
});
function receive(line) {
  const { id, result, error, method, params: p, sessionId: s } = JSON.parse(line);
  if (id) {
    const call = pending.get(id);
    pending.delete(id);
    if (!call) return;
    if (error) call.reject(Error(error.message));
    else call.resolve(result);
  } else if (method === "Target.attachedToTarget") {
    if (p.targetInfo.type === "page" && p.targetInfo.targetId !== target) {
      if (!p.waitingForDebugger) return;
      popups.set(p.targetInfo.targetId, p.sessionId);
    }
    if (p.targetInfo.targetId !== target) setup(p.sessionId, p.targetInfo).catch((e) => errors.push(String(e)));
  } else if (
    method === "Runtime.executionContextCreated" &&
    p.context.auxData?.isDefault &&
    ![...popups.values()].includes(s) &&
    p.context.auxData.frameId !== target
  ) {
    const ctx = { s, id: p.context.id };
    if (embedded && p.context.origin === base && !dashboard) dashboard = ctx;
    else frame = ctx;
  } else if (method === "Runtime.exceptionThrown")
    errors.push(p.exceptionDetails.exception?.description || p.exceptionDetails.text);
  else if (method === "Runtime.bindingCalled") violations.push(JSON.parse(p.payload));
  else if (method === "Fetch.requestPaused") intercept(p, s);
}
const auto = { autoAttach: true, waitForDebuggerOnStart: true, flatten: true };
async function setup(s, info) {
  if (!["page", "iframe"].includes(info.type)) return send("Runtime.runIfWaitingForDebugger", {}, s);
  if (info.type === "page" && info.targetId !== target) {
    // Page.enable waits for the first navigation in a paused popup.
    // Install interception before allowing that request to start.
    await send("Fetch.enable", {}, s);
    return send("Runtime.runIfWaitingForDebugger", {}, s);
  }
  await send("Page.enable", {}, s);
  await send("Network.setCacheDisabled", { cacheDisabled: true }, s);
  await send("Fetch.enable", {}, s);
  await send("Runtime.addBinding", { name: "recordCsp" }, s);
  await send(
    "Page.addScriptToEvaluateOnNewDocument",
    {
      source: `if (${["next", "turns", "decision", "old"].includes(scenario)}) Date.now=()=>Date.parse("2026-11-04T12:00:00Z");
        if(${scenario === "recovery"} && location.pathname==="/todo-body"){
          window.parsedEvents = [];
          const parse = DOMParser.prototype.parseFromString;
          DOMParser.prototype.parseFromString = function(markup, type) {
            if (/onload|onerror/i.test(markup)) parsedEvents.push(markup);
            return parse.call(this, markup, type);
          };
          const later=setTimeout;
          window.setTimeout=(fn,ms,...args)=>later(fn,ms===30000&&window.fakeRenderer?60:ms,...args);
        }
        if(${scenario === "untrusted"} && location.pathname==="/todo-body") {
          // Some Chrome builds check inline handlers even in detached SVG documents.
          window.parsedHandlers = [];
          const parse = DOMParser.prototype.parseFromString;
          DOMParser.prototype.parseFromString = function(...args) {
            const doc = parse.apply(this, args);
            for (const element of doc.querySelectorAll("[onload],[onclick]"))
              parsedHandlers.push(element.localName);
            return doc;
          };
          addEventListener("DOMContentLoaded", () => {
            window.fakes = [];
            for (const [source, origin] of [[self, new URL(location.href).origin], [parent, "https://other.invalid"]]) {
              const channel = new MessageChannel();
              channel.port1.onmessage = e => fakes.push(e.data);
              dispatchEvent(new MessageEvent("message", {source, origin, data:"todo-body", ports:[channel.port2]}));
            }
          });
          addEventListener("message", event=>{if(event.isTrusted&&!window.testPort) window.testPort=event.ports[0]});
        }
        const instantiate=WebAssembly.instantiate;
        window.wasmCalls=0;
        WebAssembly.instantiate=async(...args)=>{const result=await instantiate(...args); window.wasmCalls++; return result};
        addEventListener("securitypolicyviolation",e=>recordCsp(JSON.stringify([e.effectiveDirective,e.blockedURI,e.sourceFile])))`,
    },
    s
  );
  await send("Runtime.enable", {}, s);
  await send("Target.setAutoAttach", { ...auto, filter: [{ type: "iframe" }, { exclude: true }] }, s);
  await send("Runtime.runIfWaitingForDebugger", {}, s);
  if (info.targetId === target) page = s;
}

let missing = "";
function intercept(p, s) {
  const { url, method } = p.request;
  if (scenario === "consumer" && s === page && url === base + "/api/v1" + path + "/" + data.id + "/answer") {
    if (p.responseStatusCode) {
      data.responses.push(p.responseStatusCode);
      if (data.mode === "lost") return send("Fetch.failRequest", {requestId:p.requestId,errorReason:"Failed"},s);
      return send("Fetch.continueResponse",{requestId:p.requestId},s);
    }
    if (method === "POST") {
      requests.push([method,url]);
      return send("Fetch.continueRequest",{requestId:p.requestId,interceptResponse:true},s);
    }
  }
  requests.push([method, url]);
  if (scenario === "consumer" && data.mode === "race" && [...popups.values()].includes(s) && url.startsWith(base + "/") &&
      (method === "GET" || url.endsWith("/seen") || url.endsWith("/answer")))
    return send("Fetch.continueRequest",{requestId:p.requestId},s);
  if ([...popups.values()].includes(s)) {
    if (method === "GET" && url === allowedMaterial) {
      allowedMaterial = null;
      return send("Fetch.continueRequest", { requestId: p.requestId }, s);
    }
    errors.push("unexpected popup request " + url);
    return send("Fetch.failRequest", { requestId: p.requestId, errorReason: "BlockedByClient" }, s);
  }
  if (host && url === host && method === "GET" && p.resourceType === "Document" && p.frameId === target) {
    if (scenario === "framed") {
      // A static same-origin parent leaves the real dashboard shell intact in the child.
      const html = `<link rel="icon" href="data:,"><iframe src="${path}/${data}"></iframe>`;
      return send("Fetch.fulfillRequest", {
        requestId: p.requestId,
        responseCode: 200,
        responseHeaders: [{ name: "Content-Type", value: "text/html" }],
        body: Buffer.from(html).toString("base64"),
      }, s);
    }
    return send("Fetch.continueRequest", { requestId: p.requestId }, s);
  }
  if (scenario === "old" && url === base + "/assets/views/todos/frame.js")
    return sleep(100).then(() => send("Fetch.continueRequest", { requestId: p.requestId }, s));
  if (missing === "silent" && url === base + "/todo-body") return;
  if (missing && url === base + missing)
    return send("Fetch.failRequest", { requestId: p.requestId, errorReason: "Failed" }, s);
  if (s !== page && url.startsWith(base + "/api/")) errors.push("child API " + url);
  if (["recovery", "filter"].includes(scenario) && url.endsWith("/plantuml.js")) {
    const body = `window.fakeRenderer=true; window.calls=[];
    export function renderToString(lines,ok,fail){
      window.calls.push(lines.join("\\n"));
      const svg='<svg xmlns="http://www.w3.org/2000/svg" width="90" height="50" viewBox="0 0 90 50"><text x="5" y="12">safe</text><path d="M1 1 L30 20" style="stroke:#123456;stroke-width:2;fill:none"/></svg>';
      switch(lines[1]) {
        case "onload": return ok(svg.replace("<svg ", '<svg onload="window.ran=true" '));
        case "onerror": return ok(svg.replace("<text ", '<text onerror="window.ran=true" '));
        case "script": return ok(svg.replace("</svg>", "<script>window.ran=true</script></svg>"));
        case "href": return ok(svg.replace("<text ", '<text href="https://example.invalid/x" '));
        case "invisible": return ok(svg.replace(/ style="[^"]+"/,""));
        case "broken": return ok("<svg>");
        case "diagnostic": return ok(svg.replace("safe","Diagram not supported"));
        case "timeout": return setTimeout(()=>ok(svg),120);
        case "callback": return fail("error");
        case "throw": throw Error("error");
        default: ok(svg);
      }
    }`;
    return send(
      "Fetch.fulfillRequest",
      {
        requestId: p.requestId,
        responseCode: 200,
        responseHeaders: [
          { name: "Content-Type", value: "text/javascript" },
          { name: "Access-Control-Allow-Origin", value: "*" },
        ],
        body: Buffer.from(body).toString("base64"),
      },
      s
    );
  }
  if (["answer","handoff","notify"].includes(scenario) && s === page && method === "POST" &&
      url === base + "/api/v1" + path + "/" + data[0] + "/answer")
    return send("Fetch.continueRequest", { requestId: p.requestId }, s);
  if (!url.startsWith(base + "/") || (method !== "GET" && !url.endsWith("/seen"))) {
    errors.push(url);
    return send("Fetch.failRequest", { requestId: p.requestId, errorReason: "BlockedByClient" }, s);
  }
  return send("Fetch.continueRequest", { requestId: p.requestId }, s).catch(() => {});
}
async function evaluate(expression, ctx = dashboard) {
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
      if ((!inside || frame) && (await evaluate(expression, inside ? frame : dashboard))) return;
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
const address = String.raw`location.href.replace(/[?&]repos=.*$/, "")`; // the page adds its repositories to every address
async function openDetail(id) {
  if (!embedded) return go(path + "/" + id);
  if (scenario === "framed") {
    host = base + "/test-host";
    await send("Page.navigate", { url: host });
    await until(`parent !== self && parent.location.origin === location.origin &&
      location.pathname === ${JSON.stringify(path + "/" + id)} && location.search === '?repos=all' && document.readyState === 'complete'`);
    return;
  }
  // A real second loopback origin exercises frame-ancestors on both descendants.
  outer = createServer((req, res) => {
    res.writeHead(200, { "Content-Type": "text/html" });
    res.end(`<link rel="icon" href="data:,"><iframe width="720" height="900" src="${base}${path}/${id}?embed=1"></iframe>`);
  });
  outer.listen(0, "127.0.0.1");
  await once(outer, "listening");
  host = "http://127.0.0.1:" + outer.address().port + "/test-host";
  await send("Page.navigate", { url: host });
  await until("parent !== self && location.search === '?embed=1&repos=all' && document.readyState === 'complete'");
  assert(await evaluate(`new Promise(resolve=>{
    const child=document.querySelector("iframe").contentWindow;
    addEventListener("message", e=>{
      if(e.source===child && e.origin===${JSON.stringify(base)} && e.data?.type==="ready") resolve(true);
    });
    child.postMessage({source:"host",v:1,type:"hello"},${JSON.stringify(base)});
    setTimeout(()=>resolve(false),3000);
  })`, null));
}
async function go(url) {
  frame = null;
  await send("Page.navigate", { url: base + url });
  await until("document.readyState==='complete' && " + address + "===" + JSON.stringify(base + url));
}
async function viewport(width) {
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });
  await send("Emulation.setDeviceMetricsOverride", { width, height: width === 390 ? 844 : 900, deviceScaleFactor: 1, mobile: width === 390 });
}
async function capture(name) {
  assert(await evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"));
  if (!process.env.TODO_SHOTS) return;
  const { data } = await send("Page.captureScreenshot");
  writeFileSync(process.env.TODO_SHOTS + "/" + name + ".png", Buffer.from(data, "base64"));
  writeFileSync(process.env.TODO_SHOTS + "/" + name + ".json", JSON.stringify({
    requests, draft: await evaluate("document.querySelector('textarea')?.value"), dom: await evaluate("document.querySelector('.td-page').outerHTML"),
    boxes: await evaluate("Array.from(document.querySelectorAll('.td-card,.td-due,.td-options li,.td-counts>div,.td-panel,.td-dock,.td-send,textarea,.td-answers li'), e=>e.getBoundingClientRect().toJSON())")
  }));
}
try {
  target = (await send("Target.createTarget", { url: "about:blank" })).targetId;
  const { sessionId } = await send("Target.attachToTarget", { targetId: target, flatten: true });
  await setup(sessionId, { targetId: target, type: "page" });
  await send("Target.setAutoAttach", { ...auto, filter: [{ type: "page" }, { exclude: true }] }, null);
  if (scenario === "consumer") {
    data.responses = [];
    const { exercise } = await import("./todo-consumer.mjs");
    await exercise(data, {go, path, viewport, openDetail, until, evaluate, send, sleep, requests,
      inside: expression => evaluate(expression, frame),
      allow: url => { allowedMaterial = url; }, popups});
  }
  if (scenario === "framed" || scenario === "subtask") {
    await openDetail(data + (embedded ? "" : ".1"));
    await until("document.querySelector('.td-answer a')");
    assert(!await evaluate("!!document.querySelector('textarea,.td-send,.td-pick,.td-dock')"));
    assert.equal(await evaluate("document.querySelector('.td-answer a').href"), base + path + "/" + data);
    assert(!requests.some(([method,url])=>method==="POST" && url.endsWith("/answer")));
  }
  if (scenario === "bad-revision" || scenario === "draft") {
    await openDetail(data);
    await until("document.querySelector('textarea')");
    await evaluate(`(async()=>{
      const route="/api/v1"+location.pathname;
      const latest=await (await fetch(route)).json();
      const field=document.querySelector("textarea");
      field.value="未保存の文";
      field.dispatchEvent(new Event("input"));
      const native=fetch;
      if (${scenario === "bad-revision"}) {
        latest.revision=[latest.revision];
        latest.todo.status=latest.derived.effective_status="answered";
        latest.derived.answer_state="pending";
        latest.derived.answer_index=latest.todo.history.length;
        latest.todo.history.push({action:"answered",note:field.value,by:"human",at:"2026-11-04T12:00:00Z"});
        window.fetch=(url,...args)=>url.endsWith("/answer") ? Response.json(latest) : native(url,...args);
        document.querySelector(".td-send").click();
      } else {
        latest.revision="a".repeat(64);
        latest.todo.status=latest.derived.effective_status="open";
        latest.derived.answer_state="collected";
        latest.derived.collection_id="receipt";
        latest.todo.history.push({action:"answer_collected",collection_id:"receipt",by:"agent",at:"2026-11-04T12:00:00Z"});
        window.fetch=(url,...args)=>url.endsWith(location.pathname) ?
          (window.offline ? Promise.reject(Error("offline")) : Response.json(latest)) : native(url,...args);
        document.dispatchEvent(new Event("visibilitychange"));
      }
    })()`);
    await until("document.querySelector('.td-resume,.td-saved:not(:empty)')");
    assert(await evaluate("document.querySelector('textarea').readOnly && document.querySelector('textarea').value==='未保存の文'"));
    if (scenario === "draft") {
      await evaluate("document.querySelector('.td-resume').click()");
      assert.equal(await evaluate("document.querySelector('textarea').value"), "");
      await evaluate("window.offline=true;document.dispatchEvent(new Event('visibilitychange'))");
      await until("document.querySelector('textarea').readOnly");
      assert(await evaluate("document.querySelector('.td-answer').innerText.includes('未保存の文')"));
      await evaluate("window.offline=false;document.dispatchEvent(new Event('visibilitychange'))");
      await until("document.querySelector('.td-resume')");
      await evaluate("document.querySelector('.td-resume').click()");
      assert(await evaluate("document.querySelector('.td-answer').innerText.includes('未保存の文')"));
    }
  }
  if (scenario === "handoff") {
    const [id,label,initial,text,deleted,lines] = data;
    for (const width of [1440,390]) {
      await viewport(width);
      await openDetail(id);
      await until("document.querySelector('.td-cover')");
      assert.equal(await evaluate("document.querySelector('.td-answer label')?.textContent ?? null"),label);
      assert.equal(await evaluate("document.querySelectorAll('.td-answers del').length"),deleted);
      assert.equal(await evaluate("document.querySelectorAll('.td-receipt').length"),lines);
      assert.equal(await evaluate("document.querySelectorAll('.td-target').length"),Number(label==="訂正"));
      if (!label) {
        assert(!await evaluate("!!document.querySelector('textarea,.td-dock,.td-pick')"));
        continue;
      }
      assert.equal(await evaluate("document.querySelector('textarea').value"),initial);
      await evaluate("document.querySelector('textarea').focus();document.querySelector('.td-panel').scrollIntoView()");
      await capture("answer-"+(label==="訂正"?"pending":lines===1?"collected":"reopened")+"-"+width);
    }
    if (text) {
      await evaluate(`(()=>{
        const input=document.querySelector("textarea");
        input.value=${JSON.stringify(text)};
        input.dispatchEvent(new Event("input"));
        document.querySelector(".td-send").click();
      })()`);
      await until("document.querySelector('.td-saved')?.textContent.includes('保存しました')");
      assert.equal(await evaluate("document.querySelector('.td-target').parentElement.querySelector('p').textContent"),text);
    }
  }
  if (scenario === "answer") {
    const [id,width] = data;
    await viewport(width);
    await openDetail(id);
    await until("document.querySelector('.td-cover')");
    assert.equal(await evaluate("document.querySelectorAll('textarea').length"), 1);
    await until("document.querySelector('.td-body iframe')?.getBoundingClientRect().height>1200");
    await evaluate("window.reading=document.querySelector('.td-body iframe')");
    // The body reads at full width without a frame; the answer form follows it at every width (2026-12-20).
    assert(await evaluate(`(()=>{
      const body=document.querySelector(".td-body"), frame=body.querySelector("iframe"), panel=document.querySelector(".td-panel");
      const cover=document.querySelector(".td-cover").getBoundingClientRect(), style=getComputedStyle(body);
      const b=body.getBoundingClientRect(), p=panel.getBoundingClientRect(), f=frame.getBoundingClientRect();
      return style.borderTopWidth==="0px" && style.paddingLeft==="0px" && Math.abs(b.width-cover.width)<1 &&
        Math.abs(f.width-b.width)<1 && p.top>=b.bottom && Math.abs(p.width-b.width)<1;
    })()`), "answer panel must follow the full-width body");
    assert(await evaluate("Math.abs(document.querySelector('.td-dock').getBoundingClientRect().bottom-innerHeight)<1"));
    await evaluate("document.querySelector('.td-dock button').click()");
    assert(await evaluate("document.activeElement.matches('textarea') && !document.querySelector('.td-dock').offsetHeight"));
    assert(await evaluate(`(()=>{
      const input=document.querySelector("textarea"), choices=document.querySelectorAll(".td-options button");
      input.value=" メモ\\n\\n";
      input.dispatchEvent(new Event("input"));
      choices[0].click();
      return input.value==="both（両方に送る（2週間））\\n メモ\\n\\n" && choices[0].ariaPressed==="true";
    })()`));
    await capture("answer-typing-"+width);
    if (width === 390) {
      await send("Emulation.setDeviceMetricsOverride", {width,height:400,deviceScaleFactor:1,mobile:true});
      await evaluate("document.querySelector('.td-send').scrollIntoView({block:'center'})");
      assert(await evaluate("document.querySelector('.td-send').getBoundingClientRect().bottom<=innerHeight"));
      await viewport(width);
    }
    assert(await evaluate(`(()=>{
      const field=window.draft=document.querySelector("textarea");
      field.setSelectionRange(2,4);
      window.confirm=()=>false;
      document.querySelector(".sd-back").click();
      document.dispatchEvent(new Event("visibilitychange"));
      return field===document.activeElement && field.selectionStart===2;
    })()`), "cancelled navigation must preserve focus");
    await sleep(5200);
    assert(await evaluate("draft===document.activeElement && draft.selectionStart===2 && draft.selectionEnd===4"));
    assert(await evaluate(`(()=>{
      draft.dispatchEvent(new CompositionEvent("compositionstart"));
      document.querySelector(".td-send").click();
      draft.dispatchEvent(new CompositionEvent("compositionend"));
      return !document.querySelector(".td-send").disabled;
    })()`), "composition finished");
    await evaluate("document.querySelectorAll('.td-options button')[1].click()");
    assert.equal(await evaluate("document.querySelector('textarea').value"), "other（別案）\n メモ\n\n");
    const posts = () => requests.filter(([method,url])=>method==="POST"&&url.endsWith("/answer")).length;
    assert.equal(posts(),0);
    await evaluate(`(()=>{
      const native=fetch;
      window.fetch=(url,...args)=> {
        if (!url.endsWith("/answer")) return native(url,...args);
        window.fetch=native;
        return Promise.resolve(new Response("{}",{status:200}));
      };
      document.querySelector(".td-send").click();
    })()`);
    await until("document.querySelector('.td-resume')");
    assert(await evaluate("draft.readOnly && document.querySelector('.td-send').disabled"), "invalid 200 must stop editing");
    await evaluate("document.querySelector('.td-resume').click()");
    await until("document.querySelector('.td-body iframe')?.getBoundingClientRect().height>1200");
    assert.equal(await evaluate("document.querySelector('textarea').value"), "other（別案）\n メモ\n\n");
    await evaluate("document.querySelector('.td-pick').click()");
    assert.equal(await evaluate("document.querySelector('textarea').value"), "both（両方に送る（2週間））\n メモ\n\n");
    await evaluate("document.querySelectorAll('.td-pick')[1].click()");
    assert.equal(posts(),0);
    await evaluate("document.querySelector('.td-send').click(); document.querySelector('.td-send').click()");
    await until("document.querySelector('.td-cover').innerText.includes('回答済み・回収待ち')");
    assert.equal(posts(),1);
    await until("document.querySelector('.td-answer label')?.textContent==='訂正'");
    await until("document.querySelector('.td-body iframe')?.getBoundingClientRect().height>1200");
    assert(await evaluate(`(()=>{
      const field=document.querySelector("textarea");
      document.querySelector(".td-pick").click();
      return field.value==="both（両方に送る（2週間））\\n メモ\\n\\n";
    })()`), "edit replaces only the original selection");
    await evaluate(`(()=>{
      const native=fetch;
      window.fetch=async(url,...args)=>{
        const response=await native(url,...args);
        if (!url.endsWith("/answer")) return response;
        window.fetch=native;
        await response.text();
        throw new TypeError("lost response");
      };
      const input=document.querySelector("textarea");
      input.value="<img onerror=alert(1)> 訂正";
      input.dispatchEvent(new Event("input"));
      document.querySelector(".td-send").click();
    })()`);
    await until("document.querySelector('.td-discard')");
    assert(await evaluate("document.querySelector('.td-compare pre').textContent.includes('<img onerror=alert(1)> 訂正') && !document.querySelector('.td-compare img')"));
    await evaluate("document.querySelector('.td-discard').click()");
    await until("document.querySelector('.td-body iframe')?.getBoundingClientRect().height>1200");
    await until("document.querySelector('.td-target')?.parentElement.textContent.includes('訂正')");
    assert(!await evaluate("!!document.querySelector('.td-answers img')"));
    assert(await evaluate("reading===document.querySelector('.td-body iframe')"));
    assert.equal(posts(),2);
    // A failed poll must leave the exact textarea and selection in place.
    await evaluate(`(()=>{
      window.field=document.querySelector("textarea");
      field.value="下書き";
      field.dispatchEvent(new Event("input"));
      field.focus(); field.setSelectionRange(1,2);
      const native=fetch;
      window.fetch=(url,...args)=> {
        if (!url.endsWith(location.pathname)) return native(url,...args);
        window.fetch=native;
        return Promise.reject(Error("offline"));
      };
      document.dispatchEvent(new Event("visibilitychange"));
    })()`);
    await until("field.readOnly");
    assert(await evaluate("field===document.activeElement && field.selectionStart===1 && field.selectionEnd===2 && !document.querySelector('.td-resume')"));
    await evaluate("document.dispatchEvent(new Event('visibilitychange'))");
    await until("document.querySelector('.td-resume')");
    await evaluate("document.querySelector('.td-resume').click()");
    await until("document.querySelector('.td-body iframe')?.getBoundingClientRect().height>1200");
    assert.equal(await evaluate("document.querySelector('textarea').value"),"下書き");
    await until("document.querySelector('.td-next')");
    // Resolve the POST only after the user has left and opened another parent.
    await evaluate(`(()=>{
      const native=fetch;
      window.fetch=(url,...args)=>url.endsWith("/answer") ? new Promise(resolve=>window.finishPost=resolve) : native(url,...args);
      document.querySelector(".td-send").click();
      window.confirm=()=>true;
      document.querySelector(".td-next").click();
    })()`);
    await until("document.querySelector('.td-cover h1')?.textContent==='別の親'");
    await evaluate("finishPost(new Response('{}',{status:200}))");
    await sleep(100);
    assert(await evaluate("document.querySelector('textarea').value==='' && !document.querySelector('textarea').readOnly"));
    assert.equal(posts(),2);
  }
  if (scenario === "notify") {
    // iss-00832 T-05: the saved answer and its notification are shown apart, right after saving and on reopening.
    const [id, phase, steps] = data;
    const posts = () => requests.filter(([method,url])=>method==="POST"&&url.endsWith("/answer")).length;
    const shown = "Array.from(document.querySelectorAll('.td-notify span'),s=>s.textContent)";
    const notice = "document.querySelector('.td-notify')";
    await viewport(1440);
    await openDetail(id);
    await until("document.querySelector('.td-cover')");
    if (phase === "collected") {
      assert(await evaluate("document.querySelector('.td-cover').innerText.includes('回収済み・対応中')"));
      assert(!await evaluate(`!!${notice} || document.body.innerText.includes('回収待ち一覧')`));
    } else {
      assert(!await evaluate(`!!${notice}`), "nothing was sent before the first answer");
      for (const [index, step] of steps.entries()) {
        const text = "回答" + index;
        await until("document.querySelector('textarea') && !document.querySelector('textarea').readOnly");
        const before = posts();
        await evaluate(`(()=>{
          const native=fetch;
          window.fetch=async(url,...args)=>{
            const response=await native(url,...args);
            if (!url.endsWith("/answer")) return response;
            window.fetch=native;
            if (${!!step.lost}) { await response.text(); throw new TypeError("lost response"); }
            if (!${!!step.old}) return response;
            const body=await response.json();
            delete body.notification;
            return Response.json(body);
          };
          const input=document.querySelector("textarea");
          input.value=${JSON.stringify(text)};
          input.dispatchEvent(new Event("input"));
          document.querySelector(".td-send").click();
          document.querySelector(".td-send").click();
        })()`);
        const last = `[...document.querySelectorAll('.td-answers p')].at(-1)?.textContent===${JSON.stringify(text)}`;
        if (step.lost) {
          await until("document.querySelector('.td-discard')");
          await evaluate("document.querySelector('.td-discard').click()");
          await until(last);
          assert(!await evaluate("document.querySelector('.td-saved').textContent"));
        } else {
          await until(`${last} && document.querySelector('.td-saved').textContent.includes('保存しました')`);
          assert.deepEqual(await evaluate(shown), step.saved, "after saving " + index);
        }
        assert.equal(posts(), before + 1, "one press, one save, no automatic resend");
        assert.equal(await evaluate(`${notice}.getAttribute('role')`), "status");
        assert(await evaluate("document.querySelector('.td-cover').innerText.includes('回答済み・回収待ち')"));
        assert(!await evaluate("document.querySelector('.td-panel').innerText.includes('回収済み')"));
        await openDetail(id);
        await until(`document.querySelector('.td-cover') && ${notice}`);
        assert.deepEqual(await evaluate(shown), step.reload, "after reopening " + index);
        assert(!await evaluate("document.querySelector('.td-saved').textContent"));
        assert.equal(posts(), before + 1);
      }
      // A detail from an older server has no notification field.
      await evaluate(`(()=>{
        const native=fetch;
        window.fetch=async(url,...args)=>{
          const response=await native(url,...args);
          if (!url.endsWith(location.pathname)) return response;
          const body=await response.json();
          delete body.notification;
          return Response.json(body);
        };
        document.dispatchEvent(new Event("visibilitychange"));
      })()`);
      await until(`${shown}[0]==="通知結果不明"`);
      await capture("notify-unknown-1440");
    }
  }
  if (scenario === "partial") {
    await go("/todos");
    await until("document.querySelector('[data-code=todos-unreadable]') && document.querySelector('[data-code=todos-invalid]')");
    assert.equal(await evaluate("document.querySelector('.td-counts b').innerText"), "2");
    assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.td-card'), a=>a.dataset.id)"), ["t-0001", "t-0002"]);
    await evaluate("document.querySelector('#repo-filter').click(); document.querySelector('#repo-choices [data-only$=second]').click()");
    await until("document.querySelector('#repo-filter').innerText.includes('1 / 2')");
    await until("document.querySelector('[data-code=todos-unreadable]')");
    assert(!await evaluate("!!document.querySelector('.td-counts,.td-turn,.td-card')"));
  }
  if (scenario === "next") {
    await viewport(390);
    const second = path.replace("/repo/", "/second/");
    const click = async (selector) => evaluate(`document.querySelector("${selector}").click()`);
    const arrived = async (title) => {
      await until(`document.querySelector(".td-cover h1")?.textContent==="${title}"`);
      assert(await evaluate(`(()=>{
        const page=document.querySelector(".td-page");
        return !page.querySelector(".td-card,form") && page.querySelectorAll("textarea").length===1 &&
          ["todo-answer","todo-answer-dock"].every(key=>page.innerHTML.split("<!-- "+key+" -->").length===2)
          && page.querySelectorAll(".td-dock button").length===1;
      })()`), "detail must have one answer field and dock");
    };
    const destination = async (selector, url) =>
      until(`document.querySelector("${selector}")?.getAttribute("href")===${JSON.stringify(url)}`);
    await go("/todos?tag=nav&kind=todo&ignored=x");
    await until("document.querySelectorAll('a.td-card').length===2");
    await click(".td-card");
    await arrived("最初");
    assert.equal(await evaluate("document.querySelector('.sd-back').getAttribute('href')"), "/todos?tag=nav&kind=work");
    await destination(".td-next", second+"/t-0001");
    await capture("next-390");
    await click(".td-next");
    await arrived("次の同じID");
    await evaluate("history.back()");
    await arrived("最初");
    await destination(".sd-back", "/todos?tag=nav&kind=work");
    await destination(".td-next", second+"/t-0001");
    await click(".td-next");
    await arrived("次の同じID");
    await destination(".td-next", path+"/t-0001");
    await click(".td-next");
    await arrived("最初");
    await click(".sd-back");
    await until("location.pathname==='/todos' && document.querySelectorAll('.td-card').length===2");
    await click("#repo-filter");
    await click("#repo-choices [data-only$='/repo']");
    await go("/todos?tag=nav&kind=work&closed=1");
    await until("document.querySelectorAll('.td-card').length===1 && document.querySelector('.td-counts b').innerText==='1'");
    await click(".td-card");
    await arrived("最初");
    await destination(".sd-back", "/todos?tag=nav&kind=work&closed=1");
    assert.equal(await evaluate("history.state"), null);
    await go("/todos?tag=single");
    await until("document.querySelector('.td-card')");
    await click(".td-card");
    await arrived("別タグ");
    await destination(".sd-back", "/todos?tag=single");
    await until("performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/todos?status=all')).length>=2");
    assert(!await evaluate("!!document.querySelector('.td-next')"));
    await evaluate("document.querySelector('.sd-back').click()");
    await until("document.querySelector('.td-card')");
    await evaluate("document.querySelector('.td-tags [aria-pressed=true]').click()");
    await until("document.querySelectorAll('.td-card').length===2");
    await evaluate("history.go(-2)");
    await arrived("別タグ");
    assert.equal(await evaluate("document.querySelector('.sd-back').getAttribute('href')"), "/todos?tag=single");
    await go("/todos?tag=nav");
    await until("document.querySelector('.td-card')");
    await click(".td-card");
    await arrived("最初");
    await destination(".sd-back", "/todos?tag=nav");
    await click(".sd-back");
    await until("document.querySelector('.td-tags [aria-pressed=true]')");
    await click(".td-tags [aria-pressed=true]");
    await until("document.querySelectorAll('.td-card').length===2");
    await click("[data-id=t-0001]");
    await arrived("最初");
    await destination(".sd-back", "/todos");
    await destination(".td-next", path+"/t-0002");
    await evaluate("history.go(-3)");
    await destination(".sd-back", "/todos?tag=nav");
    await until("!document.querySelector('.td-next')");
    await go(path+"/T-0001");
    await arrived("最初");
    await until("document.querySelector('.td-next')");
    assert.equal(await evaluate("document.querySelector('.td-next').getAttribute('href')"), path+"/t-0002");
    await go(path+"/t-0001?embed=1");
    await destination(".sd-back", "/todos?embed=1");
    assert(await evaluate("!document.querySelector('textarea,.td-dock') && document.querySelector('.td-answer a').search===''"));
    await destination(".td-next", path+"/t-0002?embed=1");
    await send("Page.addScriptToEvaluateOnNewDocument", {source: `
      const schedule = window.setInterval;
      window.polls = [];
      window.setInterval = (fn, ms, ...args) => ms === 5000 ? polls.push(fn) : schedule(fn, ms, ...args);
    `});
    await go(path+"/t-0001");
    await arrived("最初");
    await destination(".sd-back", "/todos");
    await destination(".td-next", path+"/t-0002");
    assert(await evaluate(`(async()=>{
      const jobs=[], native=fetch;
      window.fetch=(url,...rest)=>url.endsWith("/todos?status=all") ? new Promise(resolve=>jobs.push(resolve)) : native(url,...rest);
      const refresh=()=>document.dispatchEvent(new Event("visibilitychange"));
      const finish=async (i,ids,repositories=[])=>{
        jobs[i](ids ? {ok:true,json:async()=>({repositories,items:ids.map(id=>({repository:"github.com/example/repo",todo:{id,status:"open"},derived:{effective_status:"open"}}))})} : {ok:false,status:503,json:async()=>({})});
        await new Promise(resolve=>setTimeout(resolve,0));
      };
      const link=()=>document.querySelector(".td-next");
      refresh(); refresh();
      await finish(1,["t-0003"]); await finish(0,["t-0004"]);
      if (!link()?.href.endsWith("/t-0003")) return false;
      refresh(); await finish(2,null);
      if (link()) return false;
      refresh(); await finish(3,[]);
      if (link()) return false;
      refresh(); await finish(4,["t-0005"]);
      if (!link()?.href.endsWith("/t-0005")) return false;
      for (const poll of polls) poll();
      for (const poll of polls) poll();
      await finish(5,["t-0006"]);
      if (!link()?.href.endsWith("/t-0006")) throw Error("slow response discarded: "+link()?.href);
      refresh(); await finish(6,["t-0005"]);
      for (const row of [{status:"unreadable"}, {invalid_files:["bad"]}, {conflict_copies:["copy"]}]) {
        refresh(); await finish(jobs.length-1,["t-0005"],[{repository:"github.com/example/repo",...row}]);
        if (link()) throw Error("partial response left a next link");
        refresh(); await finish(jobs.length-1,["t-0005"]);
        if (!link()) throw Error("next link did not recover");
      }
      const {default: view} = await import("/assets/views/todos.js");
      const before = jobs.length;
      for (const poll of polls) poll();
      if (jobs.length !== before + 1) throw Error("expected one slow list request");
      for (const revision of [101, 102, 103]) {
        view.render(document.querySelector("#view"), {
          repository: "github.com/example/repo", data: {revision},
          projection: {keys: new Set(["github.com/example/repo"]), all: []},
          route: {todo: "t-0001", path: location.pathname, params: new URLSearchParams()},
          href: path => path,
        });
      }
      if (jobs.length !== before + 1) throw Error("revision started extra requests: " + (jobs.length - before - 1));
      await finish(before, ["t-0007"]);
      return link()?.href.endsWith("/t-0007");
    })()`));
    await click(".td-next");
    await until("document.querySelector('.td-page')?.innerText.includes('ありません') && document.querySelector('.sd-back')");
  }
  if (scenario === "turns") {
    for (const width of [1440, 390]) {
      await viewport(width);
      await go("/todos");
      await until("document.querySelector('.td-card')");
      assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.td-counts b'),e=>e.innerText)"), ["6","2","4","3"]);
      assert(await evaluate(`(()=>{
        const text=document.querySelector('.td-page').innerText;
        const cells=Array.from(document.querySelectorAll('.td-counts>div'),e=>e.getBoundingClientRect());
        const rows=[...document.querySelectorAll('a.td-card')];
        const box=(row,sel)=>row.querySelector(sel).getBoundingClientRect();
        const due=rows.map(row=>box(row,'.td-due'));
        return rows.length===9 && cells[0].top===cells[1].top && (cells[0].top===cells[2].top)===(${width}===1440)
          && text.includes('推奨 b（案乙）') && text.includes('本文なし（題だけ）') && !/非表示|開いている/.test(text)
          && rows[6].innerText.includes('回答の訂正') && !rows[6].innerText.includes('あと')
          && rows[8].innerText.includes('回答の回収') && box(rows[0],'.td-card__meta').top>=box(rows[0],'.td-card__ttl').bottom
          && (${width}===390 ? due[0].top>=box(rows[0],'.td-card__meta').bottom : due.every(r=>Math.abs(r.right-due[0].right)<1));
      })()`));
      await capture("list-a-" + width);
      await evaluate("document.querySelector('.td-tags a').click()");
      await until("document.querySelectorAll('.td-card').length===1 && document.querySelector('.td-counts b').innerText==='1'");
    }
    await go("/todos?closed=1");
    await until("document.querySelector('[data-id=t-0011]')");
    for (const id of ["t-0010","t-0011"]) {
      const text = await evaluate(`document.querySelector('[data-id=${id}]').innerText`);
      const time = new Date("2026-11-04T10:01:00Z");
      const clock = [time.getHours(), time.getMinutes()].map(n => String(n).padStart(2, "0")).join(":");
      assert.match(text, new RegExp("回答の回収 .*" + clock + " agent"));
    }
    assert(!requests.some(([,url])=>url.includes("/todos/t-")));
    assert(requests.some(([,url])=>url.endsWith("/api/v1/todos?status=all")));
  }
  if (scenario === "old") {
    for (const width of [1440, 390]) {
      await viewport(width);
      await go("/todos");
      await until(`document.querySelector('.td-card')?.innerText.includes('未回答')`);
      await evaluate("document.querySelector('.td-card').click()");
      await until("document.querySelector('h1')?.textContent==='<b>題だけ'");
      assert(
        await evaluate(
          `document.querySelector('.td-cover').innerText.includes('未回答')&&!document.querySelector('.td-body,iframe,.td-options,form')`
        )
      );
      assert(await evaluate("document.querySelector('.td-reading').innerText==='この問いには本文・選択肢・推奨がありません。'"));
      await capture("detail-old-" + width);
    }
    await go("/todos?closed=1");
    await until("document.querySelector('[data-id=t-0002]')?.innerText.includes('完了')");
  }
  if (scenario === "old") {
    await go("/todo-body");
    assert.equal(await evaluate("document.querySelector('main').textContent"), "");
    await go("/todos");
    await until("document.querySelector('.td-card')");
    assert(
      await evaluate(`(async()=>{
      const view=(await import("/assets/views/todos.js")).default;
      const root=document.querySelector("#view");
      const jobs=[];
      const native=fetch;
      window.fetch=url=>url.includes("/todos/t-")?new Promise(resolve=>jobs.push(resolve)):native(url);
      const show=(repository,revision)=>view.render(root,{repository,projection:{keys:new Set([repository]),all:[]},data:{revision},route:{params:new URLSearchParams(),todo:"t-0001",path:"/todos"},href:x=>x});
      const finish=async(i,body)=>{
        jobs[i]({ok:true,json:async()=>({todo:{title:body,id:"t-0001",status:"open",body}})});
        // Drain the mocked fetch/json promise chain before the next revision.
        await new Promise(r=>setTimeout(r,0));
      };
      const a="github.com/example/repo",b="github.com/example/other";
      show(a,1); show(b,1); show(a,2);
      await finish(2,"新");
      const deadline=performance.now()+10000;
      while(!root.querySelector(".td-body iframe")?.height) {
        if(performance.now()>deadline) throw Error("frame was not mounted");
        await new Promise(r=>setTimeout(r,20));
      }
      const current=root.querySelector(".td-body iframe");
      await finish(0,"旧"); await finish(1,"別");
      show(a,3); await finish(3,"新");
      const kept=current&&current===root.querySelector("iframe")&&root.querySelector("pre").textContent==="新";
      show(b,4); view.dispose(); await finish(4,"破棄");
      return kept&&!root.querySelector("iframe");
    })()`)
    );
  }
  if (scenario === "legacy") {
    await go(path + "/t-7k3m");
    await until("document.querySelector('.td-cover')?.innerText.includes('窓口に電話する')");
    assert(!(await evaluate("!!document.querySelector('.td-body,.td-options')")));
    await go(path + "/t-0000");
    await until("document.querySelector('main')?.innerText.includes('どちら')", true);
    assert(
      await evaluate(
        "document.querySelectorAll('.td-subtasks li').length===2&&document.querySelector('.td-tag').innerText.includes('spec')"
      )
    );
    await go(path + "/t-abcd");
    await until("document.querySelector('.td-history')?.children.length===2");
    assert(
      await evaluate(
        "document.querySelector('.td-kv .sd-mono')?.textContent==='log.md'&&!document.querySelector('a[href$=md]')"
      )
    );
  }
  if (scenario === "references") {
    await go(path + "/t-0001");
    await until("document.querySelector('main')?.textContent.includes('先に禁止')", true);
    const actual = await evaluate(
      `[...document.querySelectorAll("main > p, blockquote > p, .ds-sources li")].map(row =>
        [row.textContent, row.querySelector("a")?.href ?? null])`,
      frame
    );
    assert.deepEqual(actual, data);
    assert.equal(await evaluate("document.querySelectorAll('main a').length", frame), data.filter(([, url]) => url).length);
  }
  if (scenario === "materials") {
    const [good, tail] = data;
    await go(path + "/t-0001");
    await until("document.querySelector('main')?.innerText.includes('開く')", true);
    const hrefs = (selector) =>
      `[...document.querySelectorAll("${selector}")].map(a=>a.target==="_blank"&&a.rel==="noopener noreferrer"&&a.referrerPolicy==="no-referrer"&&a.href)`;
    assert.deepEqual(await evaluate(hrefs(".td-links a")), [good, tail]);
    assert.deepEqual(await evaluate(hrefs("main a"), frame), [good, good, tail, good, good]);
    assert.equal(await evaluate("document.querySelector('main a').textContent", frame), "費用 *概算*");
    assert.equal(await evaluate("document.querySelector('.ds-sources a').textContent", frame), "資料 *詳細*");
    assert(!requests.some(([, url]) => url === good));

    allowedMaterial = good;
    await evaluate("document.querySelector('main a').click()", frame);
    let tab;
    for (let i = 0; i < 100 && !tab; i++) {
      tab = (await send("Target.getTargets", {}, null)).targetInfos.find(
        (t) => t.url === good && t.title === "Test material"
      );
      if (!tab) await sleep(50);
    }
    assert(tab);
    assert.deepEqual(requests.filter(([, url]) => url === good), [["GET", good]]);
    const s = popups.get(tab.targetId);
    assert(s);
    assert(await evaluate('window.opener===null&&document.referrer===""&&document.title==="Test material"', { s }));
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
      ".ds-card__badges .ds-badge[data-tone=warning]:first-child": "要承認",
      ".ds-card__badges .ds-badge[data-tone=warning]:nth-child(2)": "重要",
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
  // Each code block of a task has its own frame, language name and button; the button copies that block alone.
  if (scenario === "code") {
    await go(path + "/t-0001");
    await until("document.querySelectorAll('.ds-code').length===" + data.length, true);
    const blocks = await evaluate(
      `(()=>{
        window.copied=[];
        Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async text=>{window.copied.push(text)}}});
        return [...document.querySelectorAll(".ds-code")].map(box=>{
          const pre=box.querySelector("pre"),style=getComputedStyle(pre),frame=getComputedStyle(box);
          box.querySelector(".ds-code__copy").click();
          return {language:box.querySelector(".ds-code__lang").textContent,shown:pre.textContent.trimEnd(),
            framed:frame.borderTopStyle==="solid"&&parseFloat(frame.borderTopWidth)>0,
            filled:[style,frame].some(s=>s.backgroundColor!=="rgba(0, 0, 0, 0)")};
        });
      })()`,
      frame
    );
    await until(`document.querySelectorAll(".ds-code__copy[data-copied=true]").length===${data.length}`, true);
    assert.deepEqual(await evaluate("window.copied", frame), data.map(([, text]) => text));
    assert.deepEqual(blocks.map((block) => block.language), data.map(([language]) => language));
    assert.ok(blocks.every((block) => block.framed && block.filled), JSON.stringify(blocks));
    // Without the clipboard API (plain http on another machine) the button still copies through the selection.
    assert.ok(await evaluate(
      `(async()=>{
        Object.defineProperty(navigator,"clipboard",{configurable:true,value:undefined});
        let picked=null;
        document.execCommand=()=>{picked=document.activeElement.value;return true};
        document.querySelector(".ds-code__copy").click();
        await new Promise(done=>setTimeout(done));
        return picked===${JSON.stringify(data[0][1])}&&!document.querySelector("body>textarea");
      })()`,
      frame
    ));
  }
  if (scenario === "decision") {
    for (const numbered of [false, true]) {
      const width = numbered ? 390 : 1440;
      await viewport(width);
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
          getComputedStyle(list.firstChild).borderTopWidth==="1px" &&
          getComputedStyle(list.lastChild).borderTopWidth==="2px" &&
          getComputedStyle(list.lastChild).borderColor===getComputedStyle(document.querySelector(".td-cover")).borderTopColor &&
          list.lastChild.textContent.includes("理由") && list.lastChild.textContent.includes("<b>安全") &&
          group.textContent.split("<b>安全").length===2 && !list.lastChild.querySelector(".td-reason b b") && group.lastChild.nodeType===8 &&
          group.nextElementSibling.matches(".td-kv");
      })()`)
      );
      await capture("detail-a-" + width);
      await evaluate("document.querySelector('.td-options').scrollIntoView({block:'center'})");
      await capture("options-" + width);
    }
    await go(path + "/t-0003");
    await until("document.querySelector('.td-options')");
    assert(await evaluate(`document.querySelector(".td-options li:first-child").innerText.includes("選んだ")
      && !document.querySelector(".td-options li:last-child").innerText.includes("選んだ")
      && !document.querySelector(".td-body")`));
    await go(path + "/t-0004");
    await until("document.querySelector('.td-options')");
    assert(await evaluate(`!document.querySelector(".td-options [data-recommended='1'],.td-reason,.td-body")
      && !document.querySelector(".td-decision").innerText.includes("ありません")`));
  }
  if (scenario === "plain") {
    const [id, text] = data;
    await openDetail(id);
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
  if (scenario === "missing") {
    for (const part of [
      "/assets/views/todos/frame.js",
      "/todo-body",
      "/assets/views/todos/body.js",
      "/assets/views/todos/body.css",
      "/ds/ds.css",
      "/ds/vendor/marked.umd.js",
      "silent",
      "/vendor/plantuml/1.2026.6/viz-global.js",
      "/vendor/plantuml/1.2026.6/plantuml.js",
    ]) {
      missing = part;
      console.log("inject", part);
      await go(path + "/t-0001?case=" + encodeURIComponent(part));
      if (part.startsWith("/vendor/")) {
        await until("document.querySelectorAll('figure[data-status=failed] details[open]').length===2", true);
        assert(await evaluate("document.querySelector('main').innerText.includes('残る文')", frame));
      } else {
        await until("document.querySelector('.td-body details[open]')&&!document.querySelector('.td-body iframe')");
        assert.equal(await evaluate("document.querySelector('.td-body pre').textContent"), data);
        assert(await evaluate("document.querySelector('.td-body').innerText.includes('表示できません')"));
      }
      assert(
        await evaluate(
          `document.querySelector('.td-cover').innerText.includes("未回答")&&document.querySelector(".td-decision").lastChild.nodeType===8&&document.querySelector(".td-options .td-reason").textContent.includes("<b>安全")`
        )
      );
    }
  }
  if (scenario === "untrusted") {
    await openDetail("t-0001");
    await until("document.querySelector('.ds-card')", true);
    assert(
      await evaluate(
        `!window.ran&&!document.querySelector("main script,main img,main a,main iframe,main [onclick],main [style]")`,
        frame
      )
    );
    await until("!!document.querySelector('.td-body iframe')?.height");
    assert(await evaluate('parent !== self && origin === "null"', frame));
    assert.equal(await evaluate("parent !== top", frame), embedded);
    assert.deepEqual(await evaluate("window.fakes", frame), []);
    const height = await evaluate("document.querySelector('.td-body iframe').height");
    await evaluate(
      `[0,-1,Infinity,NaN,{type:'save',url:'/api/v1/todos'},'ready'].forEach(x=>testPort.postMessage(x))`,
      frame
    );
    await sleep(80);
    assert.equal(await evaluate("document.querySelector('.td-body iframe').height"), height);
    const bad = await evaluate(
      `(()=>{
      const head='<svg xmlns="http://www.w3.org/2000/svg" width="50" height="60" viewBox="0 0 50 60">';
      const line='<path style="stroke:#123456;stroke-width:2;fill:none;unknown:1" d="M1 2 L40 30"/>';
      const safe=head+'<text x="1" y="12">題</text>'+line+'</svg>';
      const node=safeSvg(safe.replace("題", "題 onload=文字"));
      if(node.querySelector("[style],[unknown]")||node.querySelector("path").getAttribute("stroke-width")!=="2") throw Error("style");
      for(const fill of ['<path d="M1 2 L40 30 L1 25 Z"/>','<polygon points="1,2 40,30 1,25"/>']) {
        if(!safeSvg(safe.replace(line,fill))) throw Error("lost visible fill");
      }
      return [
        ...['<path d="M1 2 L40 30"/>','<path d="M1 1 L2 2 L30 30 Z"/>','<polyline points="1,1 2,2 3,3"/>',
          '<polygon points="1,2 40,30"/>'].map(x=>safe.replace(line,x)),
        ...['<script/>','<image/>','<use/>','<foreignObject/>','<a/>','<animate/>','<g xmlns="urn:bad"/>','<g onload="x"/>','<g href="x"/>','<g style="fill:url(x)"/>'].map(x=>safe.replace('</svg>',x+'</svg>')),
        safe.replace('<svg ', '<svg onload="window.ran=true" '),
        safe.replace('</svg>', '<g\\n onclick = "window.ran=true"/></svg>'),
        ...["scale(0)","scale(1 0)","matrix(1 2 2 4 0 0)","translate(600 0)"].map(t=>
          safe.replace('<text','<g transform="'+t+'"><text').replace('</svg>','</g></svg>')),
        '<!DOCTYPE svg>'+safe,'<?x foo?>'+safe,safe.replace('M1 2','M1e999 2'),safe.replace('stroke:#123456','stroke:none'),
        safe.replace('<path','<path opacity="0"'),safe.replace('<text','<text fill="none"'),safe.replace('width="50"','width="0"')
      ].filter(xml=>{try{safeSvg(xml);return true}catch{return false}});
    })()`,
      frame
    );
    assert.deepEqual(bad, []);
    assert.deepEqual(await evaluate("window.parsedHandlers", frame), []);
    assert(
      await evaluate(`(async()=>{
      const f=document.querySelector(".td-body iframe"),h=f.height;
      const c=new MessageChannel();let answered=false;
      c.port1.onmessage=()=>answered=true;
      f.contentWindow.postMessage("todo-body","*",[c.port2]);
      for(const payload of [1,-1,Infinity,NaN,{type:"save",url:"/api/v1/todos"}]) window.postMessage(payload,"*");
      await new Promise(r=>setTimeout(r,100));
      return !answered&&h===f.height&&!window.ran;
    })()`)
    );
  }
  if (scenario === "denied") {
    await go(path + "/t-0001");
    await until("document.querySelectorAll('figure[data-status=failed] details[open]').length===" + data.length, true);
    assert.deepEqual(await evaluate(`[...document.querySelectorAll("figure details pre")].map(p=>p.textContent.trimEnd())`, frame), data);
    assert(await evaluate(`!document.querySelector(".ds-diagram svg") && [...document.querySelectorAll("figure")].every(
      f=>f.innerText.includes("禁止された参照または命令"))`, frame));
  }
  if (scenario === "filter") {
    await go(path + "/t-0001");
    await until("document.querySelectorAll('figure[data-status]').length===" + data.length, true);
    const sources = data.map(([line]) => "@startuml\n" + line + "\n@enduml");
    assert.deepEqual(await evaluate(`["Alice -> Bob: hi", "[A] --> [B]", "!include x"].map(prohibited)`, frame),
      [false, false, true]);
    const denied = await evaluate(`${JSON.stringify(sources)}.map(prohibited)`, frame);
    assert.deepEqual(sources.filter((_, i) => denied[i] !== data[i][1]), []);
    assert.deepEqual(await evaluate("window.calls", frame), sources.filter((_, i) => !data[i][1]));
    assert(await evaluate(`[...document.querySelectorAll('figure')].every(f =>
      f.dataset.status === "success" || (f.dataset.status === "failed" && !f.querySelector("svg") &&
      f.querySelector("details").open && f.innerText.includes("禁止された参照または命令")))`, frame));
  }
  if (scenario === "recovery") {
    await go(path + "/t-0001");
    await until("document.querySelectorAll('figure[data-status]').length===" + data.length, true);
    await sleep(200);
    assert.deepEqual(await evaluate("parsedEvents", frame), []);
    assert(await evaluate("!window.ran", frame));
    assert.deepEqual(
      await evaluate(
        `[...document.querySelectorAll("figure")].map(f=>f.querySelector("svg")?"ok":f.querySelector("details").open&&f.querySelector(".ds-diagram__error")?"failed":"lost")`,
        frame
      ),
      data.map((c) => (c === "ok" ? "ok" : "failed"))
    );
    assert(await evaluate("document.querySelectorAll('figure')[3].innerText.includes('時間切れ')", frame));
  }
  if (scenario === "narrow") {
    await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
    const [repository, long] = data;
    await go("/r/" + repository + "/todos/t-0001");
    await until("document.querySelector('.ds-diagram svg')", true);
    assert((await evaluate("document.querySelector('.td-cover__kicker').innerText")).includes(repository.split("/").at(-1)));
    for (const [ctx, selectors] of [
      [null, [".td-options .ds-docid", ".sd-kv dd .ds-docid"]],
      [frame, [".ds-card .ds-badge", ".ds-decision .ds-badge"]],
    ]) {
      for (const selector of selectors)
        assert.equal(await evaluate(`document.querySelector('${selector}')?.textContent`, ctx), long, selector);
      const overflow = await evaluate(
        `[...document.querySelectorAll('.ds-badge,.ds-docid')].filter(e=>{
          const rect=e.getBoundingClientRect();
          if (!rect.width || e.scrollWidth>e.clientWidth || rect.left<0 || rect.right>document.documentElement.clientWidth) return true;
          for (let p=e.parentElement;p;p=p.parentElement) {
            if(getComputedStyle(p).overflowX==="visible") continue;
            const bounds=p.getBoundingClientRect();
            if(rect.left<bounds.left || rect.right>bounds.right) return true;
          }
          return false;
        }).map(e=>e.parentElement.className+" "+e.className)`,
        ctx
      );
      assert.deepEqual(overflow, []);
      const dims = await evaluate(
        `[document.documentElement,...document.querySelectorAll('#view,.td-page,main')].map(e=>[e.className,e.clientWidth,e.scrollWidth])`,
        ctx
      );
      for (const [, client, width] of dims) assert(width <= client && client <= 390, JSON.stringify(dims));
    }
    const measured = await evaluate(
      `(()=>{
      document.querySelector('figure:not(.ds-code) button').click();
      const regions=['.ds-code pre','.ds-table__scroll','.ds-diagram__canvas'].map(s=>document.querySelector(s));
      return regions.map(e=>{
        e.scrollLeft=e.scrollWidth;
        return [e.scrollLeft,e.clientWidth,e.scrollWidth];
      });
    })()`,
      frame
    );
    assert(
      measured.every(([x, w, total]) => x > 0 && x + w >= total - 1),
      JSON.stringify(measured)
    );
    assert(await evaluate("document.querySelector('main').innerText.endsWith('末尾')", frame));
    for (const width of [390, 1440]) {
      await viewport(width);
      await until("document.querySelector('.td-reason')?.textContent.length>175");
      assert(await evaluate("document.querySelector('.td-reason').scrollWidth<=document.querySelector('.td-reason').clientWidth"));
      await capture("long-" + width);
    }
  }
  if (scenario === "shipped") {
    // iss-00842 T-03: the minimal examples copied from the shipped todo.md.
    await go(path + "/t-0001");
    await until("document.querySelector('main')?.innerText.includes('末尾') && document.querySelector('.ds-diagram svg')", true);
    const expected = {
      ".ds-details .ds-details__body": "長い経緯",
      ".ds-summary li": "推奨は a",
      ".ds-decision__head": "採用2026-12-01",
      ".ds-decision__rows dd": "見落としが減る",
      ".ds-cards[data-cols='2'] .ds-card:nth-child(2)": "メールのまま",
      ".ds-card__badges .ds-badge[data-tone=success]": "推奨",
      ".ds-pair__box[data-kind=pros]": "早く気づく",
      ".ds-pair__box[data-kind=cons]": "ミュート",
      ".ds-compare th.is-rec": "a チャット",
      ".ds-steps[data-layout=vertical] .ds-step__body": "設定を書く",
      ".ds-flow-chain__desc": "障害を見つける",
      ".ds-sources li a": "通知先の比較資料",
      "main>pre": ":::callout 使えない",
    };
    for (const [tone, text] of Object.entries({note: "前提", tip: "読む順", warning: "金曜", danger: "戻らない", success: "通った"}))
      expected[".ds-callout[data-tone=" + tone + "]"] = text;
    for (const [selector, text] of Object.entries(expected))
      assert(await evaluate(`document.querySelector(${JSON.stringify(selector)})?.textContent.includes(${JSON.stringify(text)})`, frame), selector);
    assert.equal(await evaluate("document.querySelectorAll('main>pre').length", frame), 1);
    assert.equal(await evaluate("document.querySelectorAll('.ds-diagram svg').length", frame), 1);
  }
  if (scenario === "layout") {
    // iss-00842 T-01 and T-02. TODO_SHOTS keeps the boxes for the before/after record.
    const near = (a, b) => Math.abs(a - b) <= 1;
    const record = {};
    for (const width of [1440, 1024, 390]) {
      await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });
      await send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: width === 390 });
      await go(path + "/t-0001");
      await until("document.querySelector('.ds-diagram svg') && document.querySelector('main')?.innerText.includes('末尾')", true);
      await sleep(300);
      const outer = await evaluate(`(()=>{
        const box=s=>document.querySelector(s).getBoundingClientRect().toJSON();
        return {reading:box(".td-reading"), body:box(".td-body"), panel:box(".td-panel"), frame:box(".td-body iframe"),
          border:getComputedStyle(document.querySelector(".td-body")).borderTopWidth,
          scroll:[document.documentElement.scrollWidth, document.documentElement.clientWidth]};
      })()`);
      const inner = await evaluate(`(()=>{
        const box=e=>e.getBoundingClientRect().toJSON(), main=document.querySelector("main");
        return {main:box(main), font:parseFloat(getComputedStyle(document.documentElement).fontSize), theme:document.documentElement.dataset.theme,
          measure:getComputedStyle(document.querySelector("main>p")).maxInlineSize,
          paragraphs:[...document.querySelectorAll("main>p")].map(box),
          list:box(document.querySelector("main>ul")),
          parts:[".ds-cards",".ds-compare","main>.ds-table:not(.ds-compare)",".ds-code","figure:not(.ds-code)"].map(s=>box(document.querySelector(s))),
          scroll:[document.documentElement.scrollWidth, document.documentElement.clientWidth]};
      })()`, frame);
      record[width] = { outer, inner };
      if (process.env.TODO_SHOTS) writeFileSync(process.env.TODO_SHOTS + "/layout.json", JSON.stringify(record, null, 1));
      const facts = JSON.stringify(record[width]);
      assert(outer.scroll[0] <= outer.scroll[1] && inner.scroll[0] <= inner.scroll[1], facts);
      assert(near(outer.body.width, outer.reading.width), facts);
      for (const part of inner.parts) assert(near(part.width, inner.main.width) && near(part.left, inner.main.left), facts);
      for (const p of [...inner.paragraphs, inner.list]) assert(near(p.left, inner.main.left), facts);
      // The body has no frame of its own, and reads in the light scheme the shell uses.
      assert(outer.border === "0px" && near(outer.frame.width, outer.body.width) && inner.theme === "light", facts);
      // The answer form follows the body at every width (2026-12-20).
      assert(outer.panel.top >= outer.reading.bottom && near(outer.panel.width, outer.reading.width), facts);
      if (width === 390) {
        // Unchanged narrow layout: no measure, paragraphs use the whole frame.
        for (const p of inner.paragraphs) assert(near(p.width, inner.main.width), facts);
      } else {
        // The measure applies only once the frame is wider than the former 726px inner width.
        for (const p of inner.paragraphs)
          assert(p.width <= 46 * inner.font + 1 && (inner.main.width > 726 ? p.width < inner.main.width : near(p.width, inner.main.width)), facts);
      }
      if (width === 1440) {
        assert(outer.body.width > 760, facts);
        for (const part of inner.parts) assert(part.width > 760, facts);
      }
      const regions = await evaluate(`(()=>{
        document.querySelector('figure:not(.ds-code) button').click();
        return ['.ds-code pre','main>.ds-table:not(.ds-compare) .ds-table__scroll','.ds-diagram__canvas'].map(s=>{
          const e=document.querySelector(s);
          e.scrollLeft=e.scrollWidth;
          return [e.scrollLeft,e.clientWidth,e.scrollWidth];
        });
      })()`, frame);
      assert(regions.every(([x, w, total]) => x > 0 && x + w >= total - 1), JSON.stringify(regions));
      assert(await evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth", frame));
      assert(await evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"));
      if (width === 390) {
        assert(await evaluate("Math.abs(document.querySelector('.td-dock').getBoundingClientRect().bottom-innerHeight)<1"));
        await evaluate("document.querySelector('.td-dock button').click()");
        assert(await evaluate("document.activeElement.matches('textarea') && !document.querySelector('.td-dock').offsetHeight"));
        await evaluate("document.querySelector('.td-body details summary').click()");
        assert(await evaluate("document.querySelector('.td-body details').open && document.querySelector('.td-body details pre').textContent.endsWith('末尾')"));
      }
    }
    // The body follows the shell's scheme: dark text on the dark ground, and a scheme change redraws it.
    for (const width of [390, 1440]) {
      await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "dark" }] });
      await send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: width === 390 });
      await go(path + "/t-0001");
      await until("document.documentElement.dataset.theme==='dark' && document.querySelector('main')?.innerText.includes('末尾')", true);
      const ground = await evaluate("[getComputedStyle(document.querySelector('[data-view=todos]')||document.body).getPropertyValue('--ds-bg').trim(), getComputedStyle(document.documentElement).backgroundColor]");
      const colors = await evaluate(`[getComputedStyle(document.documentElement).backgroundColor,
        getComputedStyle(document.querySelector('main>p')).color, getComputedStyle(document.documentElement).colorScheme,
        document.documentElement.scrollWidth<=document.documentElement.clientWidth]`, frame);
      // The painted ground of the body equals the shell's dark ground.
      assert(colors[0] === ground[1] && colors[2] === "dark" && colors[3], JSON.stringify([ground, colors]));
      const [r, g, b] = colors[1].match(/\d+/g).map(Number);
      assert(r + g + b > 600, colors[1]);
      assert(await evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"));
    }
    // A scheme change recolours the same frame and keeps the answer form (its draft) in place.
    await evaluate("window.reading=document.querySelector('.td-body iframe');window.form=document.querySelector('.td-panel textarea')");
    await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });
    await until("document.documentElement.dataset.theme==='light' && document.querySelector('main')?.innerText.includes('末尾')", true);
    assert(await evaluate("window.reading===document.querySelector('.td-body iframe') && window.form===document.querySelector('.td-panel textarea')"));
    missing = "/todo-body";
    await viewport(1440);
    await go(path + "/t-0001?case=failed");
    await until("document.querySelector('.td-body details[open]')&&!document.querySelector('.td-body iframe')");
    missing = "";
  }
  if (scenario === "diagrams") {
    await go(path + "/t-0001");
    await until("document.querySelector('main')?.innerText.includes('後の文')", true);
    assert.equal(
      await evaluate("document.querySelector('main > pre:last-child code')?.textContent", frame),
      "```plantuml id=open\nAlice -> Bob: 未閉鎖"
    );
    const allowed = ["50% off (today only)", "75% savings (US)", "% date()", "Hello! 50% 完了"];
    const blocked = ["%date()", "%date ()", '%load_json("x")', "!include x", "[[x]]", "<img:x>", "https://example.test"];
    for (const [labels, expected] of [[allowed, false], [blocked, true]]) {
      for (const label of labels) {
        const source = `@startuml\nAlice -> Bob: ${label}\n@enduml`;
        assert.equal(await evaluate(`prohibited(${JSON.stringify(source)})`, frame), expected, label);
      }
    }
    const [examples, labels] = data;
    const count = 10 + examples.length;
    assert.equal(await evaluate("document.querySelectorAll('figure').length", frame), count);
    await until("document.querySelectorAll('figure[data-status]').length===" + count, true);
    const result = await evaluate(
      `[...document.querySelectorAll('figure')].map(f=>({
      original:f.querySelector("details pre").textContent.trimEnd(),
      words:[...f.querySelectorAll("svg text")].map(t=>t.textContent).join(" "),
      state:f.dataset.status, text:f.innerText.slice(0,90), raw:f.querySelector('details').open,
      svg:f.querySelectorAll('svg').length,
      visible:[...f.querySelectorAll('svg')].every(svg=>{
        const r=svg.getBoundingClientRect();
        return r.width>0&&r.height>0&&!svg.querySelector('[style]')&&
          [...svg.querySelectorAll('line,path')].some(l=>getComputedStyle(l).stroke!=="none"&&l.getTotalLength()>0)&&
          [...svg.querySelectorAll('polygon,path')].some(l=>getComputedStyle(l).fill!=="none"&&getComputedStyle(l).opacity!=="0")&&
          [...svg.querySelectorAll('text')].every(l=>getComputedStyle(l).fill!=="none"&&l.getBBox().height>0);
      })
    }))`,
      frame
    );
    assert(await evaluate("wasmCalls>0", frame));
    console.log("PlantUML style refusals", violations.length);
    if (process.env.TODO_CAPTURE) {
      for (const [index, sel] of ["first", "last"].entries()) {
        await evaluate(`document.querySelector("figure:${sel}-of-type").scrollIntoView({block:"center"})`, frame);
        await sleep(150);
        const { data } = await send("Page.captureScreenshot");
        (await import("node:fs")).writeFileSync(process.env.TODO_CAPTURE + index + ".png", Buffer.from(data, "base64"));
      }
    }
    assert.deepEqual(
      result.slice(0, 10).map((x) => x.svg),
      [1, 1, 1, 0, 0, 0, 0, 0, 0, 1]
    );
    assert(result.every((x) => x.visible && x.raw === !x.svg));
    const rendered = result.slice(10);
    assert.deepEqual(rendered.map(x => x.original), examples);
    assert.deepEqual(rendered.map(x => x.state), labels.map(label => label ? "success" : "failed"));
    assert.match(rendered[1].text, /禁止された参照または命令/);
    assert.match(rendered[2].text, /構文と原文/);
    for (const [i, label] of labels.entries()) {
      const { svg, words } = rendered[i];
      assert.equal(svg, label ? 1 : 0);
      if (!label) continue;
      assert(words.includes("Alice") && words.includes("Bob"), words);
      assert(words.replaceAll("«", "<<").replaceAll("»", ">>").includes(label), words);
    }
    assert(await evaluate(`["前の文", "後の文"].every(t=>document.querySelector("main").innerText.includes(t))`, frame));
    assert(await evaluate(`["案甲", "案乙"].every(t=>document.querySelector(".td-options").innerText.includes(t))`));
    assert.match(result[0].text, /Alice[\s\S]*Bob/);
    assert.match(result[1].text, /50% off \(today only\)/);
    assert.match(result[2].text, /% date\(\)/);
    assert.match(result[9].text, /Client[\s\S]*Server/);
    for (const file of ["viz-global.js", "plantuml.js"])
      assert(requests.some(([, url]) => url === base + "/vendor/plantuml/1.2026.6/" + file));
    assert(
      violations.every(
        ([rule, uri, source]) =>
          rule === "style-src-attr" && uri === "inline" && source === base + "/vendor/plantuml/1.2026.6/plantuml.js"
      )
    );
  }
  if (["filter", "denied", "diagrams", "recovery"].includes(scenario)) {
    assert.equal(await evaluate(address), base + path + "/t-0001");
    assert.equal(await evaluate("location.href", frame), base + "/todo-body");
    assert.equal(popups.size, 0);
    const resources = await evaluate('performance.getEntriesByType("resource").map(r=>r.name)', frame);
    const expected = [
      "/ds/ds.css", "/assets/views/todos/body.css", "/ds/vendor/marked.umd.js", "/ds/code-block.js", "/assets/views/todos/body.js",
      "/vendor/plantuml/1.2026.6/viz-global.js", "/vendor/plantuml/1.2026.6/plantuml.js",
    ].map(url => base + url);
    assert.deepEqual(resources.filter(url => !expected.includes(url)), []);
  }
  assert.deepEqual(errors, []);
  if (["narrow","consumer","layout","shipped"].includes(scenario))
    assert(
      violations.every(
        ([rule, uri, source]) =>
          rule === "style-src-attr" && uri === "inline" && source === base + "/vendor/plantuml/1.2026.6/plantuml.js"
      )
    );
  else if (scenario !== "diagrams") assert.deepEqual(violations, []);
  if (!["diagrams", "narrow", "recovery", "missing", "filter", "consumer", "layout", "shipped"].includes(scenario))
    assert(!requests.some(([, url]) => url.includes("/vendor/plantuml")));
} catch (e) {
  console.error(e, requests.slice(-8), errors);
  throw e;
} finally {
  await stop();
  clearTimeout(deadline);
  process.off("SIGTERM", abortRun);
}
