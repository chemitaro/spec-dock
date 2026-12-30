// A collected task asked again, drawn by the real screen over the fake DOM: the list, the detail, a new answer and a
// reread. No browser, server or network; every record and answer is made up here.
//
// stdin: {question}; stdout: what each step drew.
import { readFileSync } from "node:fs";
import { Element, install, json, settle } from "./fake_dom.mjs";

const { question } = JSON.parse(readFileSync(0, "utf8"));
const REPO = "github.com/example/project";
const ID = "t-0123";
const time = (hour) => `2026-11-04T0${hour}:00:00Z`;
const event = (name, hour, note = null, extra = {}) =>
  ({ at: time(hour), by: ["answered", "answer_edited"].includes(name) ? "human" : "agent", role: null, action: name, target: null, note, fields: [], ...extra });
const OPTIONS = [{ key: "a", text: "案A" }, { key: "b", text: "案B" }];
const ROUND = [event("added", 0), event("answered", 1, "a（案A）\n前の回答"), event("answer_collected", 2, null, { collection_id: "c-1" })];
const ASKED = [...ROUND, event("reasked", 3, question)];
const BEFORE = { answer_state: "collected", answer_index: 1, collection_id: "c-1", effective_status: "open" };
const AGAIN = { answer_state: "reasked", answer_index: null, collection_id: null, effective_status: "open" };

let version = 0;
function record(history, derived, status = "open") {
  return {
    repository: REPO,
    revision: "abcdef0123456789"[version++].repeat(64),
    todo: { id: ID, title: "架空の問い", kind: "decide", status, options: OPTIONS, resolution: null, created_at: time(0), history },
    derived,
  };
}
const edited = (doc, name, text) => record(
  [...doc.todo.history, event(name, 4, text)],
  { ...doc.derived, answer_state: "pending", answer_index: doc.todo.history.length, effective_status: "answered" }, "answered",
);

let served;
let listed = [];
let afterPost;
const posts = [];
install({
  fetch: async (url, options = {}) => {
    if (options.method === "POST") {
      posts.push(JSON.parse(options.body));
      served = afterPost;
      return json(afterPost);
    }
    if (url.includes(`/todos/${ID}`)) return json(served);
    return json({ generated_at: time(5), items: listed, repositories: [], summaries: [] });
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
Element.prototype.before = function (node) {
  const at = this.parent;
  at.append(node);
  at.children.splice(at.children.indexOf(this), 0, at.children.pop());
};
const view = (await import("../../src/spec_dock/assets/dashboard/views/todos.js")).default;
let read = 0;
const context = (todo) => ({
  repository: todo ? REPO : null,
  route: { todo, path: todo ? `/r/${REPO}/todos/${todo}` : "/todos", params: new URLSearchParams() },
  projection: { keys: new Set([REPO]) },
  data: { revision: String(++read) },
  href: (path) => path,
});

async function open(todo) {
  view.dispose();
  const root = new Element("main");
  view.render(root, context(todo));
  await settle();
  return root;
}
const again = async (root) => {
  view.render(root, context(ID));
  await settle();
};

function drawn(root) {
  const text = (selector) => root.querySelector(selector)?.textContent.trim() ?? null;
  return {
    again: text(".td-again p"),
    guidance: text(".td-again small"),
    order: root.querySelector(".td-page").elements.map((el) => el.className),
    badge: text(".td-cover__tags .sd-badge"),
    notice: text(".td-notice b"),
    label: text(".td-answer label"),
    send: text(".td-send"),
    enabled: root.querySelector(".td-send") ? !root.querySelector(".td-send").disabled : null,
    value: root.querySelector("textarea")?.value ?? null,
    pressed: root.querySelectorAll(".td-pick").map((el) => el.getAttribute("aria-pressed")),
    answers: root.querySelectorAll(".td-answers li").map((el) => el.textContent.replace(/\s+/g, " ").trim()),
    target: root.querySelectorAll(".td-target").length,
    struck: root.querySelectorAll(".td-answers del").length,
    copies: root.querySelectorAll(".td-copy").map((el) => el.textContent),
    status: text(".td-answer [role=status]"),
    injected: root.querySelectorAll("img, script").length,
  };
}
function list(root) {
  return {
    counts: root.querySelectorAll(".td-counts b").map((el) => el.textContent),
    groups: root.querySelectorAll(".td-group").map((el) => el.dataset.group),
    question: root.querySelector(".td-card__again")?.textContent.trim() ?? null,
    card: root.querySelector(".td-card__meta")?.textContent ?? null,
    injected: root.querySelectorAll("img, script").length,
  };
}
const type = (root, value) => {
  const input = root.querySelector("textarea");
  input.value = value;
  input.oninput();
};

const out = {};
const collected = record(ROUND, BEFORE);
const asked = record(ASKED, AGAIN);

listed = [collected];
out.listBefore = list(await open(null));
listed = [asked];
out.listAsked = list(await open(null));

served = collected;
out.collected = drawn(await open(ID));

served = asked;
let root = await open(ID);
out.asked = drawn(root);
root.querySelectorAll(".td-pick")[1]?.onclick();
out.picked = drawn(root);
const text = root.querySelector("textarea")?.value;
afterPost = edited(asked, "answered", text);
await root.querySelector(".td-send")?.onclick();
await settle();
out.posts = [...posts];
out.sent = drawn(root);
out.reopened = drawn(await open(ID));
listed = [afterPost];
out.listAnswered = list(await open(null));

// Collected once more: the round is over and its question stays in the history only.
served = record([...afterPost.todo.history, event("answer_collected", 5, null, { collection_id: "c-2" })],
  { answer_state: "collected", answer_index: 4, collection_id: "c-2", effective_status: "open" });
out.collectedAgain = drawn(await open(ID));

// Asked again while the person was writing an addition: the draft is kept as a copy, never as the new answer.
served = collected;
root = await open(ID);
type(root, "書きかけの追記");
served = asked;
await again(root);
out.interrupted = drawn(root);
root.querySelector(".td-resume")?.onclick();
await settle();
out.resumed = drawn(root);

// The same while correcting: the answer was collected and asked again between two reads.
served = record([event("added", 0), event("answered", 1, "前の回答")], { ...BEFORE, answer_state: "pending", collection_id: null, effective_status: "answered" }, "answered");
root = await open(ID);
type(root, "書きかけの訂正");
served = record(ASKED, AGAIN);
await again(root);
root.querySelector(".td-resume")?.onclick();
await settle();
out.crossed = drawn(root);
// A plain question does not ask the person to choose an option that does not exist.
served = record(ASKED, AGAIN);
served.todo.options = [];
out.plain = drawn(await open(ID));

served = record([...ROUND, event("reasked", 3, question, { previous: { title: "旧題", body: "旧文" } })], AGAIN);
served.todo.body = "新文";
out.revised = drawn(await open(ID));

// A receipt reused by a legacy writer left an unanswered question marked done.
served = record([...ASKED, event("done", 4)], { ...AGAIN, record_error: "TODO_REASK_CLOSED" }, "done");
served.todo.resolution = { at: time(4), by: "agent", record: "answer.md" };
listed = [served];
out.listAnomaly = list(await open(null));
out.anomaly = drawn(await open(ID));
out.total = posts.length;
view.dispose();
console.log(JSON.stringify(out));
process.exit(0);
