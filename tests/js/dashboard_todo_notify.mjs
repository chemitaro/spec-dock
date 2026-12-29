// The human-task detail drawn by the real screen over the fake DOM: the recipient's problem before an answer, and the
// saved answer and its notification kept apart. No browser, server or network; the only answers are the stub's below.
//
// stdin: a list of cases {todo?, answer?, problem?, notification?, embed?, route?, post?, reread?}; stdout: what each drew.
// `post` and `reread` are fields laid over the document the stub returns after a save and on the next read.
import { readFileSync } from "node:fs";
import { Element, install, json, settle } from "./fake_dom.mjs";

const cases = JSON.parse(readFileSync(0, "utf8"));
const REPO = "github.com/example/project";
const ID = "t-0123";
const AT = "2026-11-04T00:00:00Z";
const NEXT = "2026-11-04T01:00:00Z";
const revision = (c) => c.repeat(64);

let served;
let afterPost;
const posts = [];
install({
  fetch: async (url, options = {}) => {
    if (options.method === "POST") {
      posts.push({ url, body: JSON.parse(options.body) });
      served = afterPost.reread;
      return afterPost.saved ? json(afterPost.saved) : json({}, 500);
    }
    if (url.includes(`/todos/${ID}`)) return json(served);
    return json({ items: [], repositories: [], summaries: [] });
  },
});
globalThis.history = { state: null, replaceState() {}, pushState() {} };
globalThis.ResizeObserver = class {
  observe() {}
  disconnect() {}
};
globalThis.setInterval = () => 1; // the reads are asked for by hand
Object.defineProperty(Element.prototype, "value", {
  get() { return this.typed ?? ""; },
  set(v) { this.typed = String(v); },
});
const view = (await import("../../src/spec_dock/assets/dashboard/views/todos.js")).default;

const event = (action, at, note) => ({ at, by: action === "answer_collected" ? "agent" : "human", action, note });
const HISTORY = {
  none: [],
  pending: [event("answered", AT, "前の回答")],
  collected: [event("answered", AT, "前の回答"), event("answer_collected", AT)],
};

function detail({ answer = "none", todo = {}, problem, notification }) {
  const history = HISTORY[answer].map((e) => ({ ...e }));
  if (answer === "collected") history[1].collection_id = "c-1";
  const status = answer === "pending" ? "answered" : "open";
  const doc = {
    repository: REPO,
    revision: revision("a"),
    todo: { id: ID, title: "架空の問い", kind: "decide", status, options: [], resolution: null, created_at: AT, history, ...todo },
    derived: { answer_state: answer, answer_index: history.length ? 0 : null, effective_status: todo.status ?? status, collection_id: answer === "collected" ? "c-1" : null },
  };
  if (problem !== undefined) doc.reply_target_problem = problem;
  if (notification !== undefined) doc.notification = notification;
  return doc;
}

function savedOf(doc, text) {
  const saved = structuredClone(doc);
  saved.revision = revision("b");
  saved.todo.status = "answered";
  saved.todo.history.push(event(doc.derived.answer_state === "pending" ? "answer_edited" : "answered", NEXT, text));
  Object.assign(saved.derived, { answer_state: "pending", answer_index: doc.todo.history.length, effective_status: "answered" });
  return saved;
}

function drawn(root) {
  const text = (selector) => root.querySelector(selector)?.textContent.trim() ?? null;
  const panel = root.querySelector(".td-panel");
  return {
    target: text(".td-unreachable"),
    role: root.querySelector(".td-unreachable")?.getAttribute("role") ?? null,
    notify: root.querySelector(".td-notify") ? root.querySelectorAll(".td-notify span").map((el) => el.textContent) : null,
    saved: text(".td-saved"),
    state: text(".td-notice b"),
    form: !!root.querySelector(".td-answer textarea"),
    status: text(".td-answer [role=status]"),
    order: panel.elements.map((el) => el.className),
  };
}

const out = [];
for (const item of cases) {
  const root = new Element("main");
  const route = item.route ?? ID;
  const params = new URLSearchParams(item.embed ? "embed=1" : "");
  const ctx = {
    repository: REPO,
    embed: !!item.embed,
    route: { todo: route, path: `/r/${REPO}/todos/${route}`, params },
    projection: { keys: new Set([REPO]) },
    data: { revision: "1" },
    href: (path) => path,
  };
  served = detail(item);
  const result = {};
  view.render(root, ctx);
  await settle();
  result.before = drawn(root);
  if (item.post) {
    const count = posts.length;
    const next = savedOf(served, "新しい回答");
    const saved = item.post === "lost" ? null : { ...next, ...item.post };
    afterPost = { saved, reread: { ...next, ...item.reread } };
    const input = root.querySelector("textarea");
    input.value = "新しい回答";
    input.oninput();
    result.enabled = !root.querySelector(".td-send").disabled;
    await root.querySelector(".td-send").onclick();
    await settle();
    result.after = drawn(root);
    result.posts = posts.slice(count).map(({ body }) => body);
    result.buttons = root.querySelectorAll("button").map((el) => el.textContent);
    if (item.reread) {
      view.dispose(); // the page opened again
      const again = new Element("main");
      view.render(again, ctx);
      await settle();
      result.reopened = drawn(again);
      result.total = posts.length - count;
    }
  }
  view.dispose();
  out.push(result);
}
console.log(JSON.stringify(out));
process.exit(0);
