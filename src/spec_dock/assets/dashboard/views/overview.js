// トップ（`/`。Epic D-16、R-09、R-22）。表示できる全リポジトリの札。選んでいないものも出し、札の印でこのページの全画面に共通の選択を
// 変える。読むのは軽い概要（`summary?view=card`）だけで、構造は読まない。「見た」は送らない（Epic R-29）。
import { shortNames } from "../core/repositories.js";
import { cardOf, readCard } from "../core/store.js";
import { ago } from "../core/ui.js";
import { overviewWarnings } from "./_shared/logic.js";
import { emptyState, esc, icon, newTabLink, stateIcon } from "./_shared/parts.js";

const REFRESH_MS = 60000;

const loaded = new Map(); // repository -> {failure, at}
let timer = null;
let mounted = null; // {root, ctx}
let abort = null;

const items = () => mounted?.ctx.projection.all ?? [];

async function read({ repository }) {
  const { signal } = abort;
  let failure = null;
  try {
    await readCard(repository, signal);
  } catch (error) {
    failure = error.message;
  }
  if (signal.aborted) return;
  loaded.set(repository, { failure, at: performance.now() });
  paint(repository); // each card as soon as it arrives
}

function counts(card) {
  const { lanes, todos } = card;
  const count = (state, mark, label, value) =>
    `<li data-st="${state}" data-zero="${!value}">${mark}<span>${label}</span><b>${esc(value)}</b></li>`;
  const todo = !todos ? "" : todos.status !== "ok"
    ? `<li data-todos="unavailable" title="${esc(todos.problem?.message ?? "")}">${icon("alert")}<span>人のタスクが読めない</span></li>`
    : `<li data-todos="open" data-zero="${!todos.open}">${icon("person")}<span>人のタスク</span><b>${esc(todos.open)}</b></li>` +
      (todos.overdue ? `<li data-todos="overdue">${icon("alert")}<span>期限切れ</span><b>${esc(todos.overdue)}</b></li>` : "");
  return `<ul class="sd-ov__counts">${count("doing", stateIcon("doing", false), "作業中", lanes.doing)}${count("ready", stateIcon("ready", false), "着手できる", lanes.ready)}` +
    `${count("blocked", stateIcon("blocked", false), "止まっている", lanes.blocked)}${count("merge", icon("branch"), "マージ待ち", lanes.awaiting_merge)}${todo}</ul>`;
}

function body(card) {
  if (!card.total) return card.snapshot?.fetched_at ? `<p class="sd-ov__none">Scope はまだありません</p>` : "";
  const doing = card.doing.map((scope) => `<li>${stateIcon("doing", false)}<span>${esc(scope.title)}</span></li>`).join("");
  const more = card.lanes.doing - card.doing.length;
  const facts = [`終わった ${card.done}／${card.total}`];
  if (card.cleanup) facts.push(`片付けの候補 ${card.cleanup}`);
  if (card.changes_count) facts.push(`変化 ${card.changes_count}`);
  return counts(card) +
    (doing ? `<ul class="sd-ov__doing">${doing}${more > 0 ? `<li>ほか ${more}件</li>` : ""}</ul>` : "") +
    `<p class="sd-ov__facts">${facts.map(esc).join("<span>・</span>")}</p>`;
}

function cardHtml(item, name, chosen, ctx) {
  const key = item.repository;
  const card = cardOf(key);
  const state = loaded.get(key);
  const warnings = card || state?.failure ? overviewWarnings(card, state?.failure) : [];
  const band = warnings.map((warning) =>
    `<p class="sd-ov__warn" data-level="${warning.level}">${icon(warning.level === "info" ? "info" : "zap")}<span>${esc(warning.text)}${warning.next.length ? ` 次の1手：${warning.next.map((step) => `<code>${esc(step)}</code>`).join("、")}` : ""}</span></p>`).join("");
  const snapshot = card?.snapshot;
  const age = snapshot?.age_seconds == null ? null : snapshot.age_seconds + (performance.now() - (state?.at ?? performance.now())) / 1000;
  const time = snapshot?.fetched_at ? `<small title="GitHub から構造を取得した時刻：${esc(snapshot.fetched_at)}">${esc(ago(age))}に取得</small>` : "";
  const id = `ov-${esc(key)}`;
  return (
    `<article class="sd-ov" data-repo="${esc(key)}" data-chosen="${chosen}"${card || state ? "" : ' aria-busy="true"'}>` +
    `<header><input type="checkbox" id="${id}" value="${esc(key)}"${chosen ? " checked" : ""} aria-label="${esc(name)}を表示する">` +
    `<h2><a href="${esc(ctx.href("/graph"))}" data-only="${esc(key)}" title="${esc(key)}（これだけを選んで構造を開く）">${esc(name)}</a></h2>${time}</header>` +
    band + (card ? body(card) : state ? "" : `<p class="sd-ov__none">読み込んでいます…</p>`) +
    `</article>`
  );
}

function paint(repository) {
  const old = [...mounted.root.querySelectorAll(".sd-ov")].find((el) => el.dataset.repo === repository);
  const item = items().find((row) => row.repository === repository);
  if (!old || !item) return;
  const focused = old.contains(document.activeElement) ? document.activeElement.tagName : null;
  const holder = document.createElement("template");
  holder.innerHTML = cardHtml(item, shortNames(items()).get(repository), mounted.ctx.projection.keys.has(repository), mounted.ctx);
  const next = holder.content.firstElementChild;
  old.replaceWith(next);
  if (focused) next.querySelector(focused)?.focus({ preventScroll: true });
}

function draw() {
  const { root, ctx } = mounted;
  const { keys, count } = ctx.projection;
  const all = items();
  const names = shortNames(all);
  const active = root.contains(document.activeElement) ? document.activeElement : null;
  const focus = active && { id: active.id, only: active.dataset.only, act: active.dataset.act };
  root.innerHTML =
    `<div class="sd-page">${newTabLink(ctx)}<h1 class="vh">トップ</h1>` +
    (all.length
      ? `<div class="sd-ov-acts"><button type="button" class="sd-btn" data-act="all">すべて選ぶ</button><button type="button" class="sd-btn" data-act="none">すべて外す</button>` +
        `<a class="sd-btn" data-act="open" data-primary data-nav href="${esc(ctx.href("/graph"))}"${count ? "" : ' aria-disabled="true" tabindex="-1"'}>選んだ${count}件の構造を開く</a></div>` +
        `<div class="sd-ov-grid">${all.map((item) => cardHtml(item, names.get(item.repository), keys.has(item.repository), ctx)).join("")}</div>`
      : emptyState("表示しているリポジトリがありません。`spec-dock dashboard list` で確かめてください。")) +
    `</div>`;
  if (!focus) return;
  const same = (el) => (focus.id ? el.id === focus.id : focus.only ? el.dataset.only === focus.only : focus.act && el.dataset.act === focus.act);
  [...root.querySelectorAll("input, a, button")].find(same)?.focus({ preventScroll: true });
}

function click(event) {
  const { ctx } = mounted;
  const act = event.target.closest("[data-act]")?.dataset.act;
  if (act === "all" || act === "none") return ctx.choose(act === "all");
  const name = event.target.closest("[data-only]");
  // A modified click is the browser's own; the plain one selects this repository, and the shell follows the link.
  if (name && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    ctx.only(name.dataset.only);
    ctx.navigate("/graph");
  }
}
const change = ({ target }) => {
  if (target.type === "checkbox") mounted.ctx.choose(target.checked, target.value);
};

function render(root, ctx) {
  const first = mounted === null;
  mounted = { root, ctx };
  if (first) {
    abort = new AbortController();
    root.addEventListener("click", click);
    root.addEventListener("change", change);
    timer = setInterval(() => {
      if (!document.hidden) items().forEach(read);
    }, REFRESH_MS);
  }
  draw();
  for (const item of items()) if (!loaded.has(item.repository)) {
    loaded.set(item.repository, null); // being read
    read(item);
  }
}

export default {
  id: "overview",
  title: "トップ",
  icon: "globe",
  styles: ["/assets/views/_shared/parts.css", "/assets/views/overview.css"],
  render,
  dispose() {
    abort?.abort(new Error("left"));
    clearInterval(timer);
    mounted?.root.removeEventListener("click", click);
    mounted?.root.removeEventListener("change", change);
    loaded.clear();
    timer = mounted = abort = null;
  },
};
